# Step 6. Forecast model and model card

Status: first version trained on 18 December 2026, re-scored on 19 December 2026 against stronger reference forecasts, and re-run on 20 December 2026 with the issue time moved to 10 UTC and new verification (Package D). The protocol is frozen as of 20 December 2026 (`docs/08-frozen-protocol.md`). Script: `pipeline/train_model.py`. All numbers below come from `data/processed/model/` after running that script.

## 1. In one paragraph

The model takes the CAMS forecast and corrects it with the last few days of station measurements. It forecasts the daily value of PM2.5, PM10, NO2 and ozone for tomorrow (+1 d) and the day after (+2 d) at a station. In the test year (December 2025 to November 2026), which the model never saw during fitting, it beats persistence and raw CAMS in 18 of the 24 pilot station, pollutant and lead combinations, clearly in 15. Against the best of five reference forecasts (persistence, raw CAMS, a 30 day running bias correction, a Kalman filter bias correction and a linear MOS) it has the lowest error in 6 of 24 series, is clearly better in 1 and clearly worse in 9. No single method wins everywhere, so the forecast service uses, per series, the method that had the lowest error in 2025, chosen without the test year. This choice has a mean skill of 20.9 % against persistence and 9.6 % against the Kalman filter. The gain over the Kalman filter is clear over all series, but it comes only from PM2.5 and PM10. For PM2.5 the gain comes from the linear MOS, which the model does not improve on. The model itself adds value over the Kalman filter only for PM10. For NO2 and ozone there is no gain, and for ozone the model alone is clearly worse than the Kalman filter.

## 2. What it forecasts

| Item | Value |
|---|---|
| Pollutants | PM2.5, PM10, NO2 (daily mean), O3 (highest 8 hour mean of the day) |
| Leads | +1 d and +2 d, Istanbul calendar days |
| Issue time | 10 UTC (13:00 Istanbul), when CAMS guarantees forecast hours 0 to 72 of the 00 UTC run. Until December 2026 it was 08 UTC, when hours 49 to 72 (part of +2 d) are not yet guaranteed |
| Output | Median forecast and an 80 % prediction interval, in µg/m³ |
| Where | Station locations. Pilot stations in Sultangazi and Ümraniye |

## 3. How it works

One gradient boosting model (scikit-learn `HistGradientBoostingRegressor`) per pollutant and lead, so eight models. Each model is shared by all training stations and does not know which station it is looking at. This lets it run at a station it has never seen.

The model predicts the change from persistence (the last 24 hours). It is fitted with the absolute error loss, so it predicts the median, which is what the MAE score rewards.

Inputs, all known at issue time:

