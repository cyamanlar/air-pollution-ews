# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Quality checks for hourly station data. Nothing is changed or deleted,
problems are only counted and flagged.

Reads every station table (data/raw/openaq, data/raw/ibb and
data/processed/stations_sim.parquet), then reports per station and pollutant:
    coverage      share of hours with a value, per year
    longest_gap   longest run of missing hours
    negative      values below zero
    implausible   values above a physical ceiling (likely errors)
    flatline      hours inside runs of 12 or more identical values (stuck sensor)
    spike         hours that jump far from both neighbours (robust z above 8)
    pm25_gt_pm10  hours where PM2.5 exceeds PM10 by more than 5 ug/m3 and 20 percent
                  at the same station (smaller differences are within instrument error)

Outputs in data/processed/audit/:
    station_summary.csv, coverage_by_year.csv, flags.parquet

Example:
    python pipeline/audit_stations.py --start 2019-01-01 --end 2025-12-31
"""
import argparse

import numpy as np
import pandas as pd

from config import POLLUTANTS, PROCESSED, RAW

CEILING = {"pm25": 1000, "pm10": 2000, "no2": 1000, "o3": 800}  # ug/m3
FLAT_RUN = 12
SPIKE_Z = 8


def load() -> pd.DataFrame:
    files = list((RAW / "openaq").glob("hourly_*.parquet")) + \
        list((RAW / "ibb").glob("hourly_*.parquet"))
    sim = PROCESSED / "stations_sim.parquet"
    if sim.exists():
        files.append(sim)
    if not files:
        raise SystemExit("no station data found, run the download scripts first")
    df = pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)
    df["time_utc"] = pd.to_datetime(df["time_utc"], utc=True)
    return df[df["pollutant"].isin(POLLUTANTS)]


def longest_run(mask: np.ndarray) -> int:
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best


def check_series(s: pd.Series, pol: str) -> pd.DataFrame:
    v = s.to_numpy(dtype=float)
    present = ~np.isnan(v)
    flags = pd.DataFrame(index=s.index)
    flags["negative"] = v < 0
    flags["implausible"] = v > CEILING[pol]
    # flatline: identical consecutive values
    same = pd.Series(v).diff().eq(0).to_numpy()
    run_id = np.cumsum(~same)
    run_len = pd.Series(run_id).map(pd.Series(run_id).value_counts()).to_numpy()
    flags["flatline"] = present & (run_len >= FLAT_RUN)
    # spike: far from both neighbours, scaled by median absolute deviation of steps
    d = pd.Series(v).diff()
    mad = np.nanmedian(np.abs(d - np.nanmedian(d))) * 1.4826 or np.nan
    up = (d / mad).to_numpy()
    down = (-pd.Series(v).diff(-1) / mad).to_numpy()
    flags["spike"] = (np.abs(up) > SPIKE_Z) & (np.abs(down) > SPIKE_Z) & (np.sign(up) == -np.sign(down))
    return flags


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", default="2019-01-01")
    p.add_argument("--end", default="2025-12-31")
    a = p.parse_args()

    df = load()
    t0 = pd.Timestamp(a.start, tz="UTC")
    t1 = pd.Timestamp(a.end, tz="UTC") + pd.Timedelta(hours=23)
    hours = pd.date_range(t0, t1, freq="h")
    df = df[(df["time_utc"] >= t0) & (df["time_utc"] <= t1)]

    summary, yearly, all_flags = [], [], []
    for (sid, pol), g in df.groupby(["station_id", "pollutant"]):
        g = g.drop_duplicates("time_utc").set_index("time_utc")
        s = g["value"].reindex(hours)
        missing = s.isna().to_numpy()
        f = check_series(s, pol)
        f["station_id"], f["pollutant"] = sid, pol
        all_flags.append(f[f[["negative", "implausible", "flatline", "spike"]].any(axis=1)])
        first = g.iloc[0]
        summary.append({
            "source": first["source"], "station_id": sid, "station_name": first["station_name"],
            "lat": first["lat"], "lon": first["lon"], "pollutant": pol,
            "first": g.index.min(), "last": g.index.max(),
            "coverage_pct": round(100 * (~missing).mean(), 1),
            "longest_gap_h": longest_run(missing),
            **{k: int(f[k].sum()) for k in ["negative", "implausible", "flatline", "spike"]},
        })
        cov = (~s.isna()).groupby(s.index.year).mean().mul(100).round(1)
        for y, c in cov.items():
            yearly.append({"station_id": sid, "pollutant": pol, "year": y, "coverage_pct": c})

    # PM2.5 above PM10 at the same station and hour
    wide = df.pivot_table(index=["station_id", "time_utc"], columns="pollutant",
                          values="value", aggfunc="first")
    if {"pm25", "pm10"} <= set(wide.columns):
        bad = ((wide["pm25"] > wide["pm10"] + 5) & (wide["pm25"] > 1.2 * wide["pm10"])).groupby(level=0).sum()
        for row in summary:
            if row["pollutant"] in ("pm25", "pm10"):
                row["pm25_gt_pm10"] = int(bad.get(row["station_id"], 0))

    out = PROCESSED / "audit"
    out.mkdir(parents=True, exist_ok=True)
    summ = pd.DataFrame(summary).sort_values(["pollutant", "coverage_pct"], ascending=[True, False])
    summ.to_csv(out / "station_summary.csv", index=False)
    pd.DataFrame(yearly).to_csv(out / "coverage_by_year.csv", index=False)
    if all_flags:
        pd.concat(all_flags).reset_index(names="time_utc").to_parquet(out / "flags.parquet", index=False)
    print(summ.to_string(index=False))
    print(f"\nsaved audit tables in {out}")


if __name__ == "__main__":
    main()
