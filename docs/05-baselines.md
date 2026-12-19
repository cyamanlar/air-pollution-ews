# Step 5. Baseline scores

Last updated 15 December 2026. Script: `pipeline/baselines.py`. Full results: `data/processed/baselines/scores.csv`.

## 1. Why baselines

A forecast model is only useful if it beats simple reference forecasts. Two are used here, as set in the project plan.

- **Baseline 1, persistence ("tomorrow looks like today").** The forecast for tomorrow and for the day after is the mean of the last 24 observed hours before the forecast is issued. For ozone it is the highest 8 hour mean of yesterday.
- **Baseline 2, raw CAMS.** The CAMS European ensemble forecast from the 00 UTC run of the issue day, taken at the 10 km grid cell nearest the station, with no correction.

The model in step 6 is kept only if it beats both on the same days.

## 2. Set up

- Issue time: 08 UTC (11:00 Istanbul time), when CAMS publishes the first two forecast days.
- Targets: Istanbul calendar days. Lead +1 d is tomorrow (CAMS lead hours 21 to 44). Lead +2 d is the day after tomorrow (lead hours 45 to 68).
- Daily values: mean for PM2.5, PM10 and NO2, highest 8 hour mean for O3 (the metric used in health guidelines). A day counts only with at least 18 hourly values.
- Stations: the two pilot districts. SIM Sultangazi and SIM Ümraniye (national network), plus İBB Ümraniye 1, İBB Sultangazi 1 and İBB Sultangazi 2 (municipality network). İBB Sultangazi 3 is left out (stuck sensor, see the data audit).
- Cleaning: negative values removed. No other cleaning yet.
- Days scored: only days where the observation and both forecasts exist, so both baselines are compared on identical days.
- Periods: the full CAMS period (January 2024 to November 2026) and the last 12 months (December 2025 to November 2026). The last 12 months are the planned test year for step 6.
- Scores: mean absolute error (MAE, µg/m³, lower is better), bias (forecast minus observed), Pearson correlation (r).
- Assumption to confirm: SIM exports have no coordinates, so the CAMS cell for SIM Sultangazi and SIM Ümraniye is taken at the municipality stations with the same district name. With a 10 km grid this is unlikely to change the cell, but it must be checked.

## 3. Results, test year (December 2025 to November 2026)

MAE in µg/m³. The better baseline in each pair has the lower number.

| Station | Pollutant | Days | Observed mean | Persistence +1 d | Raw CAMS +1 d | Persistence +2 d | Raw CAMS +2 d | Raw CAMS bias | Correlation, persistence / raw CAMS (+1 d) |
|---|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 354 | 19.5 | 4.9 | 8.1 | 6.1 | 8.2 | -4.6 | 0.39 / 0.76 |
| SIM Sultangazi | PM10 | 349 | 48.4 | 14.1 | 29.2 | 16.7 | 29.7 | -28.6 | 0.38 / 0.51 |
| SIM Sultangazi | NO2 | 356 | 30.9 | 9.8 | 19.4 | 12.0 | 19.6 | -18.1 | 0.53 / 0.54 |
| SIM Sultangazi | O3 (8 h max) | 318 | 59.3 | 13.9 | 22.4 | 14.0 | 22.1 | +22.0 | 0.67 / 0.75 |
| İBB Sultangazi 1 | PM10 | 343 | 32.1 | 7.9 | 24.0 | 9.5 | 24.2 | -12.9 | 0.81 / -0.05 |
| İBB Sultangazi 2 | PM10 | 351 | 46.7 | 5.3 | 29.4 | 6.0 | 29.8 | -27.1 | 0.72 / -0.04 |
| SIM Ümraniye | PM2.5 | 347 | 12.6 | 3.7 | 4.9 | 4.4 | 4.8 | +2.5 | 0.56 / 0.82 |
| SIM Ümraniye | PM10 | 296 | 30.6 | 10.0 | 12.9 | 11.2 | 13.1 | -10.5 | 0.45 / 0.56 |
| SIM Ümraniye | NO2 | 344 | 41.9 | 9.5 | 29.9 | 11.2 | 30.2 | -29.7 | 0.71 / 0.30 |
| İBB Ümraniye 1 | PM10 | 361 | 22.6 | 8.1 | 7.8 | 9.6 | 7.8 | -2.6 | 0.43 / 0.65 |
| İBB Ümraniye 1 | NO2 | 356 | 31.5 | 11.2 | 18.6 | 13.8 | 18.9 | -18.6 | 0.51 / 0.81 |
| İBB Ümraniye 1 | O3 (8 h max) | 365 | 26.1 | 7.5 | 51.5 | 7.8 | 51.5 | +51.5 | 0.36 / 0.17 |