| Input | Meaning |
|---|---|
| persistence | Mean of the last 24 measured hours before issue (O3: yesterday's highest 8 hour mean) |
| obs_lag1 to obs_lag3 | Measured daily value 1, 2 and 3 days before the issue day |
| cams_own | CAMS daily value of the same pollutant for the target day |
| cams_today_own, cams_change | CAMS value for the issue day, and the change CAMS expects |
| cams_pm25, cams_pm10, cams_no2, cams_o3 | CAMS daily values of all four pollutants for the target day |
| dow, season_sin, season_cos | Weekday and season of the target day |

CAMS comes from the grid cell nearest the station (0.1°, about 10 km). No ERA5 input is used yet: ERA5 arrives about five days late, so it cannot describe tomorrow's weather. Weather forecasts are a planned addition (section 9).

Settings: learning rate 0.05, 300 trees, 15 leaves, at least 40 days per leaf, L2 regularisation 1.0, fixed random seed. They were chosen once before testing and were not tuned on the test year.

## 4. Data and periods

| Period | Dates (target day) | Use |
|---|---|---|
| Training | 1 Jan 2024 to 30 Sep 2025 | Fit the models |
| Calibration | 1 Oct to 30 Nov 2025 | Set the width of the prediction intervals |
| Test year | 1 Dec 2025 to 30 Nov 2026 | Scores below. Never used for fitting |

Training stations (12): the five pilot stations (SIM Sultangazi, SIM Ümraniye, İBB Sultangazi 1, İBB Sultangazi 2, İBB Ümraniye 1) and seven other national network stations (Arnavutköy, Kağıthane, Kandilli, Üsküdar, Şirinevler, Fikirtepe, Sultanbeyli). Number of training stations per pollutant: PM2.5 4, PM10 10, NO2 12, O3 7.

National network exports carry no coordinates, so their CAMS cell comes from the nearest municipality station in the same or the next district (for example Şirinevler uses the Yenibosna cell). This is a known approximation (section 8).

Daily values, the 18 hour rule and the removal of negative values are the same as in step 5. The test days are the days on which the observation and all six methods exist, the same rule as in `docs/05-baselines.md`, so the numbers can be compared one to one.

## 5. Results on the test year

All per series tables (reference MAE per lead, model against persistence and raw CAMS, model against the best reference, pilots held out) are generated in `docs/tables.md` by `pipeline/make_tables.py`. Score files: `data/processed/model/`.

### Summary per series

| Comparison | Pooled model | Pilots held out |
|---|---|---|
| Beats persistence and raw CAMS | 18 of 24 (clearly 15) | 14 of 24 (clearly 13) |
| Lowest MAE of all six methods | 6 of 24 | 2 of 24 |
| Clearly better than the best reference | 1 of 24 | 0 of 24 |
| Clearly worse than the best reference | 9 of 24 | 16 of 24 |

The best reference is picked per series with the test year, so it is an optimistic yardstick. The skill scores below avoid that choice.

### Skill over all series

| Method | Mean skill vs persistence (%) | Mean skill vs Kalman filter (%) | Mean MAE, 24 series (µg/m³) |
|---|---|---|---|
| selected method | 20.9 | 9.6 | 7.33 |
| model | 18.1 | 6.3 | 7.54 |
| Kalman filter | 8.0 | 0.0 | 7.9 |
| linear MOS | 1.0 | -10.4 | 8.93 |
| bias corrected | 0.0 | -8.5 | 8.66 |
| persistence | 0.0 | -19.1 | 9.42 |
| raw CAMS | -147.0 | -164.4 | 21.61 |

Skill against the Kalman filter by pollutant (%):

| Pollutant | Lead | Series | Model | Linear MOS | Selected method |
|---|---|---|---|---|---|
| NO2 | +1 d | 3 | 3.4 | -9.4 | 1.5 |
| NO2 | +2 d | 3 | -1.3 | -13.6 | -0.9 |
| O3 | +1 d | 2 | -18.5 | -52.4 | 0.0 |
| O3 | +2 d | 2 | -24.8 | -63.6 | 0.0 |
| PM10 | +1 d | 5 | 11.2 | -8.6 | 11.1 |
| PM10 | +2 d | 5 | 3.3 | -16.0 | -0.1 |
| PM2.5 | +1 d | 2 | 45.7 | 46.6 | 46.6 |
| PM2.5 | +2 d | 2 | 34.2 | 40.8 | 40.8 |

Paired 7 day block bootstrap over all series, drawn jointly across series, in points of skill against persistence:

| Pollutant | Method | Against | Series | Gain (skill points) | 95 % interval | Clear |
|---|---|---|---|---|---|---|
| all | selected method | Kalman filter | 24 | 12.9 | 8.3 to 19.0 | yes |
| all | model | Kalman filter | 24 | 10.1 | 5.0 to 16.9 | yes |
| all | selected method | model | 24 | 2.8 | 0.5 to 5.0 | yes |
| all | Kalman filter | persistence | 24 | 8.0 | -2.0 to 14.8 | no |
| all | selected method | persistence | 24 | 20.9 | 15.1 to 25.1 | yes |
| NO2 | selected method | Kalman filter | 6 | -0.4 | -4.0 to 4.3 | no |
| NO2 | model | Kalman filter | 6 | 0.5 | -3.8 to 4.9 | no |
| NO2 | selected method | model | 6 | -0.9 | -3.3 to 2.2 | no |
| NO2 | Kalman filter | persistence | 6 | 27.5 | 20.6 to 33.0 | yes |
| NO2 | selected method | persistence | 6 | 27.1 | 22.1 to 31.6 | yes |
| O3 | selected method | Kalman filter | 4 | 0.0 | 0.0 to 0.0 | no |
| O3 | model | Kalman filter | 4 | -18.7 | -25.8 to -11.2 | yes |
| O3 | selected method | model | 4 | 18.7 | 11.2 to 25.8 | yes |
| O3 | Kalman filter | persistence | 4 | 18.5 | 7.8 to 26.7 | yes |
| O3 | selected method | persistence | 4 | 18.5 | 7.8 to 26.7 | yes |
| PM10 | selected method | Kalman filter | 10 | 12.0 | 5.0 to 21.5 | yes |
| PM10 | model | Kalman filter | 10 | 13.9 | 6.2 to 24.5 | yes |
| PM10 | selected method | model | 10 | -1.8 | -5.8 to 1.5 | no |
| PM10 | Kalman filter | persistence | 10 | -1.9 | -18.9 to 9.8 | no |
| PM10 | selected method | persistence | 10 | 10.2 | 0.3 to 17.0 | yes |
| PM2.5 | selected method | Kalman filter | 4 | 47.6 | 37.7 to 60.8 | yes |
| PM2.5 | model | Kalman filter | 4 | 43.7 | 32.8 to 57.7 | yes |
| PM2.5 | selected method | model | 4 | 4.0 | 0.3 to 7.7 | yes |
| PM2.5 | Kalman filter | persistence | 4 | -7.0 | -24.3 to 6.0 | no |
| PM2.5 | selected method | persistence | 4 | 40.7 | 33.4 to 47.6 | yes |

### Seasons

| Season | selected method | model | Kalman filter | linear MOS | persistence |
|---|---|---|---|---|---|
| Dec to Feb | 8.39 | 8.35 | 9.64 | 10.86 | 10.63 |
| Jun to Aug | 5.81 | 6.19 | 5.98 | 7.43 | 7.16 |
| Mar to May | 7.21 | 7.36 | 8.22 | 8.85 | 9.06 |
| Sep to Nov | 7.98 | 8.33 | 7.8 | 8.65 | 10.96 |

### High values

Days are not selected by the observation (that would reward forecasts that warn too often). Instead, the threshold t is the station's 90th percentile in the training period, the threshold-weighted absolute error |max(f, t) − max(o, t)| counts only errors above t, and exceedances of t are scored as events with POD, FAR and SEDI. Per series: `data/processed/model/high_values.csv`.

| Lead | Method | Mean twAE | Events | Hits | False alarms | POD | FAR | Mean SEDI |
|---|---|---|---|---|---|---|---|---|
| +1 d | linear MOS | 0.94 | 442 | 167 | 81 | 0.38 | 0.33 | 0.6 |
| +1 d | model | 0.98 | 442 | 216 | 100 | 0.49 | 0.32 | 0.59 |
| +1 d | selected method | 1.02 | 442 | 235 | 129 | 0.53 | 0.35 | 0.59 |
| +1 d | persistence | 1.2 | 442 | 237 | 203 | 0.54 | 0.46 | 0.55 |
| +1 d | Kalman filter | 1.31 | 442 | 272 | 181 | 0.62 | 0.4 | 0.64 |
| +1 d | bias corrected | 1.37 | 442 | 254 | 202 | 0.57 | 0.44 | 0.63 |
| +1 d | raw CAMS | 2.66 | 442 | 64 | 407 | 0.14 | 0.86 | 0.54 |
| +2 d | linear MOS | 1.02 | 442 | 132 | 76 | 0.3 | 0.37 | 0.58 |
| +2 d | model | 1.03 | 442 | 182 | 93 | 0.41 | 0.34 | 0.51 |
| +2 d | selected method | 1.09 | 442 | 197 | 141 | 0.45 | 0.42 | 0.59 |
| +2 d | Kalman filter | 1.3 | 442 | 259 | 197 | 0.59 | 0.43 | 0.63 |
| +2 d | bias corrected | 1.37 | 442 | 235 | 209 | 0.53 | 0.47 | 0.59 |
| +2 d | persistence | 1.4 | 442 | 201 | 241 | 0.45 | 0.55 | 0.33 |
| +2 d | raw CAMS | 2.6 | 442 | 57 | 398 | 0.13 | 0.87 | 0.5 |

Model 90 % quantile, mean pinball loss: +1 d 1.86, +2 d 2.16.

Smoother methods (linear MOS, model) have the lowest threshold-weighted error but catch fewer events. The Kalman filter catches the most events with more false alarms.

### Prediction intervals

Target coverage is 80 %. Mean coverage in the test year (pooled): PM2.5 86 %, NO2 84 %, O3 81 %, PM10 80 %. Coverage is lowest for PM10 at İBB Sultangazi 1 (69 to 72 %) and SIM Sultangazi (72 % at +1 d). The calibration months (October and November) have fewer high PM10 days than winter, so the PM10 intervals are too narrow in winter. Mean interval width is about 11 µg/m³ for PM2.5, 28 for PM10, 27 for NO2 and 34 for O3. Per station: `data/processed/model/intervals.csv`.

## 6. Decision

No single method is best everywhere, and the choice between them must not use the test year. Rule for the forecast service:

- For each pilot series, a second model is fitted on 2024 only, and all six methods are scored on January to November 2025 (the selection period). The linear MOS for this step is also fitted on 2024 only.
- The method with the lowest MAE in the selection period is used for that series. Choices (`data/processed/model/selection.csv`): Kalman filter 7 series, linear MOS 7, model 5, running bias correction 3, persistence 2.
- In the test year this rule beats persistence and raw CAMS in 20 of 24 series and matches or beats the test year's best reference in 14 of 24. It is clearly better than the Kalman filter over all series (12.9 skill points) and clearly better than the model alone (2.8 points). One choice went wrong: for İBB Sultangazi 1 PM10 at +2 d the rule chose linear MOS (14.77 against 9.50 for persistence), probably because of the sensor problem in early 2026.

The model is kept as one of the methods. It adds value over the Kalman filter for PM10 only. For PM2.5 the linear MOS is as good or better.

## 7. What the results say

1. **Most of the gain comes from removing the CAMS bias.** A Kalman filter or running bias correction, which needs no training, removes most of the error that persistence and raw CAMS leave. For NO2 and ozone nothing beats it.
2. **Statistical post-processing helps for particles, but the model only for PM10.** For PM2.5 the linear MOS and the model gain more than 40 skill points over the Kalman filter, and the linear MOS is clearly better than the model (4.0 points). For PM10 the model gains about 14 points over the Kalman filter and is clearly better than the linear MOS. A ratio (log scale) Kalman filter does not close the PM2.5 gap (`docs/09-third-review-checks.md`).
3. **The model lacks the recent CAMS error as an input.** An exploratory run on the selection period only (never the test year) added the Kalman filter bias estimate as an input and raised the number of series where the model beat the best reference. This is a planned method for the prospective test.
4. **Transfer to unseen stations is weak against the stronger references.** With the pilot stations held out, the model is clearly worse than the best reference in 16 of 24 series.
5. **Warnings need more than a low average error.** Methods with the lowest average error are not the best at catching high values (see docs/07-alert-rules.md).
6. **Data quality still limits everything.** The series that fail are the ones the data audit flagged.
7. **The test year was reused** while the method set was redesigned. Only the prospective test from December 2026 onward (`docs/08-frozen-protocol.md`) is free of this.

## 8. Limits and known issues

- Only 12 stations, 4 of them with PM2.5. The other municipality stations were not part of this run.
- No cleaning beyond removing negative values. Stuck sensors, zero runs and the flagged 2026 periods are still in the data, in training and in testing.
- CAMS cells for national network stations use nearby municipality station coordinates.
- No weather forecast input. The model only knows about weather through CAMS.
- Intervals assume the calibration months are like the rest of the year, which is not true for PM10 in winter. Intervals exist only for the model, not for the reference methods.
- One test year, looked at during the redesign of the method set. The per series choice rests on 11 months of selection data.
- The CAMS European system was upgraded on 13 November 2024 (inside the training period) and on 13 November 2025 (new emissions and model changes, 18 days before the test year and inside the calibration months). The linear MOS, the gradient boosting model and the interval widths were fitted on older versions and are not refitted. A check of the static 2024 fits by month found no sharp break at either date, but in the winter after the 2025 upgrade the static methods kept 1 to 2 µg/m³ less of their advantage over the Kalman filter than in the winter before (`docs/09-third-review-checks.md`). Season and upgrade fall on the same date, so the cause cannot be separated.
- Station level forecasts only. District maps (step 8) need a way to fill the space between stations.
- Not a medical device. Forecasts feed draft alerts that stay labelled as pending clinical review until step 7 is done with a clinician.

## 9. Next improvements

Exploratory results for the first round of improvements are in `docs/11-package-e.md` (`pipeline/package_e.py`). They are scored on the already seen test year, so they change nothing in the frozen forecast. In short: the recent CAMS error as an input made the model clearly better (2.9 skill points) and as good as the per series choice, the equal weight combination of the corrections had the lowest mean MAE (7.08 µg/m³), a monthly refitted linear MOS beat the static one by 14.6 points, weighting high days catches more high values but costs average skill, cleaning changed little, and online interval tracking fixed the winter PM10 coverage. These will be scored beside the frozen methods in the prospective test. Still open:

1. Ensemble model output statistics on the CAMS ensemble members (needs the member fields from the Atmosphere Data Store).
2. Weather forecast inputs (boundary layer height, wind, stability) from a forecast product, not from ERA5.
3. The other municipality stations and the true coordinates of the national network stations.

## 10. How to run

```
python pipeline/train_model.py
```

Needs `data/processed/stations_sim.parquet`, `data/raw/ibb/` and `data/processed/cams_forecast_at_points.csv.gz` (see `pipeline/README.md`). Takes about one minute. Writes the scores, the selection, the stratified scores, the skill summary, the aggregate bootstrap test and the high value scores to `data/processed/model/`, and the fitted models to `models/` (not committed). Then `python pipeline/make_tables.py` writes `docs/tables.md`.
