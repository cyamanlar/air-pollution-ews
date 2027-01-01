# Second alert rule, scored beside the frozen one

Written on 1 January 2027, before any live NO2 forecast for SIM Sultangazi was issued. It does not change the frozen protocol (docs/08-frozen-protocol.md), which allows new methods that are scored beside the frozen ones and do not replace them.

## Why

In the test year, the frozen model had the lowest average error for NO2 in Sultangazi but caught 3 of 13 days above 60 µg/m³. CAMS with a 30 day running bias correction caught 8 of 13, and both gave 3 false alarms (docs/13-live-no2-source.md). The test year has been used many times and 13 events are few, so only new days can show whether the difference is real.

## The two rules

| | Frozen rule | Second rule |
|---|---|---|
| Forecast | Method in `models/frozen/selection.csv` (gradient boosting model) | CAMS, 30 day running bias correction, as in `pipeline/reference_forecasts.py` |
| Station, pollutant, lead | SIM Sultangazi, NO2, one day ahead | Same |
| Warning | Daily mean forecast above 60 µg/m³ | Same |
| Event | Measured daily mean above 60 µg/m³, at least 18 hours | Same |
| Shown to people | Yes, as a draft level | No. Only in the public log |

## Scoring plan

| Item | Plan |
|---|---|
| Days | Every target day from the first live SIM forecast, if the forecast was issued before the target day began in Istanbul |
| Primary score | Hits and false alarms of both rules on the same days |
| Also reported | Misses, hit rate with a 95 % Wilson interval, and mean absolute error |
| First conclusion | After 30 November 2027, and only if there were at least 10 event days. Earlier numbers are progress reports |
| What counts as better | More hits with no more than twice the false alarms of the frozen rule. This is a technical criterion. Whether the trade is acceptable for patients is a clinical decision |
| Missing days | Days without a forecast are counted and reported, not filled in |

Both forecasts are in `dashboard/data/live_log.csv` (columns `forecast` and `CAMS bias corrected`) from the day they are issued, so the comparison cannot be changed afterwards. `python pipeline/score_second_rule.py` prints the scores.
