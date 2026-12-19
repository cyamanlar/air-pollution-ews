# Step 6. Forecast model and model card

Status: first version, trained and tested on 18 December 2026. Script: `pipeline/train_model.py`. All numbers below come from `data/processed/model/` after running that script.

## 1. In one paragraph

The model takes the CAMS forecast and corrects it with the last few days of station measurements. It forecasts the daily value of PM2.5, PM10, NO2 and ozone for tomorrow (+1 d) and the day after (+2 d) at a station. In the test year (December 2025 to November 2026), which the model never saw during fitting, it beats both baselines in 18 of the 24 pilot station, pollutant and lead combinations, and clearly beats them (95 % interval of the gain above zero) in 15. It does not beat persistence for PM10 at the two municipality stations in Sultangazi or for ozone at the municipality station in Ümraniye. For those cases the system keeps using the better baseline.

## 2. What it forecasts

| Item | Value |
|---|---|
| Pollutants | PM2.5, PM10, NO2 (daily mean), O3 (highest 8 hour mean of the day) |
| Leads | +1 d and +2 d, Istanbul calendar days |
| Issue time | 08 UTC (11:00 Istanbul), when the CAMS forecast for the next days is available |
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

Daily values, the 18 hour rule and the removal of negative values are the same as in step 5. The test days are exactly the baseline test days (a day counts only if the observation, persistence and raw CAMS all exist), so the numbers can be compared one to one with `docs/05-baselines.md`.

## 5. Results on the test year

MAE in µg/m³. "Pooled" is the model trained on all 12 stations. "Pilots held out" is the same model trained without any Sultangazi or Ümraniye station, to see how it does at stations it has never seen. "Clearly better" means the 95 % interval of the MAE difference, from a bootstrap over 7 day blocks, lies below zero.

| Station | Pollutant | Lead | Better baseline, MAE | Model MAE, pooled | Model MAE, pilots held out | Clearly better, pooled | Clearly better, held out |
|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | +1 d | persistence 4.9 | 3.1 | 3.5 | yes | yes |
| SIM Sultangazi | PM2.5 | +2 d | persistence 6.1 | 3.6 | 3.9 | yes | yes |
| SIM Sultangazi | PM10 | +1 d | persistence 14.1 | 10.4 | 14.9 | yes | no |
| SIM Sultangazi | PM10 | +2 d | persistence 16.7 | 11.7 | 16.7 | yes | not clear |
| SIM Sultangazi | NO2 | +1 d | persistence 9.8 | 6.6 | 7.1 | yes | yes |
| SIM Sultangazi | NO2 | +2 d | persistence 12.0 | 7.0 | 7.7 | yes | yes |
| SIM Sultangazi | O3 | +1 d | persistence 13.9 | 10.3 | 10.7 | yes | yes |
| SIM Sultangazi | O3 | +2 d | persistence 14.0 | 11.0 | 11.5 | yes | yes |
| İBB Sultangazi 1 | PM10 | +1 d | persistence 7.9 | 8.7 | 12.6 | no | no |
| İBB Sultangazi 1 | PM10 | +2 d | persistence 9.5 | 10.4 | 13.9 | no | no |
| İBB Sultangazi 2 | PM10 | +1 d | persistence 5.3 | 6.5 | 15.0 | no | no |
| İBB Sultangazi 2 | PM10 | +2 d | persistence 6.0 | 6.1 | 17.2 | no | no |
| SIM Ümraniye | PM2.5 | +1 d | persistence 3.7 | 2.5 | 2.5 | yes | yes |
| SIM Ümraniye | PM2.5 | +2 d | persistence 4.4 | 2.9 | 2.9 | yes | yes |
| SIM Ümraniye | PM10 | +1 d | persistence 10.0 | 7.2 | 7.8 | yes | yes |
| SIM Ümraniye | PM10 | +2 d | persistence 11.2 | 8.1 | 8.6 | yes | yes |
| SIM Ümraniye | NO2 | +1 d | persistence 9.5 | 8.9 | 11.0 | not clear | no |
| SIM Ümraniye | NO2 | +2 d | persistence 11.2 | 10.5 | 12.8 | not clear | no |
| İBB Ümraniye 1 | PM10 | +1 d | raw CAMS 7.8 | 6.6 | 6.8 | yes | yes |
| İBB Ümraniye 1 | PM10 | +2 d | raw CAMS 7.8 | 7.3 | 7.3 | not clear | not clear |
| İBB Ümraniye 1 | NO2 | +1 d | persistence 11.2 | 7.1 | 7.0 | yes | yes |
| İBB Ümraniye 1 | NO2 | +2 d | persistence 13.8 | 8.1 | 7.4 | yes | yes |
| İBB Ümraniye 1 | O3 | +1 d | persistence 7.5 | 9.3 | 9.0 | no | no |
| İBB Ümraniye 1 | O3 | +2 d | persistence 7.8 | 9.6 | 8.4 | no | no |

"Not clear" means the model has the lower MAE but the interval still includes zero. "No" means the model is worse or no better.

Summary:

| Run | Beats both baselines | Clearly better |
|---|---|---|
| Pooled | 18 of 24 | 15 of 24 |
| Pilots held out | 15 of 24 | 13 of 24 |

