# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Score the two reference forecasts (baselines) for the pilot stations.

Baseline 1, persistence ("tomorrow looks like today"): the forecast for
tomorrow and the day after is the mean of the last 24 observed hours before
the forecast is issued. For ozone it is yesterday's highest 8 hour mean.

Baseline 2, raw CAMS: the CAMS ensemble forecast from the 00 UTC run of the
issue day, at the grid cell nearest the station, without any correction.

Baselines 3 to 5 are the standard corrections of raw CAMS used in air quality
forecasting (see reference_forecasts.py): a 30 day running bias correction, a
Kalman filter bias correction and a linear MOS on persistence and raw CAMS.
The linear MOS is fitted on January 2024 to September 2025, the same training
period as the model, so it is scored only in the test year.

Forecasts are issued every day at 10 UTC (13:00 Istanbul time), when CAMS
guarantees forecast hours 0 to 72 (until December 2026 this was 08 UTC, but
CAMS guarantees hours 49 to 72 only from 10 UTC). Targets are Istanbul calendar
days (00 to 24 local time):
    day +1 = tomorrow, CAMS lead hours 21 to 44
    day +2 = the day after tomorrow, CAMS lead hours 45 to 68

Daily values: mean for PM2.5, PM10 and NO2, highest 8 hour running mean for
O3. A day counts only if at least 18 of its 24 hours have a value.

Inputs:
    data/processed/stations_sim.parquet          (read_sim_exports.py)
    data/raw/ibb/hourly_*.parquet, stations.csv  (download_ibb.py)
    data/processed/cams_forecast_at_points.csv.gz (extract_cams_points.py)

Outputs in data/processed/baselines/:
    daily_pairs.csv  every forecast and observation
    scores.csv       scores per station, pollutant, lead and period

Example:
    python pipeline/baselines.py
