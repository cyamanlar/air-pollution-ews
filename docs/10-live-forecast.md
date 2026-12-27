# Live forecast

From late December 2026 the forecast is issued every day at 10 UTC (13:00 Istanbul time) with the frozen methods of docs/08-frozen-protocol.md. Each forecast is written to a public log before the day it is for, so anyone can check that it was issued on time and was not changed afterwards.

## What runs

`pipeline/live_forecast.py` runs once a day on the project computer (`scripts/run_live.cmd`, started by Windows Task Scheduler at 13:05 Istanbul time). It

1. downloads the 00 UTC CAMS European ensemble run of the day and any earlier runs that are missing,
2. downloads recent hourly data of the municipality (IBB) stations from the open data service,
3. computes the forecast for tomorrow (+1 d) and the day after (+2 d) with every frozen method and picks the method chosen for each series in `models/frozen/selection.csv`,
4. appends the forecasts with their issue time to `dashboard/data/live_log.csv` and fills in the measured value of earlier target days,
5. writes `dashboard/data/live.json` for the map page,
6. commits these two files, runs the publication check and pushes them to the public repository only if the check passes (`pipeline/publish.py`).

The publication check is a private script outside the repository. It searches the files and the git history for secrets and personal data. If it finds something, or if other commits are still waiting for a manual check, the forecast is committed on the project computer but not pushed. It then goes out later, and its issue time in the log stays the time it was made. The reason is written to `data/live/run.log`.

The git history of `dashboard/data/live_log.csv` is the timestamp of each forecast. A run that starts late (computer off at 13:05) records its real issue time, and such forecasts are reported separately.

Gap: no forecast was issued from 21 December 2026 until the next issue date in the log. The computer blocked the library that reads the CAMS files. A small reader (`pipeline/netcdf3.py`) now replaces it and gives the same values. The missing days are not filled in afterwards.

## Frozen files

`models/frozen/` holds the fitted models of the frozen protocol, so the forecast needs no refit and no scikit-learn.

| File | Content |
|---|---|
| `{pollutant}_day{lead}_{median,lower,upper}.npz` | the gradient boosting trees (median and 10 % and 90 % quantiles) as plain arrays, read by `pipeline/tree_export.py` |
| `conformal.json` | the conformal widening of the 80 % interval per pollutant and lead |
| `linear_mos.json` | linear MOS coefficients (intercept, persistence, raw CAMS) per series |
| `features.json` | feature order of the trees |
| `selection.csv` | the method chosen for each series on 2025 data |

`pipeline/export_frozen.py` writes these files and checks that they give the same forecasts as the test year run (largest difference 0.0005 µg/m³, from rounding in the stored forecasts).

## Coverage

Only stations whose data arrive automatically can be forecast live:

| Station | Pollutants |
|---|---|
| IBB Sultangazi 1 | PM10 |
| IBB Sultangazi 2 | PM10 |
| IBB Ümraniye 1 | PM10, NO2, O3 |

The national network (SIM) stations, which include all PM2.5 series, have no automatic data feed. They are scored from monthly exports as the frozen protocol describes.

## Scoring

The live forecasts are part of the prospective test of docs/08-frozen-protocol.md and are scored with the same methods (MAE, skill against persistence and the Kalman filter, paired block bootstrap). A week of live forecasts shows that the system runs on time. It is far too short for a skill estimate.

Alert levels are a draft, pending clinical review.
