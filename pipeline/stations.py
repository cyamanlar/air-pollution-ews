# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Common table format for station data from every source.

Every station table is saved as a long table with these columns:
    source, station_id, station_name, lat, lon, time_utc, pollutant, value, unit
time_utc is the start of the hour in UTC. Values are as reported, not cleaned.
"""
import re

import pandas as pd

COLUMNS = ["source", "station_id", "station_name", "lat", "lon",
           "time_utc", "pollutant", "value", "unit"]

_PATTERNS = [
    ("pm25", r"pm\s*2[.,]?5"),
    ("pm10", r"pm\s*10"),
    ("no2", r"\bno\s*2\b|nitrogen\s*dioxide|azot\s*dioksit"),
    ("o3", r"\bo\s*3\b|ozone|ozon"),
    ("so2", r"\bso\s*2\b"),
    ("co", r"\bco\b"),
    ("no", r"\bno\b"),
    ("nox", r"\bnox\b"),
]


def pollutant_code(label: str) -> str | None:
    """Map a column label such as 'PM 2.5 ( µg/m³ )' or 'NO2' to a short code."""
    text = str(label).lower().replace("_", " ")
    for code, pat in _PATTERNS:
        if re.search(pat, text):
            return code
    return None


def to_number(series: pd.Series) -> pd.Series:
    """Parse numbers written with a decimal comma or point."""
    if series.dtype.kind in "if":
        return series.astype(float)
    s = series.astype(str).str.strip().str.replace(" ", "", regex=False)
    both = s.str.contains(",") & s.str.contains(r"\.")
    s = s.where(~both, s.str.replace(".", "", regex=False))
    s = s.str.replace(",", ".", regex=False)
    return pd.to_numeric(s, errors="coerce")


def finish(df: pd.DataFrame) -> pd.DataFrame:
    for c in COLUMNS:
        if c not in df:
            df[c] = pd.NA
    df = df[COLUMNS].copy()
    df["time_utc"] = pd.to_datetime(df["time_utc"], utc=True)
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    return df.sort_values(["source", "station_id", "pollutant", "time_utc"])
