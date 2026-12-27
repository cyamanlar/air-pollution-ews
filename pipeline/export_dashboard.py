# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Export test year forecasts and alert levels for the map dashboard (step 8).

Writes one JSON file that the static page in dashboard/ reads. It holds, for
each pilot station, pollutant and lead day, the observed daily value, the
forecast that the alert rules use (the method chosen per series in 2025) and the
80 % interval, plus the daily alert level of each pilot district.

This is a replay of the test year (December 2025 to November 2026). It is not a
live forecast.

Inputs:  data/processed/model/predictions.csv, skill_check.csv
         data/processed/alerts/district_days.csv
         data/raw/ibb/stations.csv
Output:  dashboard/data/forecasts.json

Example:
    python pipeline/export_dashboard.py
"""
import json

import numpy as np
import pandas as pd

from alert_rules import LEVELS, NAMES, chosen_forecast
from config import PROCESSED, RAW, ROOT

OUT = ROOT / "dashboard" / "data" / "forecasts.json"

# Map position of each pilot station. Municipality (IBB) stations use their
# published coordinates. National network (SIM) exports carry no coordinates,
# so SIM stations are drawn next to the municipality station of the same
# district and marked as approximate.
STATIONS = [
    {"station": "SIM Sultangazi", "district": "Sultangazi", "network": "National (SIM)", "near": "Sultangazi 1", "approx": True},
    {"station": "İBB Sultangazi 1", "district": "Sultangazi", "network": "Municipality (İBB)", "near": "Sultangazi 1", "approx": False},
    {"station": "İBB Sultangazi 2", "district": "Sultangazi", "network": "Municipality (İBB)", "near": "Sultangazi 2", "approx": False},
    {"station": "SIM Ümraniye", "district": "Ümraniye", "network": "National (SIM)", "near": "Ümraniye 1", "approx": True},
    {"station": "İBB Ümraniye 1", "district": "Ümraniye", "network": "Municipality (İBB)", "near": "Ümraniye 1", "approx": False},
]
APPROX_OFFSET = (0.006, -0.008)  # degrees, so the two markers do not overlap


def rounded(s: pd.Series) -> list:
    return [None if not np.isfinite(v) else round(float(v), 1) for v in s.to_numpy(dtype=float)]


def main() -> None:
    pred = pd.read_csv(PROCESSED / "model" / "predictions.csv", parse_dates=["issue_day", "target_day"])
    skill = pd.read_csv(PROCESSED / "model" / "skill_check.csv")
    p = chosen_forecast(pred, skill)
    p["lower"] = np.where(p["use"] == "model", p["lower80"], np.nan)
    p["upper"] = np.where(p["use"] == "model", p["upper80"], np.nan)
    days = pd.date_range("2025-12-01", "2026-11-30", freq="D")
    meta = pd.read_csv(RAW / "ibb" / "stations.csv").set_index("Name")

    stations = []
    for s in STATIONS:
        lat, lon = float(meta.loc[s["near"], "lat"]), float(meta.loc[s["near"], "lon"])
        if s["approx"]:
            lat, lon = lat + APPROX_OFFSET[0], lon + APPROX_OFFSET[1]
        series = {}
        for (pol, lead), g in p[p["station"] == s["station"]].groupby(["pollutant", "lead_day"]):
            g = g.set_index("target_day").reindex(days)
            series.setdefault(pol, {})[str(lead)] = {
                "method": str(g["use"].dropna().iloc[0]) if g["use"].notna().any() else None,
                "obs": rounded(g["obs"]), "forecast": rounded(g["forecast"]),
                "lower": rounded(g["lower"]), "upper": rounded(g["upper"]),
            }
        stations.append({"name": s["station"], "district": s["district"], "network": s["network"],
                         "lat": round(lat, 5), "lon": round(lon, 5), "approximate_location": s["approx"],
                         "series": series})

    dd = pd.read_csv(PROCESSED / "alerts" / "district_days.csv", parse_dates=["target_day"])
    districts = {}
    for (dist, lead), g in dd.groupby(["district", "lead_day"]):
        g = g.set_index("target_day").reindex(days)
        districts.setdefault(dist, {})[str(lead)] = {
            "level_forecast": rounded(g["level_fc"]), "level_observed": rounded(g["level_obs"]),
            "level_upper": rounded(g["level_upper"]),
        }

    out = {
        "title": "Istanbul air pollution forecast, test year replay",
        "note": "Replay of the test year. Not a live forecast. Alert levels and messages are a draft, pending clinical review.",
        "days": [d.strftime("%Y-%m-%d") for d in days],
        "levels": {"names": NAMES, "thresholds": {k: list(v) for k, v in LEVELS.items()}},
        "units": "µg/m³, daily mean (O3: highest 8 hour mean)",
        "stations": stations,
        "districts": districts,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size / 1024:.0f} kB)")


if __name__ == "__main__":
    main()
