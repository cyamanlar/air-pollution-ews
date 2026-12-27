# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Download CAMS European air quality forecasts (ensemble median, surface).

These are the raw CAMS forecasts used as baseline 2 and as the main ML input.
The data store keeps a rolling archive of about three years, so start no
earlier than the oldest month it still offers.

The run starting at 00 UTC is downloaded with lead times 0 to 71 hours. In
Istanbul time (UTC+3) this covers tomorrow (lead 21 to 44) and the day after
(lead 45 to 68).

Use --type analysis to download the daily CAMS analysis instead (lead time 0,
all 24 hours of each day).

Example:
    python pipeline/download_cams_forecast.py --start 2024-01 --end 2026-11
"""
import argparse
import calendar
from datetime import date

import cdsapi

from config import ADS_URL, AREA, CAMS_VARIABLES, RAW, months
from gridtools import unzip_if_needed

DATASET = "cams-europe-air-quality-forecasts"


def chunks(year: int, month: int, days: int):
    last = calendar.monthrange(year, month)[1]
    d = 1
    while d <= last:
        e = min(d + days - 1, last)
        yield date(year, month, d), date(year, month, e)
        d = e + 1


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", required=True, help="first month, YYYY-MM")
    p.add_argument("--end", required=True, help="last month, YYYY-MM")
    p.add_argument("--type", choices=["forecast", "analysis"], default="forecast")
    p.add_argument("--days-per-request", type=int, default=7,
                   help="smaller requests are less likely to hit size limits")
    a = p.parse_args()

    client = cdsapi.Client(url=ADS_URL)
    today = date.today()
    for year, month in months(a.start, a.end):
        for d0, d1 in chunks(year, month, a.days_per_request):
            if d0 >= today:
                break
            d1 = min(d1, today)
            out_dir = RAW / f"cams_{a.type}" / f"{d0:%Y-%m-%d}_{d1:%Y-%m-%d}"
            if out_dir.exists() and any(out_dir.glob("*.nc")):
                print(f"skip {out_dir.name}")
                continue
            out_dir.mkdir(parents=True, exist_ok=True)
            if a.type == "forecast":
                times, leads = ["00:00"], [str(h) for h in range(72)]
            else:
                times, leads = [f"{h:02d}:00" for h in range(24)], ["0"]
            request = {
                "variable": list(CAMS_VARIABLES.values()),
                "model": ["ensemble"],
                "level": ["0"],
                "date": [f"{d0:%Y-%m-%d}/{d1:%Y-%m-%d}"],
                "type": [a.type],
                "time": times,
                "leadtime_hour": leads,
                "data_format": "netcdf_zip",
                "area": AREA,
            }
            tmp = out_dir / "download.zip"
            print(f"request CAMS {a.type} {d0} to {d1}")
            try:
                client.retrieve(DATASET, request).download(str(tmp))
            except Exception as err:  # keep going, log the month for the audit
                print(f"  FAILED {d0} to {d1}: {err}")
                continue
            files = unzip_if_needed(tmp, out_dir)
            print(f"  saved {len(files)} file(s) in {out_dir}")


if __name__ == "__main__":
    main()
