# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Read Excel exports from the national air quality network (SIM) download page.

The download page has no public API, so exports are made by hand (see
docs/04-data-sources.md). Put the .xlsx files in data/raw/sim/. Name each file
after the station, for example 'Kadikoy_2024.xlsx', unless the file itself
already names the station.

The reader finds the header row (the one that contains 'Tarih' or 'Date'),
treats every other column as a measurement, and writes one long table.
Times are Istanbul local time and are converted to UTC.
The export layout is checked on the first real files and this reader is
adjusted if needed.

Output:
    data/processed/stations_sim.parquet

Example:
    python pipeline/read_sim_exports.py
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

from config import PROCESSED, RAW, TURKEY_UTC_OFFSET_HOURS
from stations import finish, pollutant_code, to_number

IN = RAW / "sim"


def find_header(raw: pd.DataFrame) -> int:
    for i in range(min(len(raw), 40)):
        cells = [str(x).strip().lower() for x in raw.iloc[i].tolist()]
        if any(c.startswith(("tarih", "date")) for c in cells):
            return i
    raise ValueError("no header row with 'Tarih' or 'Date' found")


def parse_times(col: pd.Series) -> pd.Series:
    """Accept real Excel dates, ISO text (2025-12-13 21:00:00) or Turkish text (13.12.2025 21:00)."""
    if pd.api.types.is_datetime64_any_dtype(col):
        return col
    text = col.astype(str).str.strip()
    iso = pd.to_datetime(text, errors="coerce", format="ISO8601")
    tr = pd.to_datetime(text, errors="coerce", dayfirst=True, format="mixed")
    return iso.fillna(tr)


def station_from(label: str, file: Path) -> str:
    """Use the part before the pollutant name if the column has one."""
    parts = re.split(r"\s+-\s+|\s*\|\s*", str(label))
    if len(parts) > 1 and pollutant_code(parts[-1]):
        return " - ".join(parts[:-1]).strip()
    return re.sub(r"[_-]?\d{4}$", "", file.stem).replace("_", " ").strip()


def slug(name: str) -> str:
    """'İstanbul - Fikirtepe -MTHM' becomes 'istanbul-fikirtepe-mthm'."""
    plain = unicodedata.normalize("NFKD", name.replace("ı", "i")).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", plain.lower()).strip("-")


def read_one(file: Path) -> pd.DataFrame:
    frames = []
    for sheet, raw in pd.read_excel(file, sheet_name=None, header=None).items():
        if raw.dropna(how="all").empty:
            continue
        h = find_header(raw)
        top = raw.iloc[h].ffill()
        tpos = next(i for i, c in enumerate(raw.iloc[h])
                    if str(c).strip().lower().startswith(("tarih", "date")))
        second = raw.iloc[h + 1] if h + 1 < len(raw) else None
        if second is not None and any(pollutant_code(c) for c in second.dropna()):
            # two header rows: station names on top (merged cells), parameters below
            labels = [f"{top.iloc[i]} | {second.iloc[i]}" if i != tpos else "Tarih"
                      for i in range(raw.shape[1])]
            start = h + 2
        else:
            labels = [str(c).strip() for c in raw.iloc[h]]
            start = h + 1
        df = raw.iloc[start:].copy()
        df.columns = labels
        tcol = labels[tpos]
        df[tcol] = parse_times(df[tcol])
        df = df[df[tcol].notna()]
        for col in df.columns:
            code = pollutant_code(col)
            if col == tcol or code is None:
                continue
            unit = re.search(r"\(([^)]*)\)", col)
            local = df[tcol]
            name = station_from(col, file)
            frames.append(pd.DataFrame({
                "source": "sim",
                "station_id": "sim-" + slug(name),
                "station_name": name,
                "time_utc": (local - pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)).dt.tz_localize("UTC"),
                "pollutant": code,
                "value": to_number(df[col]).values,
                "unit": unit.group(1).strip() if unit else None,
            }))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def main() -> None:
    files = sorted(IN.glob("*.xls*"))
    if not files:
        raise SystemExit(f"no Excel files in {IN}")
    frames = []
    for f in files:
        try:
            df = read_one(f)
            print(f"{f.name}: {len(df)} values, pollutants {sorted(df['pollutant'].unique())}")
            frames.append(df)
        except Exception as err:
            print(f"{f.name}: could not read ({err})")
    out = finish(pd.concat(frames, ignore_index=True)).drop_duplicates(
        subset=["station_id", "pollutant", "time_utc"])
    PROCESSED.mkdir(parents=True, exist_ok=True)
    out.to_parquet(PROCESSED / "stations_sim.parquet", index=False)
    print(f"saved {len(out)} values from {out['station_id'].nunique()} stations")


if __name__ == "__main__":
    main()