Full scores, including bias, RMSE and correlation for all three methods: `data/processed/model/scores.csv`. Every forecast: `data/processed/model/predictions.csv`.

### Warning scores

Same provisional WHO 2021 thresholds as step 5 (placeholders until step 7). Test year, lead +1 d, pooled model.

| Station | Pollutant | Event days | CSI, model / persistence / raw CAMS | FAR, model / persistence |
|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 281 | 0.78 / 0.69 / 0.39 | 0.09 / 0.18 |
| SIM Sultangazi | PM10 | 196 | 0.58 / 0.53 / 0.12 | 0.20 / 0.32 |
| SIM Sultangazi | NO2 | 221 | 0.73 / 0.66 / 0.21 | 0.17 / 0.19 |
| SIM Ümraniye | PM2.5 | 78 | 0.54 / 0.33 / 0.54 | 0.40 / 0.51 |
| SIM Ümraniye | PM10 | 38 | 0.38 / 0.30 / 0.18 | 0.43 / 0.54 |
| İBB Ümraniye 1 | NO2 | 189 | 0.73 / 0.59 / 0.26 | 0.19 / 0.25 |
| İBB Sultangazi 2 | PM10 | 210 | 0.67 / 0.82 / 0.04 | 0.13 / 0.11 |

The model mostly cuts false alarms. Ozone events are too rare at these stations (9 days at SIM Sultangazi, none at İBB Ümraniye 1) to score.

### Prediction intervals

Target coverage is 80 %. Mean coverage in the test year (pooled): PM2.5 86 %, NO2 84 %, O3 81 %, PM10 79 %. Coverage is lowest for PM10 at İBB Sultangazi 1 (68 %) and SIM Sultangazi (74 to 76 %). The calibration months (October and November) have fewer high PM10 days than winter, so the PM10 intervals are too narrow in winter. Mean interval width is 10 to 13 µg/m³ for PM2.5, 21 to 34 for PM10, 23 to 32 for NO2 and 28 to 38 for O3. Per station: `data/processed/model/intervals.csv`.

## 6. Decision

The model meets the step 6 bar for most series, so it is kept. Rule for the forecast service:

- Use the model where it clearly beats the better baseline in the test year (15 series): all PM2.5, NO2 at SIM Sultangazi and İBB Ümraniye 1, O3 at SIM Sultangazi, PM10 at SIM Sultangazi, SIM Ümraniye and İBB Ümraniye 1 (+1 d).
- Use the better baseline for the other 9 series: persistence for PM10 at İBB Sultangazi 1 and 2, O3 at İBB Ümraniye 1 and NO2 at SIM Ümraniye, raw CAMS for PM10 at İBB Ümraniye 1 (+2 d).

This choice was made with the test year, so the test year is no longer a fully independent check for the choice itself. It must be checked again on new data from December 2026 on, before any public use.

## 7. What the results say

1. **The correction works where the data is good.** At the national network stations the model cuts the error of persistence by 20 to 40 % for PM2.5, PM10, NO2 and O3 at Sultangazi, and by about 30 % for PM2.5 and PM10 at Ümraniye.
2. **It also works at stations it has never seen** for PM2.5, NO2 and O3. For PM10 at Sultangazi and NO2 at Ümraniye, the held out run loses its gain. These need local data in training.
3. **It fails where the measurements are in doubt.** The data audit flagged İBB Sultangazi 1 PM10 (very low in January to March 2026) and İBB Ümraniye 1 O3 (much lower in 2026). İBB Sultangazi 2 PM10 is very smooth from day to day (persistence error 5 µg/m³, against 14 at the national station in the same district). A model trained mostly on national network stations does not fit these series.
4. **+2 d is only a little worse than +1 d**, as for the baselines.

## 8. Limits and known issues

- Only 12 stations, 4 of them with PM2.5. The other municipality stations were not part of this run.
- No cleaning beyond removing negative values. Stuck sensors, zero runs and the flagged 2026 periods are still in the data, in training and in testing.
- CAMS cells for national network stations use nearby municipality station coordinates.
- No weather forecast input. The model only knows about weather through CAMS.
- Intervals assume the calibration months are like the rest of the year, which is not true for PM10 in winter.
- Station level forecasts only. District maps (step 8) need a way to fill the space between stations.
- Not a medical device. Forecasts feed draft alerts that stay labelled as pending clinical review until step 7 is done with a clinician.

## 9. Next improvements

1. Add the other municipality stations and a data source flag (national or municipality) as an input.
2. Clean the station data (stuck values, zero runs, the flagged 2026 periods) and retrain.
3. Add weather forecast inputs (boundary layer height, wind, stability) from a forecast product, not from ERA5.
4. Get the true coordinates of the national network stations.
5. Recalibrate the intervals by season.
6. Score again on December 2026 onward.

## 10. How to run

```
python pipeline/train_model.py
```

Needs `data/processed/stations_sim.parquet`, `data/raw/ibb/` and `data/processed/cams_forecast_at_points.csv.gz` (see `pipeline/README.md`). Takes about one minute. Writes the scores to `data/processed/model/` and the fitted models to `models/` (not committed).
