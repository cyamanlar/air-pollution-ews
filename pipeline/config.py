# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Shared settings for the download and audit scripts.

Run every script from the repository root, for example:
    python pipeline/download_era5.py --start 2019-01 --end 2026-11
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
EXTERNAL = ROOT / "data" / "external"

# Istanbul province with a small buffer, as [north, west, south, east] in degrees.
# The province spans roughly 40.8 to 41.6 N and 28.0 to 29.9 E.
AREA = [41.75, 27.75, 40.50, 30.25]

# Data store endpoints. Credentials are read by the client library from the
# user's own local settings and are never stored in this repository.
CDS_URL = "https://cds.climate.copernicus.eu/api"
ADS_URL = "https://ads.atmosphere.copernicus.eu/api"

POLLUTANTS = ["pm25", "pm10", "no2", "o3"]

CAMS_VARIABLES = {
    "pm25": "particulate_matter_2.5um",
    "pm10": "particulate_matter_10um",
    "no2": "nitrogen_dioxide",
    "o3": "ozone",
}

ERA5_VARIABLES = [
    "boundary_layer_height",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
    "2m_temperature",
    "2m_dewpoint_temperature",
    "total_precipitation",
    "surface_pressure",
    "surface_solar_radiation_downwards",
    "total_cloud_cover",
    "friction_velocity",
]

# Turkey has used UTC+3 all year since 2016. Local station times are converted
# to UTC with this offset. Check the convention on the first real export.
TURKEY_UTC_OFFSET_HOURS = 3


def months(start: str, end: str):
    """Yield (year, month) pairs from 'YYYY-MM' to 'YYYY-MM' inclusive."""
    y, m = map(int, start.split("-"))
    ye, me = map(int, end.split("-"))
    while (y, m) <= (ye, me):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def in_area(lat: float, lon: float) -> bool:
    north, west, south, east = AREA
    return south <= lat <= north and west <= lon <= east
