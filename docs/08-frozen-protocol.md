# Frozen forecast protocol and prospective test

Frozen on 20 December 2026. Nothing below may change before the prospective test is scored. Any later change starts a new protocol with a new date.

## Why this file exists

The test year (December 2025 to November 2026) was looked at several times while the method was revised: first the step 5 baselines, then the stronger reference forecasts, then the rule that chooses a method per series. Each step was reasonable, but repeated looks at the same year make its scores optimistic for the final design. The only clean test now is data that did not exist when the design was fixed. This file fixes the design before that data is seen.

## The frozen forecast

| Item | Frozen choice |
|---|---|
| Issue time | 10 UTC (13:00 Istanbul) each day. CAMS guarantees forecast hours 0 to 48 at 08 UTC and 49 to 72 at 10 UTC, so 10 UTC is the first time both target days are guaranteed |
| CAMS input | CAMS European ensemble median, 00 UTC run of the issue day, nearest 0.1° cell |
| Targets | Istanbul calendar days +1 (CAMS hours 21 to 44) and +2 (hours 45 to 68) |
| Daily values | Mean for PM2.5, PM10 and NO2, highest 8 hour running mean for O3, at least 18 hours |
| Pilot series | 24: SIM Sultangazi (PM2.5, PM10, NO2, O3), İBB Sultangazi 1 and 2 (PM10), SIM Ümraniye (PM2.5, PM10, NO2), İBB Ümraniye 1 (PM10, NO2, O3), each at +1 d and +2 d |
| Methods | Persistence, raw CAMS, 30 day running bias correction, Kalman filter bias correction (ratio 0.06), linear MOS, gradient boosting model, exactly as in `pipeline/reference_forecasts.py` and `pipeline/train_model.py` on this date |
| Fitted models | Gradient boosting and linear MOS fitted on 1 January 2024 to 30 September 2025, intervals calibrated on October and November 2025. Not refitted during the test |
| Method per series | The choice in `data/processed/model/selection.csv` (chosen on January to November 2025) |
| Alert rule | Draft levels in `docs/07-alert-rules.md`, push at level 2 or higher on the median forecast. Still pending clinical review |

## The prospective test

| Item | Plan |
|---|---|
| Period | Target days from 1 December 2026. First scoring after 28 February 2027 (one winter), final scoring after 30 November 2027 |
| Data | SIM exports and İBB data for the pilot stations, downloaded once after each period ends |
| Primary score | Mean MAE skill score against persistence over the 24 series, for the selected method, the Kalman filter and the model, with a paired 7 day block bootstrap (`pipeline/verification.py`) |
| High values | Threshold weighted absolute error and POD, FAR, CSI and SEDI above the training period 90th percentile |
| Alerts | Hits, misses and false alarms of the level 2 push per district, with Wilson intervals |
| Reporting | All scores are reported, whether they favour the model or not |

## What may change without breaking the protocol

Bug fixes that change no forecast value, documentation, and new methods that are scored beside the frozen ones but are not used to choose or replace them.