## 4. Results, full period (January 2024 to November 2026)

| Station | Pollutant | Days | Observed mean | Persistence +1 d | Raw CAMS +1 d | Persistence +2 d | Raw CAMS +2 d | Raw CAMS bias | Correlation, persistence / raw CAMS (+1 d) |
|---|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 992 | 20.3 | 5.7 | 8.2 | 7.0 | 8.4 | -4.9 | 0.37 / 0.79 |
| SIM Sultangazi | PM10 | 979 | 53.0 | 15.7 | 32.8 | 18.7 | 32.9 | -32.2 | 0.43 / 0.45 |
| SIM Sultangazi | NO2 | 980 | 34.0 | 11.0 | 23.6 | 12.9 | 23.6 | -22.2 | 0.59 / 0.46 |
| SIM Sultangazi | O3 (8 h max) | 894 | 63.0 | 14.2 | 22.0 | 15.2 | 21.9 | +19.9 | 0.70 / 0.71 |
| İBB Sultangazi 1 | PM10 | 998 | 41.4 | 10.0 | 25.1 | 11.9 | 25.3 | -20.8 | 0.71 / 0.35 |
| İBB Sultangazi 2 | PM10 | 1031 | 42.8 | 6.0 | 24.9 | 6.8 | 25.1 | -22.4 | 0.56 / 0.31 |
| SIM Ümraniye | PM2.5 | 996 | 13.2 | 4.1 | 4.6 | 4.8 | 4.5 | +2.1 | 0.52 / 0.84 |
| SIM Ümraniye | PM10 | 939 | 31.3 | 10.3 | 13.2 | 11.9 | 13.6 | -11.0 | 0.43 / 0.55 |
| SIM Ümraniye | NO2 | 897 | 32.9 | 7.6 | 22.1 | 8.7 | 22.3 | -20.3 | 0.78 / 0.26 |
| İBB Ümraniye 1 | PM10 | 1011 | 28.0 | 10.1 | 9.9 | 12.1 | 10.0 | -7.2 | 0.49 / 0.73 |
| İBB Ümraniye 1 | NO2 | 917 | 31.3 | 11.3 | 18.5 | 13.4 | 18.6 | -18.4 | 0.54 / 0.75 |
| İBB Ümraniye 1 | O3 (8 h max) | 1003 | 38.7 | 10.1 | 41.3 | 10.6 | 41.3 | +41.2 | 0.64 / 0.41 |

## 5. Warning scores (provisional)

Event: a day at or above the WHO 2021 guideline level (PM2.5 15, PM10 45, NO2 25 µg/m³ as daily means, O3 100 µg/m³ as highest 8 hour mean). These thresholds are placeholders until the alert levels are set with a clinician in step 7. Test year, lead +1 d. POD is the share of event days that were forecast, FAR the share of forecast events that did not happen, CSI combines both (1 is perfect).

