"""Issue the daily live forecast at 10 UTC with the frozen methods.

Runs once a day on a computer that can reach the CAMS data store and the
Istanbul municipality (IBB) open data service. It uses the frozen forecast
(docs/08-frozen-protocol.md) without change: the same CAMS run (00 UTC of the
issue day), the same daily values, the same method per series
(models/frozen/selection.csv) and the same fitted models (models/frozen/).
Scikit-learn is not needed; the stored trees run with numpy (tree_export.py).

Live coverage is limited to the municipality stations, because only their
data arrive automatically. The national network (SIM) stations, including
all PM2.5 series, have no automatic data feed and are left out:

    IBB Sultangazi 1  PM10
    IBB Sultangazi 2  PM10
    IBB Umraniye 1    PM10, NO2, O3

Each run:
    1. downloads the CAMS runs missing since the stored files end, up to today
    2. downloads recent hourly IBB data for the three stations
    3. builds the forecast for +1 d and +2 d with all frozen methods and the
       chosen one, plus the model's 80 % interval where the model is chosen
    4. appends it to dashboard/data/live_log.csv with the time it was issued,
       and scores earlier forecasts whose target day is now observed
    5. writes dashboard/data/live.json for the map page

The alert levels are drafts pending clinical review, as everywhere else.

Example:
    python pipeline/live_forecast.py              (refuses to run before 10 UTC)
    python pipeline/live_forecast.py --push       (also commits and pushes the two dashboard files)
"""
import argparse
import json
import subprocess
import time
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

import train_model as tm
import tree_export
from alert_rules import LEVELS, NAMES
from config import ADS_URL, AREA, CAMS_VARIABLES, RAW, ROOT, TURKEY_UTC_OFFSET_HOURS
from reference_forecasts import add_references
from stations import pollutant_code, to_number

LIVE = ROOT / "data" / "live"
FROZEN = ROOT / "models" / "frozen"
LOG = ROOT / "dashboard" / "data" / "live_log.csv"
JSON_OUT = ROOT / "dashboard" / "data" / "live.json"
IBB = "https://api.ibb.gov.tr/havakalitesi/OpenDataPortalHandler/"
SERIES = [("İBB Sultangazi 1", "pm10"), ("İBB Sultangazi 2", "pm10"),
          ("İBB Ümraniye 1", "pm10"), ("İBB Ümraniye 1", "no2"), ("İBB Ümraniye 1", "o3")]
DISTRICT = {"İBB Sultangazi 1": "Sultangazi", "İBB Sultangazi 2": "Sultangazi", "İBB Ümraniye 1": "Ümraniye"}
METHODS = ["persistence", "raw CAMS", "CAMS bias corrected", "CAMS Kalman filter", "linear MOS", "model"]
STORED_CAMS_END = "2026-11-30"
STORED_IBB_END = "2026-11-30"


# ---------------------------------------------------------------- downloads

def cams_runs(days: list[date]) -> pd.DataFrame:
    """Download the 00 UTC CAMS ensemble runs for these days and take the
    station cells, exactly as download_cams_forecast.py and extract_cams_points.py do."""
    import cdsapi
    import xarray as xr
    from gridtools import unzip_if_needed

    st = pd.read_csv(RAW / "ibb" / "stations.csv")
    points = {s["cams_point"] for s in tm.STATIONS if s["station"] in DISTRICT}
    st = st[st["Name"].isin(points)]
    client = cdsapi.Client(url=ADS_URL, quiet=True)
    var = {"pm25": "pm2p5_conc", "pm10": "pm10_conc", "no2": "no2_conc", "o3": "o3_conc"}
    frames = []
    for d0 in days:
        out_dir = LIVE / "cams" / f"{d0:%Y-%m-%d}"
        files = sorted(out_dir.glob("ENS_FORECAST_*.nc"))
        if not files:
            out_dir.mkdir(parents=True, exist_ok=True)
            tmp = out_dir / "download.zip"
            try:
                client.retrieve("cams-europe-air-quality-forecasts", {
                    "variable": list(CAMS_VARIABLES.values()), "model": ["ensemble"], "level": ["0"],
                    "date": [f"{d0:%Y-%m-%d}/{d0:%Y-%m-%d}"], "type": ["forecast"], "time": ["00:00"],
                    "leadtime_hour": [str(h) for h in range(72)], "data_format": "netcdf_zip", "area": AREA,
                }).download(str(tmp))
            except Exception as err:  # the run may not be published yet
                print(f"  CAMS {d0}: {err}")
                continue
            files = [f for f in unzip_if_needed(tmp, out_dir) if f.name.startswith("ENS_FORECAST_")]
        for f in files:
            with xr.open_dataset(f, decode_times=False) as ds:
                lat, lon = ds["latitude"].values, ds["longitude"].values
                lead = ds["time"].values.astype(int)
                for _, s in st.iterrows():
                    iy, ix = int(np.abs(lat - s.lat).argmin()), int(np.abs(lon - s.lon).argmin())
                    row = {"run_date": pd.Timestamp(d0), "lead_h": lead, "station": s.Name}
                    for k, v in var.items():
                        row[k] = ds[v].values[:, 0, iy, ix].round(2)
                    frames.append(pd.DataFrame(row))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def ibb_hours(start: date, end: date) -> pd.DataFrame:
    """Hourly IBB values for the live stations, start to end (Istanbul dates)."""
    st = pd.read_csv(RAW / "ibb" / "stations.csv")
    frames = []
    for name in sorted(DISTRICT):
        sid = st.loc[st["Name"] == name.replace("İBB ", ""), "Id"].iloc[0]
        params = {"StationId": sid, "StartDate": f"{start:%d.%m.%Y} 00:00:00", "EndDate": f"{end:%d.%m.%Y} 23:59:59"}
        data = None
        for attempt in range(4):
            try:
                r = requests.get(IBB + "GetAQIByStationId", params=params, timeout=120)
                r.raise_for_status()
                data = r.json()
                break
            except (requests.RequestException, ValueError) as err:
                print(f"  {name} retry {attempt + 1}: {err}")
                time.sleep(10 * (attempt + 1))
        if not data:
            continue
        wide = pd.json_normalize(data)
        conc = [c for c in wide.columns if c.startswith("Concentration.")]
        long = wide.melt(id_vars=["ReadTime"], value_vars=conc, var_name="label", value_name="value")
        long["pollutant"] = long["label"].str.replace("Concentration.", "", regex=False).map(pollutant_code)
        long["value"] = to_number(long["value"])
        long["time_utc"] = (pd.to_datetime(long["ReadTime"]) - pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).dt.tz_localize("UTC")
        long["station"] = name
        frames.append(long.dropna(subset=["pollutant"])[["station", "pollutant", "time_utc", "value"]])
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


