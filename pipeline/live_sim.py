# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Read recent hourly values of the two national network (SIM) pilot stations.

The national network has no documented public API. This script sends the same
request as the public "station data download" form of sim.csb.gov.tr, so it
replaces the manual Excel export. It makes two requests per run and waits
between them. The site answers only from some networks, so run it on the
project computer.

live_forecast.py uses sim_hours() and quality(). Run alone with --check, it prints
    1. how old the newest value of each pollutant is,
    2. how many of the last 24 hours before the 10 UTC issue time have a value
       (persistence needs at least 18),
    3. how well the values agree with the stored manual exports.
    4. which series the quality check would withhold.
Nothing is written to disk.

The quality check never changes a value. A series either gets the forecast of
the frozen method from the values as reported, or no forecast that day.

Example:
    python pipeline/live_sim.py --check
"""
import argparse
import re
import time
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

from config import PROCESSED, TURKEY_UTC_OFFSET_HOURS
from stations import to_number

BASE = "https://sim.csb.gov.tr"
FORM = BASE + "/STN/STN_Report/StationDataDownloadNew"
STATIONS = {  # identifiers used by the download form
    "575665d7-e92d-4a1c-bc0d-ea9d5dcc5ed9": "SIM Sultangazi",
    "c83902d3-a077-48aa-83b5-046ce9d13027": "SIM Ümraniye",
}
EXPORT_ID = {"SIM Sultangazi": "sim-istanbul-sultangazi-mthm", "SIM Ümraniye": "sim-istanbul-umraniye-mthm"}
PARAMETERS = {"PM25": "pm25", "PM10": "pm10", "NO2": "no2", "O3": "o3"}
HOURLY = "8"
WAIT_S = 3
ISSUE_HOUR_UTC = 10
MIN_HOURS = 18
STUCK_HOURS = 6  # as in package_e.py
RECORD_FACTOR = 1.5


def parse(payload: dict) -> pd.DataFrame:
    """Turn the JSON answer of the form into rows of station, pollutant, time_utc, value."""
    if not payload.get("Result"):
        raise RuntimeError(f"the service returned no data: {payload.get('FeedBack')}")
    rows = (payload.get("Object") or {}).get("Data") or []
    if not rows:
        raise RuntimeError("the service returned an empty table")
    wide = pd.DataFrame(rows)
    wide["station"] = wide["Stationid"].map(STATIONS)
    cols = [c for c in PARAMETERS if c in wide.columns]
    long = wide.melt(id_vars=["station", "ReadTime"], value_vars=cols, var_name="p", value_name="value")
    long["pollutant"] = long["p"].map(PARAMETERS)
    long["value"] = to_number(long["value"])
    long["time_utc"] = (pd.to_datetime(long["ReadTime"]) - pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).dt.tz_localize("UTC")
    long = long.dropna(subset=["station", "value"])
    return long[["station", "pollutant", "time_utc", "value"]].drop_duplicates(["station", "pollutant", "time_utc"], keep="last")


def sim_hours(start: date, end: date) -> pd.DataFrame:
    """Hourly SIM values from start to end (Istanbul dates), same columns as ibb_hours in live_forecast.py."""
    with requests.Session() as s:
        s.headers["User-Agent"] = "air-pollution-ews (non-commercial research)"
        page = s.get(FORM, timeout=120)
        page.raise_for_status()
        m = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page.text)
        if not m:
            raise RuntimeError("the download form has changed: no form token found")
        time.sleep(WAIT_S)
        data = [("__RequestVerificationToken", m.group(1)), ("StationType", "1"), ("DataPeriods", HOURLY),
                ("StartDateTime", f"{start:%d.%m.%Y} 00:00"), ("EndDateTime", f"{end:%d.%m.%Y} 23:00")]
        data += [("StationIds", i) for i in STATIONS] + [("Parameters", p) for p in PARAMETERS]
        r = s.post(FORM + "Data", data=data, headers={"X-Requested-With": "XMLHttpRequest"}, timeout=120)
        r.raise_for_status()
        return parse(r.json())


def freshness(d: pd.DataFrame, now: pd.Timestamp) -> pd.DataFrame:
    """Age of the newest value, and hours available for persistence at the latest issue time."""
    issue = now.normalize() + pd.Timedelta(hours=ISSUE_HOUR_UTC)
    if now < issue:
        issue -= pd.Timedelta(days=1)
    rows = []
    for (st, pol), g in d.groupby(["station", "pollutant"]):
        n = int(((g["time_utc"] >= issue - pd.Timedelta(hours=24)) & (g["time_utc"] < issue)).sum())
        rows.append({"station": st, "pollutant": pol, "newest_utc": g["time_utc"].max(),
                     "age_h": round((now - g["time_utc"].max()).total_seconds() / 3600, 1),
                     "hours_before_issue": n, "enough": n >= MIN_HOURS})
    return pd.DataFrame(rows)


def record_limits(stored: pd.DataFrame) -> dict:
    """Per series: the highest hourly value and the largest one-hour peak above both neighbours in the stored exports."""
    out = {}
    for st, sid in EXPORT_ID.items():
        for pol in PARAMETERS.values():
            v = stored[(stored["station_id"] == sid) & (stored["pollutant"] == pol)]
            v = v.drop_duplicates("time_utc").set_index("time_utc")["value"].sort_index().dropna()
            if len(v):
                out[(st, pol)] = (float(v.max()), float(_peak(v.asfreq("h")).max()))
    return out


def _peak(v: pd.Series) -> pd.Series:
    """How far each hour lies above the higher of its two neighbours (missing if a neighbour is missing)."""
    return v - pd.concat([v.shift(1), v.shift(-1)], axis=1).max(axis=1, skipna=False)


def fault(v: pd.Series, highest: float, peak: float) -> str | None:
    """Reason to withhold a series, from its hourly values in the 24 hours before the issue time, or None."""
    v = v.dropna()
    v = v[v >= 0]  # the frozen methods drop negative values too
    if len(v) < MIN_HOURS:
        return f"only {len(v)} of 24 hours"
    h = v.asfreq("h")
    run = h.groupby((h != h.shift()).cumsum()).transform("size")
    if ((run >= STUCK_HOURS) & h.notna()).any():
        return f"same value for {int(run[h.notna()].max())} hours"
    if v.max() > RECORD_FACTOR * highest:
        return "value far above the station record"
    if _peak(h).max() > RECORD_FACTOR * peak:
        return "one-hour peak far above the station record"
    return None


def quality(d: pd.DataFrame, stored: pd.DataFrame, issue_time: pd.Timestamp) -> dict:
    """Series to withhold at this issue time, with the reason. Empty if all are fine."""
    window = d[(d["time_utc"] >= issue_time - pd.Timedelta(hours=24)) & (d["time_utc"] < issue_time)]
    bad = {}
    for (st, pol), (highest, peak) in record_limits(stored).items():
        v = window[(window["station"] == st) & (window["pollutant"] == pol)].set_index("time_utc")["value"].sort_index()
        reason = fault(v, highest, peak)
        if reason:
            bad[(st, pol)] = reason
    return bad


def agreement(d: pd.DataFrame, stored: pd.DataFrame) -> pd.DataFrame:
    """Compare with the manual exports on the hours that both have."""
    stored = stored[stored["station_id"].isin(EXPORT_ID.values())].copy()
    stored["station"] = stored["station_id"].map({v: k for k, v in EXPORT_ID.items()})
    both = d.merge(stored[["station", "pollutant", "time_utc", "value"]].dropna(), on=["station", "pollutant", "time_utc"],
                   suffixes=("", "_export"))
    both["diff"] = (both["value"] - both["value_export"]).abs()
    return both.groupby(["station", "pollutant"])["diff"].agg(hours="size", mean_abs_diff="mean", max_abs_diff="max").reset_index()


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--check", action="store_true", required=True, help="print the checks")
    p.parse_args()
    now = pd.Timestamp(datetime.now(timezone.utc))
    today = (now + pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).date()
    stored = pd.read_parquet(PROCESSED / "stations_sim.parquet")
    last = stored.loc[stored["station_id"].isin(EXPORT_ID.values()) & stored["value"].notna(), "time_utc"].max()
    start = min(last.date() - timedelta(days=7), today - timedelta(days=3))
    d = sim_hours(start, today)
    print(f"read {len(d)} values from {start} to {today}, now {now:%Y-%m-%d %H:%M} UTC\n")
    print(freshness(d, now).to_string(index=False))
    print("\nagreement with the manual exports (ug/m3)")
    print(agreement(d, stored).round(3).to_string(index=False))
    issue = now.normalize() + pd.Timedelta(hours=ISSUE_HOUR_UTC)
    bad = quality(d, stored, issue if now >= issue else issue - pd.Timedelta(days=1))
    print("\nwithheld:", "; ".join(f"{s} {p}: {why}" for (s, p), why in bad.items()) or "none")


if __name__ == "__main__":
    main()
