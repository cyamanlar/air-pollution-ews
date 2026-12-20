# Step 5. Baseline scores

Last updated 20 December 2026 (issue time moved to 10 UTC, all scores re-run). Script: `pipeline/baselines.py` (corrections in `pipeline/reference_forecasts.py`). Full results: `data/processed/baselines/scores.csv`.

## 1. Why baselines

A forecast model is only useful if it beats simple reference forecasts. Five are used here.

- **Persistence ("tomorrow looks like today").** The forecast for tomorrow and for the day after is the mean of the last 24 observed hours before the forecast is issued. For ozone it is the highest 8 hour mean of yesterday.
- **Raw CAMS.** The CAMS European ensemble forecast from the 00 UTC run of the issue day, taken at the 10 km grid cell nearest the station, with no correction.
- **CAMS bias corrected.** Raw CAMS minus its mean error over the last 30 target days already observed at issue time (at least 10 days).
- **CAMS Kalman filter.** Raw CAMS minus a bias estimate from a scalar Kalman filter that is updated with each observed day. The ratio of the bias drift variance to the error variance is fixed at 0.06 and was not tuned.
- **Linear MOS.** A linear regression of the observed value on persistence and raw CAMS, fitted per station, pollutant and lead day on January 2024 to September 2025 (the model's training period). It is scored only in the test year.

The first two were set in the project plan. The last three were added on 19 December 2026 after an independent review: they are the standard corrections that air quality forecasting already uses, and a machine learning model must beat them before it is said to add value. All five use only data known at issue time.

## 2. Set up

- Issue time: 10 UTC (13:00 Istanbul time), when CAMS guarantees forecast hours 0 to 72 of the 00 UTC run. Until December 2026 it was 08 UTC, when hours 49 to 72 (part of lead +2 d) are not yet guaranteed. Persistence uses the 24 hours up to 10 UTC.
- Targets: Istanbul calendar days. Lead +1 d is tomorrow (CAMS lead hours 21 to 44). Lead +2 d is the day after tomorrow (lead hours 45 to 68).
- Daily values: mean for PM2.5, PM10 and NO2, highest 8 hour mean for O3 (the metric used in health guidelines). A day counts only with at least 18 hourly values.
- Stations: the two pilot districts. SIM Sultangazi and SIM Ümraniye (national network), plus İBB Ümraniye 1, İBB Sultangazi 1 and İBB Sultangazi 2 (municipality network). İBB Sultangazi 3 is left out (stuck sensor, see the data audit).
- Cleaning: negative values removed. No other cleaning yet.
- Days scored: only days where the observation and all five forecasts exist, so all methods are compared on identical days.
- Periods: the full CAMS period (January 2024 to November 2026) and the last 12 months (December 2025 to November 2026). The last 12 months are the test year for step 6.
- Scores: mean absolute error (MAE, µg/m³, lower is better), bias (forecast minus observed), Pearson correlation (r).
- Assumption to confirm: SIM exports have no coordinates, so the CAMS cell for SIM Sultangazi and SIM Ümraniye is taken at the municipality stations with the same district name.

## 3. Results, test year (December 2025 to November 2026)

MAE in µg/m³, lead +1 d. Generated in `docs/tables.md` (Table 1).

| Station | Pollutant | Days | Observed mean | Persistence | Raw CAMS | Bias corrected | Kalman filter | Linear MOS | Best |
|---|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 354 | 19.5 | 4.79 | 8.07 | 5.16 | 5.24 | 3.11 | linear MOS |
| SIM Sultangazi | PM10 | 350 | 48.4 | 13.64 | 29.2 | 10.0 | 9.75 | 10.8 | Kalman filter |
| SIM Sultangazi | NO2 | 356 | 30.9 | 9.61 | 19.39 | 7.99 | 6.98 | 9.14 | Kalman filter |
| SIM Sultangazi | O3 | 310 | 59.8 | 14.04 | 22.39 | 10.9 | 9.28 | 10.78 | Kalman filter |
| İBB Sultangazi 1 | PM10 | 343 | 32.1 | 7.81 | 24.01 | 13.03 | 9.77 | 12.73 | persistence |
| İBB Sultangazi 2 | PM10 | 352 | 46.7 | 5.24 | 29.44 | 10.25 | 9.7 | 8.06 | persistence |
| SIM Ümraniye | PM2.5 | 348 | 12.6 | 3.67 | 4.96 | 4.66 | 4.79 | 2.27 | linear MOS |
| SIM Ümraniye | PM10 | 296 | 30.6 | 9.78 | 12.94 | 7.8 | 7.74 | 7.11 | linear MOS |
| SIM Ümraniye | NO2 | 333 | 42.0 | 9.4 | 30.25 | 10.56 | 8.67 | 9.1 | Kalman filter |
| İBB Ümraniye 1 | PM10 | 361 | 22.6 | 7.98 | 7.76 | 6.92 | 6.33 | 8.02 | Kalman filter |
| İBB Ümraniye 1 | NO2 | 355 | 31.4 | 11.02 | 18.58 | 7.16 | 7.18 | 6.63 | linear MOS |
| İBB Ümraniye 1 | O3 | 365 | 26.1 | 7.46 | 51.5 | 8.3 | 7.41 | 13.99 | Kalman filter |

Lead +2 d.

| Station | Pollutant | Days | Observed mean | Persistence | Raw CAMS | Bias corrected | Kalman filter | Linear MOS | Best |
|---|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 354 | 19.5 | 6.08 | 8.22 | 5.08 | 5.19 | 3.33 | linear MOS |
| SIM Sultangazi | PM10 | 349 | 48.4 | 16.43 | 29.73 | 10.62 | 10.63 | 12.1 | bias corrected |
| SIM Sultangazi | NO2 | 356 | 30.8 | 11.92 | 19.59 | 8.37 | 7.7 | 10.19 | Kalman filter |
| SIM Sultangazi | O3 | 309 | 60.1 | 14.13 | 22.08 | 11.13 | 9.52 | 10.62 | Kalman filter |
| İBB Sultangazi 1 | PM10 | 339 | 32.0 | 9.5 | 24.18 | 13.67 | 10.46 | 14.77 | persistence |
| İBB Sultangazi 2 | PM10 | 350 | 46.7 | 6.03 | 29.82 | 10.19 | 9.93 | 9.12 | persistence |
| SIM Ümraniye | PM2.5 | 346 | 12.6 | 4.34 | 4.78 | 4.37 | 4.44 | 2.41 | linear MOS |
| SIM Ümraniye | PM10 | 299 | 30.6 | 11.14 | 13.08 | 7.81 | 7.9 | 7.54 | linear MOS |
| SIM Ümraniye | NO2 | 331 | 42.2 | 11.18 | 30.47 | 11.02 | 9.26 | 10.55 | Kalman filter |
| İBB Ümraniye 1 | PM10 | 361 | 22.6 | 9.51 | 7.82 | 7.04 | 6.46 | 8.89 | Kalman filter |
| İBB Ümraniye 1 | NO2 | 355 | 31.4 | 13.68 | 18.86 | 7.7 | 7.9 | 7.46 | linear MOS |
| İBB Ümraniye 1 | O3 | 365 | 26.1 | 7.76 | 51.46 | 8.05 | 7.23 | 15.6 | Kalman filter |

Raw CAMS bias (forecast minus observed, +1 d) ranges from −30.0 µg/m³ (NO2, SIM Ümraniye) to +51.5 µg/m³ (O3, İBB Ümraniye 1). The running and Kalman filter corrections bring the mean bias to within ±1.0 µg/m³, and the linear MOS to within ±13 µg/m³.

## 4. Results, full period (January 2024 to November 2026)

MAE in µg/m³. The linear MOS is left out because this period includes its fitting period. Lead +1 d.

| Station | Pollutant | Days | Observed mean | Persistence | Raw CAMS | Bias corrected | Kalman filter | Best |
|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 994 | 20.3 | 5.6 | 8.2 | 5.1 | 5.1 | Kalman filter |
| SIM Sultangazi | PM10 | 982 | 52.9 | 15.4 | 32.8 | 12.1 | 11.7 | Kalman filter |
| SIM Sultangazi | NO2 | 980 | 34.0 | 10.8 | 23.6 | 8.5 | 7.9 | Kalman filter |
| SIM Sultangazi | O3 (8 h max) | 884 | 63.1 | 14.3 | 22.0 | 10.5 | 9.8 | Kalman filter |
| İBB Sultangazi 1 | PM10 | 998 | 41.4 | 9.8 | 25.1 | 11.9 | 10.1 | persistence |
| İBB Sultangazi 2 | PM10 | 1031 | 42.8 | 5.9 | 24.9 | 10.1 | 9.8 | persistence |
| SIM Ümraniye | PM2.5 | 996 | 13.2 | 4.0 | 4.6 | 4.4 | 4.4 | persistence |
| SIM Ümraniye | PM10 | 939 | 31.3 | 10.1 | 13.2 | 8.0 | 7.9 | Kalman filter |
| SIM Ümraniye | NO2 | 886 | 32.8 | 7.5 | 22.1 | 9.4 | 8.4 | persistence |
| İBB Ümraniye 1 | PM10 | 1011 | 28.0 | 9.9 | 9.9 | 7.0 | 6.6 | Kalman filter |
| İBB Ümraniye 1 | NO2 | 905 | 31.2 | 11.2 | 18.5 | 7.6 | 7.6 | bias corrected |
| İBB Ümraniye 1 | O3 (8 h max) | 994 | 38.5 | 10.0 | 41.3 | 8.9 | 8.1 | Kalman filter |

Lead +2 d.

| Station | Pollutant | Days | Persistence | Raw CAMS | Bias corrected | Kalman filter | Best |
|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 990 | 7.0 | 8.4 | 5.4 | 5.4 | bias corrected |
| SIM Sultangazi | PM10 | 977 | 18.5 | 33.0 | 12.5 | 12.5 | Kalman filter |
| SIM Sultangazi | NO2 | 976 | 12.8 | 23.6 | 8.8 | 8.5 | Kalman filter |
| SIM Sultangazi | O3 (8 h max) | 883 | 15.2 | 21.9 | 11.0 | 10.3 | Kalman filter |
| İBB Sultangazi 1 | PM10 | 989 | 11.8 | 25.3 | 12.3 | 10.9 | Kalman filter |
| İBB Sultangazi 2 | PM10 | 1028 | 6.7 | 25.2 | 10.4 | 10.3 | persistence |
| SIM Ümraniye | PM2.5 | 988 | 4.8 | 4.5 | 4.4 | 4.4 | Kalman filter |
| SIM Ümraniye | PM10 | 936 | 11.8 | 13.5 | 8.3 | 8.4 | bias corrected |
| SIM Ümraniye | NO2 | 881 | 8.7 | 22.3 | 9.7 | 8.9 | persistence |
| İBB Ümraniye 1 | PM10 | 1010 | 12.0 | 10.0 | 7.3 | 7.0 | Kalman filter |
| İBB Ümraniye 1 | NO2 | 901 | 13.4 | 18.7 | 7.9 | 8.1 | bias corrected |
| İBB Ümraniye 1 | O3 (8 h max) | 990 | 10.5 | 41.3 | 8.9 | 8.3 | Kalman filter |

## 5. Warning scores (provisional)

Event: a day at or above the WHO 2021 guideline level (PM2.5 15, PM10 45, NO2 25 µg/m³ as daily means, O3 100 µg/m³ as highest 8 hour mean). These are not the alert levels of step 7. Test year, lead +1 d. POD is the share of event days that were forecast, FAR the share of forecast events that did not happen, CSI combines both (1 is perfect). Scores for the other methods are in `scores.csv`.

| Station | Pollutant | Threshold | Event days | POD, persistence / raw CAMS / Kalman filter | FAR, persistence / raw CAMS / Kalman filter | CSI, persistence / raw CAMS / Kalman filter |
|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 15 | 281 of 354 | 0.81 / 0.40 / 0.75 | 0.16 / 0.03 / 0.07 | 0.70 / 0.39 / 0.71 |
| SIM Sultangazi | PM10 | 45 | 196 of 350 | 0.71 / 0.12 / 0.81 | 0.31 / 0.08 / 0.22 | 0.54 / 0.12 / 0.66 |
| SIM Sultangazi | NO2 | 25 | 221 of 356 | 0.77 / 0.22 / 0.87 | 0.20 / 0.18 / 0.22 | 0.64 / 0.21 / 0.70 |
| SIM Sultangazi | O3 (8 h max) | 100 | 9 of 310 | 0.00 / 0.56 / 0.22 | 1.00 / 0.84 / 0.60 | 0.00 / 0.14 / 0.17 |
| İBB Sultangazi 1 | PM10 | 45 | 92 of 343 | 0.62 / 0.03 / 0.72 | 0.34 / 0.85 / 0.41 | 0.47 / 0.03 / 0.48 |
| İBB Sultangazi 2 | PM10 | 45 | 211 of 352 | 0.88 / 0.04 / 0.82 | 0.12 / 0.67 / 0.19 | 0.79 / 0.04 / 0.69 |
| SIM Ümraniye | PM2.5 | 15 | 78 of 348 | 0.51 / 0.91 / 0.80 | 0.50 / 0.44 / 0.36 | 0.34 / 0.53 / 0.55 |
| SIM Ümraniye | PM10 | 45 | 38 of 296 | 0.45 / 0.21 / 0.55 | 0.54 / 0.47 / 0.53 | 0.29 / 0.18 / 0.34 |
| SIM Ümraniye | NO2 | 25 | 287 of 333 | 0.94 / 0.14 / 0.95 | 0.08 / 0.00 / 0.08 | 0.87 / 0.14 / 0.88 |
| İBB Ümraniye 1 | PM10 | 45 | 17 of 361 | 0.06 / 0.47 / 0.41 | 0.91 / 0.53 / 0.65 | 0.04 / 0.31 / 0.23 |
| İBB Ümraniye 1 | NO2 | 25 | 188 of 355 | 0.75 / 0.26 / 0.87 | 0.24 / 0.00 / 0.23 | 0.60 / 0.26 / 0.69 |
| İBB Ümraniye 1 | O3 (8 h max) | 100 | 0 of 365 | n/a / n/a / n/a | n/a / 1.00 / n/a | n/a / 0.00 / n/a |

At these low guideline levels NO2 and PM2.5 events occur on most days in Sultangazi, so CSI is high for any forecast that stays high. The alert levels of step 7 are scored in `docs/07-alert-rules.md`.

## 6. What the numbers say

1. **Persistence beats raw CAMS almost everywhere.** Daily pollution in Istanbul changes slowly (day to day correlation of NO2 at SIM Ümraniye is 0.83), and persistence has no systematic bias. Raw CAMS has the lower MAE only for PM10 at İBB Ümraniye 1.
2. **Raw CAMS is wrong in level but often right in timing.** For PM2.5 its correlation with observations is 0.72 to 0.82, against 0.14 to 0.57 for persistence. Its large errors come from bias: NO2 and PM10 mostly too low, by up to 30 µg/m³, ozone too high by 20 to 50 µg/m³.
3. **Removing the bias is most of the gain.** A Kalman filter or running bias correction, which needs no training, beats persistence in 8 of the 12 test year series at +1 d. The Kalman filter is the best reference in 6 of 12, linear MOS in 4 of 12. Persistence stays best only for PM10 at İBB Sultangazi 1 and 2, the series with doubtful data.
4. **Lead +2 d is only a little worse than lead +1 d** for the corrected forecasts, so a two day warning is realistic. Persistence loses more skill at +2 d.
5. **Sensor issues remain.** İBB Ümraniye 1 ozone is much lower in 2026 (mean 19 µg/m³ against 30 to 36 in earlier years), and İBB Sultangazi 1 PM10 averages only 9 µg/m³ in January to March 2026. Both look like instrument problems and explain the poor CAMS correlation at these stations in the test year.

## 7. Bar for step 6

For each pilot station, pollutant and lead day, the model must have a lower MAE than the best of the five reference forecasts in the test year, with a 7 day block bootstrap interval of the difference below zero to count as clearly better. For PM2.5 at SIM Sultangazi, for example, the bar is 3.11 µg/m³ at +1 d (linear MOS), not 4.79 µg/m³ (persistence). Results against this bar are in `docs/06-model-card.md`.