# ---------------------------------------------------------------- forecast

def level(pol: str, v: float) -> int:
    if not np.isfinite(v):
        return -1
    return int(sum(v > x for x in LEVELS[pol]))


def build(issue: date, cams_new: pd.DataFrame, ibb_new: pd.DataFrame) -> pd.DataFrame:
    obs = tm.load_obs(extra=ibb_new)
    obs = obs[obs["time_utc"] < pd.Timestamp(issue, tz="UTC") + pd.Timedelta(hours=tm.ISSUE_HOUR_UTC)]
    obs_day, pers = tm.observed(obs)
    t = tm.build_table(obs_day, pers, tm.cams_daily(extra=cams_new))
    t["raw CAMS"] = t["raw_cams"]
    t = add_references(t, tm.between(t, tm.TRAIN))
    t = t[t["station"].isin(DISTRICT)].copy()
    t = t[[(s, p) in SERIES for s, p in zip(t["station"], t["pollutant"])]]
    conf = json.loads((FROZEN / "conformal.json").read_text())
    for col in ("model", "lower80", "upper80"):
        t[col] = np.nan
    for (pol, lead), g in t.groupby(["pollutant", "lead_day"]):
        ok = g["persistence"].notna() & g["cams_own"].notna()
        X = g.loc[ok, tm.FEATURES].to_numpy(dtype=float)
        base = g.loc[ok, "persistence"].to_numpy()
        q = conf[f"{pol}_day{lead}"]
        t.loc[ok[ok].index, "model"] = np.clip(base + tree_export.predict(FROZEN / f"{pol}_day{lead}_median.npz", X), 0, None)
        t.loc[ok[ok].index, "lower80"] = np.clip(base + tree_export.predict(FROZEN / f"{pol}_day{lead}_lower.npz", X) - q, 0, None)
        t.loc[ok[ok].index, "upper80"] = base + tree_export.predict(FROZEN / f"{pol}_day{lead}_upper.npz", X) + q
    sel = pd.read_csv(FROZEN / "selection.csv")
    t = t.merge(sel, on=["station", "pollutant", "lead_day"], how="left")
    t["forecast"] = [r[u] for r, u in zip(t[METHODS].to_dict("records"), t["use"])]
    return t


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--push", action="store_true", help="commit and push the dashboard files")
    p.add_argument("--issue-date", help="YYYY-MM-DD, for a test run of a past day (not logged)")
    p.add_argument("--offline", action="store_true", help="test with the stored files only, no downloads")
    a = p.parse_args()
    now = datetime.now(timezone.utc)
    test = a.issue_date is not None
    issue = date.fromisoformat(a.issue_date) if test else now.date()
    if not test and now.hour < tm.ISSUE_HOUR_UTC:
        raise SystemExit(f"too early: the frozen issue time is {tm.ISSUE_HOUR_UTC} UTC")
    LIVE.mkdir(parents=True, exist_ok=True)

    if a.offline:
        t = build(issue, None, None)
        print(t[t["issue_day"] == pd.Timestamp(issue)][["station", "pollutant", "lead_day", "use", "forecast", "lower80",
                                                      "upper80"] + METHODS].round(2).to_string(index=False))
        return

    # CAMS: every run since the stored file ends, cached in data/live/cams_points.csv
    cache = LIVE / "cams_points.csv"
    have = pd.read_csv(cache, parse_dates=["run_date"]) if cache.exists() else pd.DataFrame(columns=["run_date"])
    want = pd.date_range(pd.Timestamp(STORED_CAMS_END) + pd.Timedelta(days=1), pd.Timestamp(issue), freq="D")
    missing = [d.date() for d in want if d not in set(have["run_date"])]
    if missing:
        print(f"CAMS: downloading {len(missing)} run(s)")
        got = cams_runs(missing)
        if len(got):
            have = pd.concat([have, got], ignore_index=True)
            have.to_csv(cache, index=False)
    if pd.Timestamp(issue) not in set(have["run_date"]):
        raise SystemExit("today's CAMS run is not available yet")

    # IBB: hourly data since the stored files end, refreshed each run
    ibb_new = ibb_hours(date.fromisoformat(STORED_IBB_END) - timedelta(days=3), issue)
    ibb_new.to_parquet(LIVE / "ibb_recent.parquet", index=False)

    t = build(issue, have, ibb_new)
    today = t[t["issue_day"] == pd.Timestamp(issue)].copy()
    issued = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    today["issued_utc"] = issued if not test else "test run"
    cols = ["issued_utc", "issue_day", "target_day", "lead_day", "station", "pollutant", "use", "forecast",
            "lower80", "upper80"] + METHODS
    if test:
        print(today[cols].round(1).to_string(index=False))
        return

    log = pd.read_csv(LOG, parse_dates=["issue_day", "target_day"]) if LOG.exists() else pd.DataFrame(columns=cols)
    log = log[log["issue_day"] != pd.Timestamp(issue)]  # a rerun on the same day replaces the earlier rows
    log = pd.concat([log, today[cols]], ignore_index=True)
    # score earlier forecasts with the observed daily values now available
    od = t.drop_duplicates(["station", "pollutant", "target_day"]).set_index(["station", "pollutant", "target_day"])["obs"]
    log["observed"] = od.reindex(pd.MultiIndex.from_frame(log[["station", "pollutant", "target_day"]])).to_numpy()
    log.round(2).to_csv(LOG, index=False)

    # map page data
    latest = log[log["issue_day"] == log["issue_day"].max()]
    out = {"title": "Istanbul air pollution forecast, live", "issued_utc": issued,
           "note": "Live forecast with the frozen method. Municipality stations only (no PM2.5). "
                   "Alert levels are a draft, pending clinical review.",
           "forecasts": [], "districts": {}, "history": []}
    for _, r in latest.iterrows():
        out["forecasts"].append({"station": r["station"], "pollutant": r["pollutant"], "lead_day": int(r["lead_day"]),
                                 "target_day": str(pd.Timestamp(r["target_day"]).date()), "method": r["use"],
                                 "forecast": round(float(r["forecast"]), 1),
                                 "upper80": None if pd.isna(r["upper80"]) or r["use"] != "model" else round(float(r["upper80"]), 1),
                                 "level": level(r["pollutant"], r["forecast"])})
    for (dist, lead), g in latest.assign(district=latest["station"].map(DISTRICT)).groupby(["district", "lead_day"]):
        lv = max(level(p_, f) for p_, f in zip(g["pollutant"], g["forecast"]))
        out["districts"].setdefault(dist, {})[f"+{int(lead)} d"] = {"level": lv, "name": NAMES.get(lv, "no data"),
                                                                     "target_day": str(pd.Timestamp(g["target_day"].iloc[0]).date())}
    hist = log.dropna(subset=["observed"]).sort_values("target_day").groupby(["station", "pollutant", "lead_day"]).tail(14)
    out["history"] = [{"station": r.station, "pollutant": r.pollutant, "lead_day": int(r.lead_day),
                       "target_day": str(pd.Timestamp(r.target_day).date()), "forecast": round(float(r.forecast), 1),
                       "observed": round(float(r.observed), 1)} for r in hist.itertuples()]
    JSON_OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"issued {issued}: {len(today)} forecasts")

    if a.push:
        files = [str(LOG.relative_to(ROOT)), str(JSON_OUT.relative_to(ROOT))]
        subprocess.run(["git", "add", *files], cwd=ROOT, check=True)
        subprocess.run(["git", "commit", "-m", f"Live forecast issued {issued}"], cwd=ROOT, check=False)
        subprocess.run(["git", "push"], cwd=ROOT, check=False)


if __name__ == "__main__":
    main()
