# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Download the CAMS European air quality reanalysis and keep only Istanbul.

The reanalysis has no area option, so each monthly file covers all of
Europe and is large. The script downloads one variable and month at a time,
cuts it to the Istanbul box, saves the small file and deletes the large one.

It asks for the validated reanalysis first and falls back to the interim
version (newer, not fully quality controlled) when the validated one is not
published yet. The version used is written into the file name.

Example:
    python pipeline/download_cams_reanalysis.py --start 2019-01 --end 2025-12
"""
import argparse
import shutil

import cdsapi
import xarray as xr

from config import ADS_URL, CAMS_VARIABLES, RAW, months
from gridtools import crop_to_area, unzip_if_needed

DATASET = "cams-europe-air-quality-reanalyses"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--start", required=True, help="first month, YYYY-MM")
    p.add_argument("--end", required=True, help="last month, YYYY-MM")
    p.add_argument("--pollutants", nargs="+", default=list(CAMS_VARIABLES),
                   choices=list(CAMS_VARIABLES))
    a = p.parse_args()

    client = cdsapi.Client(url=ADS_URL)
    out_root = RAW / "cams_reanalysis"
    out_root.mkdir(parents=True, exist_ok=True)
    for year, month in months(a.start, a.end):
        for key in a.pollutants:
            stem = f"{key}_{year}-{month:02d}"
            if list(out_root.glob(f"{stem}_*.nc")):
                print(f"skip {stem}")
                continue
            work = out_root / f"_tmp_{stem}"
            work.mkdir(exist_ok=True)
            saved = False
            for version in ("validated_reanalysis", "interim_reanalysis"):
                request = {
                    "variable": [CAMS_VARIABLES[key]],
                    "model": ["ensemble"],
                    "level": ["0"],
                    "type": [version],
                    "year": [str(year)],
                    "month": [f"{month:02d}"],
                }
                tmp = work / "download.zip"
                print(f"request {stem} ({version})")
                try:
                    client.retrieve(DATASET, request).download(str(tmp))
                except Exception as err:
                    print(f"  not available as {version}: {err}")
                    continue
                files = unzip_if_needed(tmp, work)
                parts = []
                for f in files:
                    with xr.open_dataset(f) as ds:
                        parts.append(crop_to_area(ds).load())
                small = xr.merge(parts)
                small.to_netcdf(out_root / f"{stem}_{version.split('_')[0]}.nc")
                saved = True
                break
            shutil.rmtree(work, ignore_errors=True)
            if not saved:
                print(f"  FAILED {stem}")


if __name__ == "__main__":
    main()
