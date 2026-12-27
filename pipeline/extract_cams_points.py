# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Pull the CAMS forecast at station locations into one small table.

For every daily CAMS file in data/raw/cams_forecast/ and every municipality
station in data/raw/ibb/stations.csv, takes the nearest 0.1 degree grid cell
and writes all lead hours and the four pollutants.

Output:
    data/processed/cams_forecast_at_points.csv.gz
    columns: run_date, lead_h, station, pm25, pm10, no2, o3  (ug/m3)

Example:
    python pipeline/extract_cams_points.py
"""
import numpy as np
import pandas as pd
import xarray as xr

from config import PROCESSED, RAW

VARS = {"pm25": "pm2p5_conc", "pm10": "pm10_conc", "no2": "no2_conc", "o3": "o3_conc"}


def main() -> None:
    st = pd.read_csv(RAW / "ibb" / "stations.csv")
    files = sorted((RAW / "cams_forecast").glob("*/ENS_FORECAST_*.nc"))
    if not files:
        raise SystemExit("no CAMS files found, run download_cams_forecast.py first")
    frames = []
    for f in files:
        run = f.stem.replace("ENS_FORECAST_", "")
        with xr.open_dataset(f, decode_times=False) as ds:
            lat, lon = ds["latitude"].values, ds["longitude"].values
            lead = ds["time"].values.astype(int)
            for _, s in st.iterrows():
                iy = int(np.abs(lat - s.lat).argmin())
                ix = int(np.abs(lon - s.lon).argmin())
                row = {"run_date": run, "lead_h": lead, "station": s.Name}
                for k, v in VARS.items():
                    row[k] = ds[v].values[:, 0, iy, ix].round(2)
                frames.append(pd.DataFrame(row))
    out = pd.concat(frames, ignore_index=True)
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_csv(PROCESSED / "cams_forecast_at_points.csv.gz", index=False)
    print(f"{len(files)} forecast days, {st.shape[0]} stations, {len(out)} rows")


if __name__ == "__main__":
    main()
