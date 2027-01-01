# Live forecast

From late December 2026 the forecast is issued every day at 10 UTC (13:00 Istanbul time) with the frozen methods of docs/08-frozen-protocol.md. Each forecast is written to a public log before the day it is for, so anyone can check that it was issued on time and was not changed afterwards.

## What runs

`pipeline/live_forecast.py` runs once a day on the project computer (`scripts/run_live.cmd`, started by Windows Task Scheduler at 13:05 Istanbul time). It

1. downloads the 00 UTC CAMS European ensemble run of the day and any earlier runs that are missing,
2. downloads recent hourly data of the municipality (IBB) stations from the open data service and of the national network (SIM) stations from its public download form (`pipeline/live_sim.py`),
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

The national network stations were added in January 2027. The log shows from which issue date they have forecasts. Earlier days are not filled in.

| Station | Pollutants |
|---|---|
| IBB Sultangazi 1 | PM10 |
| IBB Sultangazi 2 | PM10 |
| IBB Ümraniye 1 | PM10, NO2, O3 |
| SIM Sultangazi | PM2.5, PM10, NO2, O3 |
| SIM Ümraniye | PM2.5, PM10, NO2 |

These are all 24 series of the frozen protocol (12 station and pollutant pairs, each at +1 d and +2 d). The final scoring still uses the exports downloaded after each period ends, as the protocol describes.

## When a national network forecast is withheld

The download form is public but is not a documented service, and its live values are not validated yet. Before each issue, the last 24 hours of every SIM series are checked. The check never changes a value. A series gets either the frozen forecast or no forecast that day, and the other stations are issued as usual.

| Reason to withhold | Rule |
|---|---|
| Missing hours | Fewer than 18 of 24 hours |
| Stuck sensor | The same value for 6 or more hours in a row |
| Implausible value | More than 1.5 times the highest hourly value since 2019 |
| Implausible peak | One hour above both neighbours by more than 1.5 times the largest such peak since 2019 |
| Network not available | The form cannot be read after two tries |

On the stored data of the test year, missing hours would have withheld NO2 in Sultangazi on 4 of 365 days, O3 there on 38, and the Ümraniye series on 10 to 43. The stuck sensor rule acted once, and the two implausible value rules never. A real event far beyond every earlier record would also be withheld, so the map then says that there is no usable forecast, not that the air is clean. The reasons are in `live.json` (`withheld`) and in `run.log`.

The new code was checked before its first issue. For two past issue days (4 March and 11 October 2026) it gives the same SIM forecasts as the stored test year run, within rounding. For 1 January 2027 the municipality forecasts are the same as those already in the public log. Withholding, a network failure and the log update were tested with made-up data.

## Scoring

The live forecasts are part of the prospective test of docs/08-frozen-protocol.md and are scored with the same methods (MAE, skill against persistence and the Kalman filter, paired block bootstrap). A week of live forecasts shows that the system runs on time. It is far too short for a skill estimate.

Alert levels are a draft, pending clinical review.
