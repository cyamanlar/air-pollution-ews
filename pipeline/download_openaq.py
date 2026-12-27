# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Download hourly station data from OpenAQ for the Istanbul box.

Lists every fixed reference monitor inside the box, saves the station list,
then downloads hourly values for PM2.5, PM10, NO2 and O3.
The client library reads the user's credentials from local settings.

Outputs:
    data/raw/openaq/locations.csv
    data/raw/openaq/hourly_<sensor id>.parquet (one file per sensor)

Example:
    python pipeline/download_openaq.py --start 2019-01-01 --end 2026-01-01
    python pipeline/download_openaq.py --list-only
"""
import argparse
import time

import pandas as pd
from openaq import OpenAQ

from config import AREA, POLLUTANTS, RAW
from stations import finish, pollutant_code

OUT = RAW / "openaq"


def list_locations(client: OpenAQ) -> pd.DataFrame:
    north, west, south, east = AREA
    rows, page = [], 1
    while True:
        res = client.locations.list(bbox=(west, south, east, north), monitor=True,
                                    mobile=False, limit=1000, page=page)
        for loc in res.results:
            for s in loc.sensors:
                rows.append({
                    "location_id": loc.id, "station_name": loc.name,
                    "locality": loc.locality, "provider": loc.provider.name,
                    "owner": loc.owner.name, "lat": loc.coordinates.latitude,
                    "lon": loc.coordinates.longitude, "sensor_id": s.id,
                    "parameter": s.parameter.name, "unit": s.parameter.units,
                    "first_utc": loc.datetime_first.utc if loc.datetime_first else None,
                    "last_utc": loc.datetime_last.utc if loc.datetime_last else None,
                })
        if len(res.results) < 1000:
            break
        page += 1
    return pd.DataFrame(rows)


def hourly(client: OpenAQ, sensor_id: int, start: str, end: str) -> pd.DataFrame:
    rows, page = [], 1
    while True:
        res = client.measurements.list(sensors_id=sensor_id, data="hours",
                                       datetime_from=start, datetime_to=end,
                                       limit=1000, page=page)
        for m in res.results:
            rows.append({"time_utc": m.period.datetime_from.utc, "value": m.value,
                         "coverage_pct": m.coverage.percent_coverage if m.coverage else None})
        if len(res.results) < 1000:
            break
        page += 1
        time.sleep(0.2)
    return pd.DataFrame(rows)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", default="2019-01-01")
    p.add_argument("--end", default="2026-01-01")
    p.add_argument("--list-only", action="store_true")
    a = p.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    client = OpenAQ()
    try:
        locs = list_locations(client)
        locs["pollutant"] = locs["parameter"].map(pollutant_code)
        locs.to_csv(OUT / "locations.csv", index=False)
        keep = locs[locs["pollutant"].isin(POLLUTANTS)]
        print(f"{locs['location_id'].nunique()} monitors in the box, "
              f"{len(keep)} sensors for {POLLUTANTS}")
        if a.list_only:
            return
        for _, s in keep.iterrows():
            target = OUT / f"hourly_{s.sensor_id}.parquet"
            if target.exists():
                continue
            print(f"sensor {s.sensor_id} {s.station_name} {s.pollutant}")
            df = hourly(client, int(s.sensor_id), a.start, a.end)
            df["source"] = "openaq"
            df["station_id"] = f"openaq-{s.location_id}"
            df["station_name"] = s.station_name
            df["lat"], df["lon"] = s.lat, s.lon
            df["pollutant"], df["unit"] = s.pollutant, s.unit
            finish(df).to_parquet(target, index=False)
    finally:
        client.close()


if __name__ == "__main__":
    main()