"""
import numpy as np
import pandas as pd

from config import PROCESSED, RAW, TURKEY_UTC_OFFSET_HOURS
from reference_forecasts import METHODS, add_references

OUT = PROCESSED / "baselines"
LOCAL = pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)
ISSUE_HOUR_UTC = 10
MIN_HOURS = 18

# Pilot stations. "cams_point" is the location used to pick the CAMS cell.
# SIM exports carry no coordinates, so the SIM stations use the coordinates
# of the municipality station with the same district name (to be confirmed).
PILOTS = [
    {"station": "SIM Sultangazi", "source": "sim", "id": "sim-istanbul-sultangazi-mthm", "cams_point": "Sultangazi 1", "district": "Sultangazi"},
    {"station": "SIM Ümraniye", "source": "sim", "id": "sim-istanbul-umraniye-mthm", "cams_point": "Ümraniye 1", "district": "Ümraniye"},
    {"station": "İBB Ümraniye 1", "source": "ibb", "id": "Ümraniye 1", "cams_point": "Ümraniye 1", "district": "Ümraniye"},
    {"station": "İBB Sultangazi 1", "source": "ibb", "id": "Sultangazi 1", "cams_point": "Sultangazi 1", "district": "Sultangazi"},
    {"station": "İBB Sultangazi 2", "source": "ibb", "id": "Sultangazi 2", "cams_point": "Sultangazi 2", "district": "Sultangazi"},
]
POLLUTANTS = ["pm25", "pm10", "no2", "o3"]

# Provisional event thresholds for warning scores: WHO 2021 air quality
# guideline levels (24 hour means, ozone as highest 8 hour mean), in ug/m3.
# Final alert levels are set in step 7.
THRESHOLD = {"pm25": 15, "pm10": 45, "no2": 25, "o3": 100}

TRAIN = ("2024-01-01", "2025-09-30")  # fitting period of the linear MOS
PERIODS = {
    "all (Jan 2024 to Nov 2026)": ("2024-01-01", "2026-11-30"),
    "test year (Dec 2025 to Nov 2026)": ("2025-12-01", "2026-11-30"),
}


def load_obs() -> pd.DataFrame:
    """Hourly observations of the pilot stations, cleaned of obvious errors."""
    frames = []
    sim = pd.read_parquet(PROCESSED / "stations_sim.parquet")
    ibb_meta = pd.read_csv(RAW / "ibb" / "stations.csv")
    for p in PILOTS:
        if p["source"] == "sim":
            d = sim[sim["station_id"] == p["id"]]
        else:
            sid = ibb_meta.loc[ibb_meta["Name"] == p["id"], "Id"].iloc[0]
            d = pd.read_parquet(RAW / "ibb" / f"hourly_{sid}.parquet")
        d = d[d["pollutant"].isin(POLLUTANTS)][["time_utc", "pollutant", "value"]].copy()
        d["station"] = p["station"]
        frames.append(d)
    obs = pd.concat(frames, ignore_index=True)
    obs["time_utc"] = pd.to_datetime(obs["time_utc"], utc=True)
    obs.loc[obs["value"] < 0, "value"] = np.nan  # negative concentrations are errors
    return obs.drop_duplicates(["station", "pollutant", "time_utc"])


def mda8(x: np.ndarray) -> float:
    """Highest 8 hour running mean within one day (needs 6 of 8 hours)."""
    s = pd.Series(x)
    r = s.rolling(8, min_periods=6).mean()
    return float(r.max()) if r.notna().any() else np.nan


def daily(values: np.ndarray, pol: str) -> float:
    if np.isfinite(values).sum() < MIN_HOURS:
        return np.nan
    return mda8(values) if pol == "o3" else float(np.nanmean(values))


def observed_daily(obs: pd.DataFrame) -> pd.DataFrame:
    """Daily observed values per Istanbul calendar day."""
    o = obs.copy()
    o["local"] = o["time_utc"] + LOCAL
    o["day"] = o["local"].dt.tz_localize(None).dt.normalize()
    o["hour"] = o["local"].dt.hour
    rows = []
    for (st, pol, day), g in o.groupby(["station", "pollutant", "day"]):
        v = np.full(24, np.nan)
        v[g["hour"].to_numpy()] = g["value"].to_numpy()
        rows.append((st, pol, day, daily(v, pol)))
    return pd.DataFrame(rows, columns=["station", "pollutant", "day", "obs"])


def persistence(obs: pd.DataFrame, obs_day: pd.DataFrame, issue_days) -> pd.DataFrame:
    rows = []
    for (st, pol), g in obs.groupby(["station", "pollutant"]):
        s = g.set_index("time_utc")["value"].sort_index()
        yday = obs_day[(obs_day.station == st) & (obs_day.pollutant == pol)].set_index("day")["obs"]
        for d in issue_days:
            if pol == "o3":
                f = yday.get(d - pd.Timedelta(days=1), np.nan)
            else:
                t1 = pd.Timestamp(d, tz="UTC") + pd.Timedelta(hours=ISSUE_HOUR_UTC)
                w = s[(s.index >= t1 - pd.Timedelta(hours=24)) & (s.index < t1)]
                f = w.mean() if w.notna().sum() >= MIN_HOURS else np.nan
            for lead in (1, 2):
                rows.append((st, pol, d, lead, "persistence", f))
    return pd.DataFrame(rows, columns=["station", "pollutant", "issue_day", "lead_day", "method", "forecast"])


def raw_cams() -> pd.DataFrame:
    cams = pd.read_csv(PROCESSED / "cams_forecast_at_points.csv.gz", parse_dates=["run_date"])
    rows = []
    for p in PILOTS:
        c = cams[cams["station"] == p["cams_point"]]
        for run, g in c.groupby("run_date"):
            g = g.set_index("lead_h")
            for lead_day, (a, b) in {1: (21, 44), 2: (45, 68)}.items():
                part = g.reindex(range(a, b + 1))
                for pol in POLLUTANTS:
                    rows.append((p["station"], pol, run, lead_day, "raw CAMS",
                                 daily(part[pol].to_numpy(dtype=float), pol)))
    return pd.DataFrame(rows, columns=["station", "pollutant", "issue_day", "lead_day", "method", "forecast"])


def scores(pairs: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for pname, (a, b) in PERIODS.items():
        p = pairs[(pairs["target_day"] >= a) & (pairs["target_day"] <= b)]
        for key, g in p.groupby(["station", "pollutant", "lead_day", "method"]):
            if key[3] == "linear MOS" and not pname.startswith("test"):
                continue  # the full period overlaps its fitting period
            g = g.dropna(subset=["forecast", "obs"])
            if len(g) < 30:
                continue
            e = g["forecast"] - g["obs"]
            thr = THRESHOLD[key[1]]
            fo, ob = g["forecast"] >= thr, g["obs"] >= thr
            hits, misses, fa = int((fo & ob).sum()), int((~fo & ob).sum()), int((fo & ~ob).sum())
            rows.append({
                "period": pname, "station": key[0], "pollutant": key[1], "lead_day": key[2],
                "method": key[3], "days": len(g), "obs_mean": g["obs"].mean(),
                "bias": e.mean(), "mae": e.abs().mean(), "rmse": float(np.sqrt((e ** 2).mean())),
                "r": g["forecast"].corr(g["obs"]), "threshold": thr, "event_days": int(ob.sum()),
                "pod": hits / (hits + misses) if hits + misses else np.nan,
                "far": fa / (hits + fa) if hits + fa else np.nan,
                "csi": hits / (hits + misses + fa) if hits + misses + fa else np.nan,
            })
    return pd.DataFrame(rows)


def main() -> None:
    obs = load_obs()
    obs_day = observed_daily(obs)
    fc_cams = raw_cams()
    issue_days = sorted(fc_cams["issue_day"].unique())
    fc = pd.concat([persistence(obs, obs_day, issue_days), fc_cams], ignore_index=True)
    fc["target_day"] = fc["issue_day"] + pd.to_timedelta(fc["lead_day"], unit="D")
    pairs = fc.merge(obs_day.rename(columns={"day": "target_day"}),
                     on=["station", "pollutant", "target_day"], how="left")
    # add the corrected CAMS forecasts
    keys = ["station", "pollutant", "issue_day", "lead_day", "target_day"]
    wide = pairs.pivot_table(index=keys, columns="method", values="forecast").reset_index()
    wide = wide.merge(pairs.drop_duplicates(keys)[keys + ["obs"]], on=keys, how="left")
    train = (wide["target_day"] >= TRAIN[0]) & (wide["target_day"] <= TRAIN[1])
    wide = add_references(wide, train)
    # score only days where every method and the observation exist
    wide = wide.dropna(subset=METHODS + ["obs"])
    pairs = wide.melt(id_vars=keys + ["obs"], value_vars=METHODS, var_name="method", value_name="forecast")
    pairs = pairs[["station", "pollutant", "issue_day", "lead_day", "method", "forecast", "target_day", "obs"]]
    OUT.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(OUT / "daily_pairs.csv", index=False)
    sc = scores(pairs)
    sc.round(3).to_csv(OUT / "scores.csv", index=False)
    pd.set_option("display.width", 200)
    print(sc.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
