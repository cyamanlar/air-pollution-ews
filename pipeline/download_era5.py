# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Download hourly ERA5 single-level meteorology for the Istanbul box.

One request per month. Files go to data/raw/era5/YYYY-MM/.
Months that already exist are skipped, so the script can be re-run safely.

Example:
    python pipeline/download_era5.py --start 2019-01 --end 2026-11
"""
import argparse

import cdsapi

from config import AREA, CDS_URL, ERA5_VARIABLES, RAW, months
from gridtools import unzip_if_needed

DATASET = "reanalysis-era5-single-levels"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", required=True, help="first month, YYYY-MM")
    p.add_argument("--end", required=True, help="last month, YYYY-MM")
    a = p.parse_args()

    client = cdsapi.Client(url=CDS_URL)
    for year, month in months(a.start, a.end):
        out_dir = RAW / "era5" / f"{year}-{month:02d}"
        if out_dir.exists() and any(out_dir.glob("*.nc")):
            print(f"skip {out_dir.name} (already downloaded)")
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        request = {
            "product_type": ["reanalysis"],
            "variable": ERA5_VARIABLES,
            "year": [str(year)],
            "month": [f"{month:02d}"],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": AREA,
            "data_format": "netcdf",
            "download_format": "zip",
        }
        tmp = out_dir / "download.zip"
        print(f"request ERA5 {year}-{month:02d}")
        client.retrieve(DATASET, request).download(str(tmp))
        files = unzip_if_needed(tmp, out_dir)
        print(f"  saved {len(files)} file(s) in {out_dir}")


if __name__ == "__main__":
    main()
