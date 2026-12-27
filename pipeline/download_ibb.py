# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Download hourly station data from the Istanbul Metropolitan Municipality
open data portal (air quality station measurement web service).

Saves the station list, then one file per station with hourly values for every
pollutant the service returns. Times from the service are Istanbul local time
and are converted to UTC. No account is needed.

Outputs:
    data/raw/ibb/stations.csv
    data/raw/ibb/hourly_<station id>.parquet

Example:
    python pipeline/download_ibb.py --start 2019-01 --end 2025-12
"""
import argparse
import calendar
import time

import pandas as pd
import requests

from config import RAW, TURKEY_UTC_OFFSET_HOURS, months
from stations import finish, pollutant_code, to_number

BASE = "https://api.ibb.gov.tr/havakalitesi/OpenDataPortalHandler/"
OUT = RAW / "ibb"


def get_json(endpoint: str, params: dict | None = None):
    for attempt in range(4):
        try:
            r = requests.get(BASE + endpoint, params=params, timeout=120)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as err:
            print(f"  retry {attempt + 1}: {err}")
            time.sleep(5 * (attempt + 1))
    return None


def parse_location(text: str):
    """The service gives locations as text such as 'POINT (28.9 41.0)'."""
    nums = [float(x) for x in pd.Series([str(text)]).str.findall(r"-?\d+\.\d+")[0]]
    if len(nums) < 2:
        return None, None
    a, b = nums[:2]
    # latitude in Istanbul is about 41, longitude about 29
    return (a, b) if abs(a - 41) < abs(b - 41) else (b, a)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", required=True, help="first month, YYYY-MM")
    p.add_argument("--end", required=True, help="last month, YYYY-MM")
    a = p.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    st = pd.DataFrame(get_json("GetAQIStations") or [])
    if st.empty:
        raise SystemExit("no station list returned, check the service")
    st[["lat", "lon"]] = st["Location"].apply(lambda t: pd.Series(parse_location(t)))
    st.to_csv(OUT / "stations.csv", index=False)
    print(f"{len(st)} stations")

    for _, s in st.iterrows():
        target = OUT / f"hourly_{s.Id}.parquet"
        if target.exists():
            continue
        frames = []
        for year, month in months(a.start, a.end):
            last = calendar.monthrange(year, month)[1]
            params = {"StationId": s.Id,
                      "StartDate": f"01.{month:02d}.{year} 00:00:00",
                      "EndDate": f"{last:02d}.{month:02d}.{year} 23:59:59"}
            data = get_json("GetAQIByStationId", params)
            if data:
                frames.append(pd.json_normalize(data))
            time.sleep(0.5)
        if not frames:
            print(f"{s.Name}: no data")
            continue
        wide = pd.concat(frames, ignore_index=True)
        wide.to_parquet(OUT / f"wide_{s.Id}.parquet", index=False)  # untouched copy
        conc = [c for c in wide.columns if c.startswith("Concentration.")]
        long = wide.melt(id_vars=["ReadTime"], value_vars=conc,
                         var_name="label", value_name="value")
        long["pollutant"] = long["label"].str.replace("Concentration.", "", regex=False).map(pollutant_code)
        long["value"] = to_number(long["value"])
        local = pd.to_datetime(long["ReadTime"])
        long["time_utc"] = (local - pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).dt.tz_localize("UTC")
        long["source"] = "ibb"
        long["station_id"] = f"ibb-{s.Id}"
        long["station_name"] = s.Name
        long["lat"], long["lon"] = s.lat, s.lon
        long["unit"] = "ug/m3 (to confirm)"
        finish(long.dropna(subset=["pollutant"])).to_parquet(target, index=False)
        print(f"{s.Name}: {len(long)} values")


if __name__ == "__main__":
    main()