| Station | Pollutant | Threshold | Event days | POD, persistence / raw CAMS | FAR, persistence / raw CAMS | CSI, persistence / raw CAMS |
|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 15 | 281 of 354 | 0.81 / 0.40 | 0.18 / 0.03 | 0.69 / 0.39 |
| SIM Sultangazi | PM10 | 45 | 196 of 349 | 0.70 / 0.12 | 0.32 / 0.08 | 0.53 / 0.12 |
| SIM Sultangazi | NO2 | 25 | 221 of 356 | 0.79 / 0.22 | 0.19 / 0.18 | 0.66 / 0.21 |
| SIM Sultangazi | O3 (8 h max) | 100 | 9 of 318 | 0.00 / 0.56 | 1.00 / 0.84 | 0.00 / 0.14 |
| İBB Sultangazi 1 | PM10 | 45 | 92 of 343 | 0.65 / 0.03 | 0.33 / 0.85 | 0.49 / 0.03 |
| İBB Sultangazi 2 | PM10 | 45 | 210 of 351 | 0.91 / 0.04 | 0.11 / 0.67 | 0.82 / 0.04 |
| SIM Ümraniye | PM2.5 | 15 | 78 of 347 | 0.51 / 0.91 | 0.51 / 0.43 | 0.33 / 0.54 |
| SIM Ümraniye | PM10 | 45 | 38 of 296 | 0.47 / 0.21 | 0.54 / 0.47 | 0.30 / 0.18 |
| SIM Ümraniye | NO2 | 25 | 296 of 344 | 0.94 / 0.14 | 0.08 / 0.00 | 0.87 / 0.14 |
| İBB Ümraniye 1 | PM10 | 45 | 17 of 361 | 0.00 / 0.47 | 1.00 / 0.53 | 0.00 / 0.31 |
| İBB Ümraniye 1 | NO2 | 25 | 189 of 356 | 0.73 / 0.27 | 0.25 / 0.00 | 0.59 / 0.27 |
| İBB Ümraniye 1 | O3 (8 h max) | 100 | 0 of 365 | n/a / n/a | n/a / 1.00 | n/a / 0.00 |

At these low guideline levels NO2 and PM2.5 events occur on most days in Sultangazi, so CSI is high for any forecast that stays high. The warning scores become informative only once the real alert levels are set.

## 6. What the numbers say

1. **Persistence has the lower error at almost every station.** Daily pollution in Istanbul changes slowly (day to day correlation of NO2 at SIM Ümraniye is 0.83), and persistence has no systematic bias. Raw CAMS has the lower MAE only for PM10 at İBB Ümraniye 1, and for PM2.5 at SIM Ümraniye at lead +2 d over the full period.
2. **Raw CAMS is wrong in level but often right in timing.** For PM2.5 the correlation is 0.76 to 0.84 for CAMS against 0.37 to 0.56 for persistence. For NO2 at İBB Ümraniye 1 it is 0.81 against 0.51. CAMS sees changes in weather and transport that persistence cannot. Its large errors come from bias: NO2 and PM10 mostly too low, by up to 30 µg/m³, ozone too high by 20 to 50 µg/m³, as found in the data audit.
3. **This is the opening for the model.** A correction that removes the CAMS bias and adds recent observations should beat both baselines. The model in step 6 has to show this on the test year, station by station.
4. **Lead +2 d is only a little worse than lead +1 d** for both baselines, so a two day warning is realistic.
5. **Sensor issues remain.** İBB Ümraniye 1 ozone is much lower in 2026 (mean 19 µg/m³ against 30 to 36 in earlier years), and İBB Sultangazi 1 PM10 averages only 9 µg/m³ in January to March 2026. Both look like instrument problems and explain the poor CAMS correlation at these stations in the test year. They are flagged for cleaning before training.

## 7. Bar for step 6

For each pilot station and pollutant, the model must have a lower MAE than the better of the two baselines in the test year table above, at both leads. For PM2.5 at SIM Sultangazi, for example, the bar is 4.9 µg/m³ at +1 d and 6.1 µg/m³ at +2 d.
