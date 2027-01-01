# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Score the second alert rule beside the frozen one on the public live log.

Both rules warn when the NO2 forecast for tomorrow at SIM Sultangazi is above
60 ug/m3. The frozen rule uses the chosen method, the second rule uses CAMS
with the 30 day running bias correction (docs/14-second-alert-rule.md). The
script changes nothing and only prints. It counts a forecast only if it was
issued before its target day began in Istanbul.

Example:
    python pipeline/score_second_rule.py
"""
import pandas as pd

from alert_rules import LEVELS
from config import ROOT, TURKEY_UTC_OFFSET_HOURS
from verification import wilson

LOG = ROOT / "dashboard" / "data" / "live_log.csv"
STATION, POLLUTANT, LEAD = "SIM Sultangazi", "no2", 1
RULES = {"frozen rule": "forecast", "second rule": "CAMS bias corrected"}


def score(log: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    d = log[(log["station"] == STATION) & (log["pollutant"] == POLLUTANT) & (log["lead_day"] == LEAD)]
    day_start = pd.to_datetime(d["target_day"]).dt.tz_localize("UTC") - pd.Timedelta(hours=TURKEY_UTC_OFFSET_HOURS)
    d = d[pd.to_datetime(d["issued_utc"], utc=True) < day_start]
    d = d.dropna(subset=["observed", *RULES.values()])
    limit = LEVELS[POLLUTANT][1]
    event = d["observed"] > limit
    rows = []
    for name, col in RULES.items():
        warn = d[col] > limit
        hit, false = int((warn & event).sum()), int((warn & ~event).sum())
        low, high = wilson(hit, int(event.sum()))
        rows.append({"rule": name, "hits": hit, "misses": int(event.sum()) - hit, "false alarms": false,
                     "hit rate": hit / event.sum() if event.any() else float("nan"), "95 % low": low, "95 % high": high,
                     "MAE": (d[col] - d["observed"]).abs().mean()})
    return pd.DataFrame(rows), len(d)


def main() -> None:
    table, days = score(pd.read_csv(LOG))
    print(f"{STATION} {POLLUTANT}, 1 day ahead, {days} scored days")
    print(table.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
