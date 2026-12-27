# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Checks on the downloaded gridded data and a first CAMS versus station comparison.

Nothing is changed in the raw data. Prints results and saves CSVs in
data/processed/audit/:
    era5_check.csv          hours, missing values and ranges per ERA5 variable
    cams_check.csv          days present and min / median / max per pollutant
    ibb_station_pairs.csv   IBB stations within 2 km of each other
    hour_profile_no2.csv    mean NO2 by UTC hour, IBB stations and CAMS lead 0-23
    cams_vs_ibb.csv         daily mean bias, RMSE and correlation per station

Run the station audit first (audit_stations.py) so that station_summary.csv exists.

Example:
    python pipeline/check_gridded.py
"""
import re
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import xarray as xr

from config import PROCESSED, RAW, TURKEY_UTC_OFFSET_HOURS

OUT = PROCESSED / "audit"
CAMS_VARS = {"no2": "no2_conc", "o3": "o3_conc", "pm10": "pm10_conc", "pm25": "pm2p5_conc"}
SIM_NAMES = ["Sultangazi", "Umraniye", "Kagithane", "Silivri", "Basaksehir", "Sultanbeyli",
             "Sile", "Mecidiyekoy", "Kandilli", "Arnavutkoy"]
PERIOD = (pd.Timestamp("2024-01-01", tz="UTC"), pd.Timestamp("2025-12-31 23:00", tz="UTC"))


def ascii_name(s: str) -> str:
    table = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
    return str(s).translate(table).lower()


def km(lat1, lon1, lat2, lon2):
    p = np.pi / 180
    a = (np.sin((lat2 - lat1) * p / 2) ** 2 +
         np.cos(lat1 * p) * np.cos(lat2 * p) * np.sin((lon2 - lon1) * p / 2) ** 2)
    return 12742 * np.arcsin(np.sqrt(a))


# ---------------------------------------------------------------- a. ERA5
def check_era5():
    print("\n=== a. ERA5 ===")
    stats, times = {}, []
    for month_dir in sorted((RAW / "era5").iterdir()):
        for f in sorted(month_dir.glob("*.nc")):
            ds = xr.open_dataset(f)
            if "instant" in f.name:
                times.append(pd.DatetimeIndex(ds["valid_time"].values))
            for v in ds.data_vars:
                x = ds[v].values
                s = stats.setdefault(v, {"file": f.name.split("stepType-")[-1], "n": 0, "nan": 0,
                                         "min": np.inf, "max": -np.inf, "sum": 0.0,
                                         "units": ds[v].attrs.get("units")})
                s["n"] += x.size
                s["nan"] += int(np.isnan(x).sum())
                s["min"] = min(s["min"], float(np.nanmin(x)))
                s["max"] = max(s["max"], float(np.nanmax(x)))
                s["sum"] += float(np.nansum(x))
    t = pd.DatetimeIndex(np.concatenate(times)).unique().sort_values()
    expected = pd.date_range("2019-01-01", "2026-11-30 23:00", freq="h")
    print(f"hours found {len(t)}, expected {len(expected)}, "
          f"missing {len(expected.difference(t))}, first {t[0]}, last {t[-1]}")
    df = pd.DataFrame([{"variable": k, "stream": v["file"], "units": v["units"], "values": v["n"],
                        "nan": v["nan"], "min": v["min"],
                        "mean": v["sum"] / max(v["n"] - v["nan"], 1), "max": v["max"]}
                       for k, v in stats.items()])
    print(df.to_string(index=False, float_format=lambda x: f"{x:.4g}"))
    df.to_csv(OUT / "era5_check.csv", index=False)


# ---------------------------------------------------------------- CAMS reading
def cams_files():
    out = {}
    for f in sorted((RAW / "cams_forecast").glob("*/*.nc")):
        m = re.search(r"(\d{4}-\d{2}-\d{2})", f.name)
        day = m.group(1) if m else f.parent.name[:10]  # single-day downloads have no date in the name
        out[date.fromisoformat(day)] = f
    return out


def load_stations():
    st = pd.read_csv(RAW / "ibb" / "stations.csv")
    st["station_id"] = "ibb-" + st["Id"].astype(str)
    return st


def check_cams(st, obs_daily):
    print("\n=== b. CAMS forecast ===")
    files = cams_files()
    start = min(files)  # the archive is rolling, so the first day is whatever the store still had
    all_days = [start + timedelta(d) for d in range((date(2026, 11, 30) - start).days + 1)]
    print(f"first day {start}, last day {max(files)}")
    missing = [d for d in all_days if d not in files]
    print(f"daily files {len(files)} of {len(all_days)}; missing: {[str(d) for d in missing] or 'none'}")

    values = {p: [] for p in CAMS_VARS}
    present = {p: 0 for p in CAMS_VARS}
    box_no2 = {}   # run date -> 24 box means, lead 0-23
    cell = {}      # (station_id, pollutant) -> {local day: mean of lead 21-44}
    first = xr.open_dataset(next(iter(files.values())))
    lats, lons = first["latitude"].values, first["longitude"].values
    st = st.copy()
    st["iy"] = [int(np.abs(lats - la).argmin()) for la in st["lat"]]
    st["ix"] = [int(np.abs(lons - lo).argmin()) for lo in st["lon"]]
    for d, f in sorted(files.items()):
        ds = xr.open_dataset(f)
        for p, v in CAMS_VARS.items():
            if v not in ds:
                continue
            x = ds[v].values.squeeze(axis=1)  # time, lat, lon
            if np.isnan(x).all():
                continue
            present[p] += 1
            values[p].append(x[::3].ravel())  # every third lead is plenty for the distribution
            if p == "no2" and x.shape[0] >= 24:
                box_no2[d] = np.nanmean(x[:24], axis=(1, 2))
            if p in ("no2", "o3", "pm10") and x.shape[0] >= 45:
                tomorrow = d + timedelta(days=1)
                for _, s in st.iterrows():
                    cell.setdefault((s.station_id, p), {})[tomorrow] = float(np.nanmean(x[21:45, s.iy, s.ix]))
    rows = []
    for p in CAMS_VARS:
        v = np.concatenate(values[p]) if values[p] else np.array([np.nan])
        rows.append({"pollutant": p, "days_present": present[p], "days_expected": len(all_days),
                     "share_pct": round(100 * present[p] / len(all_days), 1),
                     "min": float(np.nanmin(v)), "median": float(np.nanmedian(v)),
                     "max": float(np.nanmax(v)), "units": "ug/m3"})
    df = pd.DataFrame(rows)
    print(df.to_string(index=False, float_format=lambda x: f"{x:.3g}"))
    df.to_csv(OUT / "cams_check.csv", index=False)
    return box_no2, cell, st


# ---------------------------------------------------------------- IBB stations
def load_ibb():
    df = pd.concat([pd.read_parquet(f) for f in (RAW / "ibb").glob("hourly_*.parquet")], ignore_index=True)
    df["time_utc"] = pd.to_datetime(df["time_utc"], utc=True)
    return df


def check_stations(st):
    print("\n=== c. IBB stations, audit 2019-01-01 to 2025-12-31 ===")
    summ = pd.read_csv(OUT / "station_summary.csv")
    summ = summ[summ["source"] == "ibb"]
    good = summ[summ["pollutant"].isin(["no2", "pm10"]) & (summ["coverage_pct"] > 80)]["station_id"].unique()
    show = summ[summ["station_id"].isin(good)]
    tab = show.pivot_table(index="station_name", columns="pollutant", values="coverage_pct")
    print("coverage % 2019-2025, stations with NO2 or PM10 above 80%:")
    print(tab.round(1).to_string())
    flags = summ.groupby("pollutant")[["negative", "implausible", "flatline", "spike"]].sum()
    print("\nflagged hours, all IBB stations:")
    print(flags.to_string())
    worst = summ.assign(total=summ[["negative", "implausible", "flatline", "spike"]].sum(axis=1))
    print("\nmost flagged station and pollutant pairs:")
    print(worst.nlargest(8, "total")[["station_name", "pollutant", "negative", "implausible",
                                      "flatline", "spike"]].to_string(index=False))
    excluded = sorted(set(summ["station_name"]) - set(show["station_name"]))
    print(f"\nstations below 80% for both NO2 and PM10: {excluded}")

    pairs = []
    s = st.reset_index(drop=True)
    for i in range(len(s)):
        for j in range(i + 1, len(s)):
            dist = km(s.lat[i], s.lon[i], s.lat[j], s.lon[j])
            if dist < 2:
                pairs.append({"a": s.Name[i], "b": s.Name[j], "km": round(dist, 2)})
    pairs = pd.DataFrame(pairs, columns=["a", "b", "km"])
    print("\nIBB stations within 2 km of each other:")
    print(pairs.to_string(index=False) if len(pairs) else "none")
    pairs.to_csv(OUT / "ibb_station_pairs.csv", index=False)
    dup = [(n, name) for n in SIM_NAMES for name in s.Name if ascii_name(n) in ascii_name(name)]
    print("\nIBB stations sharing a name with a national network (SIM) station "
          "(name match only, no SIM coordinates on this machine):")
    for n, name in dup:
        print(f"  SIM {n}  <->  IBB {name.strip()}")
    return good


# ---------------------------------------------------------------- d. hour labels
def check_hours(ibb, box_no2):
    print("\n=== d. Hour-label check, NO2, weekdays 2024-2025 ===")
    no2 = ibb[(ibb["pollutant"] == "no2") & ibb["time_utc"].between(*PERIOD)].dropna(subset=["value"])
    local = no2["time_utc"] + pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)
    no2 = no2[local.dt.dayofweek < 5]
    obs = no2.groupby(no2["time_utc"].dt.hour)["value"].mean()
    days = [d for d in box_no2 if d.year in (2024, 2025) and d.weekday() < 5]
    cams = pd.Series(np.nanmean([box_no2[d] for d in days], axis=0), index=range(24))
    prof = pd.DataFrame({"utc_hour": range(24), "ibb_no2": obs.reindex(range(24)).values,
                         "cams_no2_lead0_23": cams.values})
    prof["local_hour"] = (prof["utc_hour"] + TURKEY_UTC_OFFSET_HOURS) % 24
    print(prof.round(1).to_string(index=False))
    morning = slice(0, 11)
    print(f"morning peak, UTC hour: IBB {int(obs.loc[morning].idxmax())}, "
          f"CAMS {int(cams.loc[morning].idxmax())}")
    print(f"evening peak, UTC hour: IBB {int(obs.loc[12:23].idxmax())}, "
          f"CAMS {int(cams.loc[12:23].idxmax())}")
    prof.to_csv(OUT / "hour_profile_no2.csv", index=False)


# ---------------------------------------------------------------- e. CAMS vs stations
def compare(ibb, cell, st):
    print("\n=== e. CAMS tomorrow (lead 21-44) vs IBB daily means, 2024-2025 ===")
    ibb = ibb[ibb["time_utc"].between(*PERIOD) & ibb["pollutant"].isin(["no2", "o3", "pm10"])]
    hours = len(pd.date_range(*PERIOD, freq="h"))
    cov = ibb.dropna(subset=["value"]).groupby(["station_id", "pollutant"])["time_utc"].nunique() / hours
    keep = set(cov[(cov > 0.8) & cov.index.get_level_values(1).isin(["no2", "pm10"])].index.get_level_values(0))
    ibb = ibb[ibb["station_id"].isin(keep)].dropna(subset=["value"])
    ibb = ibb.assign(day=(ibb["time_utc"] + pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).dt.date)
    g = ibb.groupby(["station_id", "pollutant", "day"])["value"]
    daily = g.mean()[g.count() >= 18]
    names = st.set_index("station_id")["Name"].str.strip()
    rows = []
    for (sid, pol), obs in daily.groupby(level=[0, 1]):
        obs = obs.droplevel([0, 1])
        mod = pd.Series(cell.get((sid, pol), {}))
        both = pd.concat([obs.rename("obs"), mod.rename("cams")], axis=1).dropna()
        if len(both) < 30:
            continue
        err = both["cams"] - both["obs"]
        rows.append({"station": names.get(sid, sid), "pollutant": pol, "days": len(both),
                     "obs_mean": both["obs"].mean(), "cams_mean": both["cams"].mean(),
                     "bias": err.mean(), "rmse": np.sqrt((err ** 2).mean()),
                     "r": both["obs"].corr(both["cams"])})
    df = pd.DataFrame(rows).sort_values(["pollutant", "station"])
    print(df.to_string(index=False, float_format=lambda x: f"{x:.2f}"))
    print("\nmedian over stations:")
    print(df.groupby("pollutant")[["obs_mean", "cams_mean", "bias", "rmse", "r"]].median().round(2).to_string())
    df.to_csv(OUT / "cams_vs_ibb.csv", index=False)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    check_era5()
    st = load_stations()
    ibb = load_ibb()
    box_no2, cell, st = check_cams(st, None)
    check_stations(st)
    check_hours(ibb, box_no2)
    compare(ibb, cell, st)
    print(f"\nsaved CSVs in {OUT}")


if __name__ == "__main__":
    main()
