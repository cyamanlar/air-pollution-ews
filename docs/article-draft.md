# Correcting a regional air quality forecast with station data for district level health warnings in Istanbul

**Draft manuscript, not peer reviewed.** Version of 19 December 2026.

**Authors:** [Author names to be added]

**Affiliations:** [Affiliations to be added]

**Corresponding author:** [Name and contact to be added]

> The alert levels and health messages described in Section 6 are drafts based on published guidance. They have not been reviewed by a clinician and must not be used to advise patients.

---

## Abstract

**Background.** Istanbul has more than fifteen million residents, frequent exceedances of the World Health Organization (WHO) 2021 air quality guideline levels and no public, station level air pollution forecast for health warnings. The Copernicus Atmosphere Monitoring Service (CAMS) produces a regional ensemble forecast for Europe at about 10 km resolution, but its station optimised product does not include Türkiye.

**Methods.** We built a forecast system for daily PM2.5, PM10, NO2 and ozone (highest 8 hour mean) one and two days ahead at monitoring stations in two pilot districts, Sultangazi on the European side and Ümraniye on the Asian side. Hourly observations came from the national monitoring network and the Istanbul municipality network. We audited data quality, scored two reference forecasts (persistence and raw CAMS), and trained gradient boosting models that correct the CAMS forecast with recent observations. Prediction intervals were set by conformalized quantile regression. The model was fitted on January 2024 to September 2025, calibrated on October and November 2025 and tested on December 2025 to November 2026. Forecasts were then mapped to four draft alert levels for adults with asthma or chronic obstructive pulmonary disease (COPD).

**Results.** Raw CAMS captured day to day variation (correlation about 0.7 with station data) but was biased: NO2 and PM10 were too low by up to 30 µg/m³ and ozone too high by 20 to 50 µg/m³. Persistence had the lower error of the two baselines at almost every station. In the test year the model had a lower mean absolute error (MAE) than the better baseline in 18 of 24 station, pollutant and lead combinations, and the gain was clear under a block bootstrap in 15 of 24. For PM2.5 at the national network station in Sultangazi the MAE fell from 4.9 to 3.1 µg/m³ at one day ahead. A version trained without any pilot station still clearly beat the baselines in 13 of 24 combinations. The model failed at three municipality series that the data audit had already flagged as doubtful. Interval coverage ranged from 79 % to 86 % against a target of 80 %. For the draft push alert (level 2 or higher), the median forecast detected 4 of 14 event days in Sultangazi and 29 of 57 in Ümraniye one day ahead.

**Conclusions.** A light statistical correction of an open regional forecast gives a measurable improvement at station level in Istanbul, and works in part at stations it has not seen. The main limits are sparse PM2.5 monitoring, few high pollution days for verification, and the lack of clinical review of the alert rules. The trade off between missed events and false alarms must be set with clinicians before any public use.

**Keywords:** air quality forecasting, CAMS, model output statistics, gradient boosting, conformal prediction, early warning, Istanbul, asthma, COPD

---

## 1. Introduction

Fine particulate matter (PM2.5), coarse particles (PM10), nitrogen dioxide (NO2) and ozone (O3) are linked to respiratory and cardiovascular illness and death. In 2021 the WHO lowered its guideline levels to a daily mean of 15 µg/m³ for PM2.5, 45 µg/m³ for PM10 and 25 µg/m³ for NO2, and to 100 µg/m³ for the highest 8 hour mean of ozone (WHO, 2021). People with asthma or COPD are among those most sensitive to short episodes of high pollution, and advance warning gives them time to plan activity and keep their medicine at hand.

Short term pollution levels in a city depend strongly on meteorology. A shallow atmospheric boundary layer, a capping inversion and weak winds limit vertical and horizontal mixing and let emissions build up near the ground (Arya, 2001). Synoptic conditions such as a stagnant anticyclone favour such episodes, while frontal passages clear the air (Holton and Hakim, 2012). Chemical transport models represent these processes, but at regional resolution they smooth out local sources such as traffic.

The CAMS regional ensemble provides daily forecasts of the four pollutants over Europe, including Istanbul, as the median of eleven chemical transport models at 0.1° (Marécal et al., 2015). CAMS also offers forecasts optimised at observation sites, but only for stations that report to the European Environment Agency. Türkiye is not among the covered countries. Recent machine learning work has shown that learned models can match or improve on CAMS at global scale (Bodnar et al., 2024), but at about 40 km resolution and without a link to local health thresholds.

The gap we address is therefore practical. Istanbul has an open regional forecast and two open station networks, but no published method that joins them into a station level forecast that is scored against fair baselines and turned into health warnings. This paper reports a first version of such a system for two pilot districts. Its specific aims are:

1. to audit the available station, reanalysis and forecast data,
2. to measure how well two simple reference forecasts perform,
3. to test whether a statistical correction of CAMS with recent observations beats both references one and two days ahead, including at stations not used in training,
4. to quantify forecast uncertainty, and
5. to draft alert levels for adults with asthma or COPD and measure how often they would be correct.

We follow a principle common in forecast verification and in machine learning for climate applications: a model is kept only if it beats simple baselines on held out data under the same conditions (Wilks, 2019, and the course notes "AI for Climate Action", Benchmarks and Evaluation).

**Problem statement.** Adults with asthma or COPD in Sultangazi and Ümraniye have no reliable district level forecast that warns them one to two days before high air pollution days.

---

## 2. Study area and data

### 2.1 Study area and pilot districts

The study box covers Istanbul province with a small buffer (40.50° to 41.75° N, 27.75° to 30.25° E). Two pilot districts were chosen, one on each side of the Bosphorus. Sultangazi (European side) has a national network station that measures all four pollutants. Ümraniye (Asian side) has a national network station with PM2.5, PM10 and NO2 and a municipality station with PM10, NO2 and O3. Both are densely populated residential districts. They were chosen over the western edge districts (Silivri, Arnavutköy), which have good PM2.5 coverage but lower population density.

### 2.2 Data sources

| Role | Dataset | Period used | Notes |
|---|---|---|---|
| Target and persistence | National Air Quality Monitoring Network (SIM), hourly | 2019 to 2026 | Manual Excel export, local time converted to UTC |
| Target and persistence | Istanbul Metropolitan Municipality (İBB) network, hourly | 2019 to November 2026 | 28 stations, no PM2.5 |
| Baseline and model input | CAMS European air quality forecast, ensemble median, 00 UTC run, lead 0 to 71 h | 9 December 2023 to 30 November 2026 | 0.1° grid, surface PM2.5, PM10, NO2, O3 |
| Meteorology (audit only) | ERA5 hourly single levels (Hersbach et al., 2020) | January 2019 to November 2026 | Boundary layer height, wind, temperature, humidity, precipitation, pressure, radiation, cloud |

The CAMS forecast archive is a rolling window of about three years, so the period in which the model can be compared with raw CAMS is limited to December 2023 onward. The CAMS reanalysis covers earlier years but is an analysis, not a forecast, and cannot serve as a forecast baseline.

### 2.3 Data audit

Quality checks followed homogeneity testing practice from climatology (course notes "MTO 311E", cited by title only). Problems were counted and flagged, and no values were removed at this stage.

**National network.** Of 13 Istanbul stations, 9 had usable records for 2019 to 2025, and only 5 measure PM2.5 (Silivri, Sultangazi, Ümraniye, Arnavutköy, Kağıthane). Coverage at kept stations was 88 % to 98 % per pollutant. Long gaps of more than three weeks occurred at four series. Arnavutköy had the worst quality, with long runs of exact zeros (ozone at zero in 18 % of 2020 hours), negative values and many hours with PM2.5 above PM10.

**Municipality network.** Of 28 stations, 26 had more than 80 % coverage for NO2 or PM10. A mobile unit was excluded because of stuck values and negative NO2, and Sultangazi 3 was excluded because of a stuck PM10 sensor.

**ERA5.** All 95 months were complete, with physically plausible ranges (for example boundary layer height 10 to 3,736 m, mean 534 m). Friction velocity was missing for October 2026.

**CAMS.** All 1,088 daily forecasts from 9 December 2023 to 30 November 2026 were present.

**Time convention.** Mean weekday NO2 at municipality stations peaks at 06 UTC, which is 09 local time and matches the expected morning traffic peak. This supports the conversion of local time to UTC.

**Special periods.** The median April NO2 across stations was 23 µg/m³ in 2019, 15 in 2020 and 24 in 2021. Spring 2020 (lockdown) is unusual. It lies outside the model period used here.

**Raw CAMS against stations.** For the next day (daily means, 2024 and 2025, median over municipality stations), CAMS was too low for NO2 (bias −16.6 µg/m³) and PM10 (−7.8 µg/m³) and too high for ozone (+33.4 µg/m³). Correlation was 0.66 to 0.69. This pattern is physically expected. A 10 km grid dilutes traffic emissions, so NO2 is underestimated near roads. Fresh nitric oxide from traffic removes ozone locally, a titration effect the grid cannot resolve, so ozone is overestimated at urban sites.

---

## 3. Methods

### 3.1 Forecast set up

Forecasts are issued daily at 08 UTC (11:00 Istanbul time), when CAMS has published the first two forecast days. Targets are Istanbul calendar days. Lead +1 d is the next day (CAMS lead hours 21 to 44 of the 00 UTC run) and lead +2 d is the day after (lead hours 45 to 68). The daily value is the mean for PM2.5, PM10 and NO2 and the highest 8 hour running mean for ozone, the metrics used in health guidelines. A day counts only if at least 18 hourly values are present. Negative values were removed. No other cleaning was applied in this version.

### 3.2 Baselines

- **Persistence.** The forecast for both leads is the mean of the last 24 observed hours before issue. For ozone it is the highest 8 hour mean of the previous day.
- **Raw CAMS.** The CAMS daily value at the grid cell nearest the station, with no correction.

Both baselines and the model are scored on exactly the same days: days where the observation, persistence and raw CAMS all exist.

### 3.3 Model

We use a model output statistics approach, in which a statistical model corrects the output of a physical model with local observations. One gradient boosting regressor (scikit-learn `HistGradientBoostingRegressor`, Pedregosa et al., 2011) is trained per pollutant and lead, giving eight models. Each model is pooled across all training stations and receives no station identifier, so it can be applied at stations it has not seen.

The target is the difference between the observed daily value and persistence. The model is fitted with an absolute error loss, so it estimates the conditional median, which matches the MAE score.

All inputs are known at issue time:

| Input | Meaning |
|---|---|
| Persistence | Mean of last 24 observed hours (ozone: previous day highest 8 hour mean) |
| Observed lags | Observed daily value 1, 2 and 3 days before issue |
| CAMS, same pollutant | CAMS daily value for the target day |
| CAMS change | CAMS value for the issue day and the change CAMS expects |
| CAMS, all pollutants | CAMS daily values of PM2.5, PM10, NO2 and O3 for the target day |
| Calendar | Weekday, and season as sine and cosine of day of year |

ERA5 was not used as an input. It is released about five days after real time and cannot describe tomorrow's weather. The model therefore sees meteorology only through the CAMS fields.

Hyperparameters were fixed once before testing and not tuned on the test year: learning rate 0.05, 300 iterations, 15 leaves, at least 40 days per leaf, L2 regularisation 1.0 and a fixed random seed.

### 3.4 Training, calibration and test periods

| Period | Target days | Use |
|---|---|---|
| Training | 1 January 2024 to 30 September 2025 | Fit models |
| Calibration | 1 October to 30 November 2025 | Set interval width |
| Test | 1 December 2025 to 30 November 2026 | All reported scores |

Twelve stations were used for training: the five pilot stations (SIM Sultangazi, SIM Ümraniye, İBB Sultangazi 1, İBB Sultangazi 2, İBB Ümraniye 1) and seven other national network stations. The number of training stations per pollutant was 4 for PM2.5, 10 for PM10, 12 for NO2 and 7 for ozone. National network exports contain no coordinates, so their CAMS cell was taken from the nearest municipality station in the same or a neighbouring district.

To test transfer to unseen locations, the same model was also trained with all Sultangazi and Ümraniye stations held out and then scored at those stations.

### 3.5 Uncertainty

Two further gradient boosting models per pollutant and lead estimate the 10th and 90th percentiles. Their interval was widened or narrowed on the calibration months by conformalized quantile regression (Romano et al., 2019), with a target coverage of 80 %.

### 3.6 Verification

Continuous scores were MAE, bias (forecast minus observed) and Pearson correlation. A model was called clearly better than a baseline when the 95 % interval of the MAE difference, from a moving block bootstrap with 7 day blocks (Künsch, 1989), lay entirely below zero. Event scores followed standard categorical verification (Jolliffe and Stephenson, 2012): probability of detection (POD), false alarm ratio (FAR) and critical success index (CSI).

---

## 4. Results

### 4.1 Baselines

In the test year persistence had a lower MAE than raw CAMS at almost every pilot station and pollutant (Table 1). Daily pollution in Istanbul changes slowly. The day to day correlation of NO2 at SIM Ümraniye was 0.83, and persistence has no systematic bias. Raw CAMS had the lower MAE only for PM10 at İBB Ümraniye 1. CAMS was nevertheless better at timing. For PM2.5 its correlation with observations was 0.76 to 0.82, against 0.39 to 0.56 for persistence. Its error came mainly from bias. Errors at +2 d were only slightly larger than at +1 d for both baselines.

**Table 1.** Baseline MAE (µg/m³) in the test year, December 2025 to November 2026.

| Station | Pollutant | Days | Observed mean | Persistence +1 d | Raw CAMS +1 d | Persistence +2 d | Raw CAMS +2 d | CAMS bias |
|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | 354 | 19.5 | 4.9 | 8.1 | 6.1 | 8.2 | −4.6 |
| SIM Sultangazi | PM10 | 349 | 48.4 | 14.1 | 29.2 | 16.7 | 29.7 | −28.6 |
| SIM Sultangazi | NO2 | 356 | 30.9 | 9.8 | 19.4 | 12.0 | 19.6 | −18.1 |
| SIM Sultangazi | O3 | 318 | 59.3 | 13.9 | 22.4 | 14.0 | 22.1 | +22.0 |
| İBB Sultangazi 1 | PM10 | 343 | 32.1 | 7.9 | 24.0 | 9.5 | 24.2 | −12.9 |
| İBB Sultangazi 2 | PM10 | 351 | 46.7 | 5.3 | 29.4 | 6.0 | 29.8 | −27.1 |
| SIM Ümraniye | PM2.5 | 347 | 12.6 | 3.7 | 4.9 | 4.4 | 4.8 | +2.5 |
| SIM Ümraniye | PM10 | 296 | 30.6 | 10.0 | 12.9 | 11.2 | 13.1 | −10.5 |
| SIM Ümraniye | NO2 | 344 | 41.9 | 9.5 | 29.9 | 11.2 | 30.2 | −29.7 |
| İBB Ümraniye 1 | PM10 | 361 | 22.6 | 8.1 | 7.8 | 9.6 | 7.8 | −2.6 |
| İBB Ümraniye 1 | NO2 | 356 | 31.5 | 11.2 | 18.6 | 13.8 | 18.9 | −18.6 |
| İBB Ümraniye 1 | O3 | 365 | 26.1 | 7.5 | 51.5 | 7.8 | 51.5 | +51.5 |

### 4.2 Model skill

Table 2 compares the model with the better of the two baselines for each series.

**Table 2.** Test year MAE (µg/m³). "Pooled" is trained on all 12 stations. "Held out" is trained without any pilot station. "Clear" means the 95 % bootstrap interval of the MAE difference lies below zero.

| Station | Pollutant | Lead | Better baseline | Pooled | Held out | Clear, pooled | Clear, held out |
|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | +1 d | 4.9 | 3.1 | 3.5 | yes | yes |
| SIM Sultangazi | PM2.5 | +2 d | 6.1 | 3.6 | 3.9 | yes | yes |
| SIM Sultangazi | PM10 | +1 d | 14.1 | 10.4 | 14.9 | yes | no |
| SIM Sultangazi | PM10 | +2 d | 16.7 | 11.7 | 16.7 | yes | not clear |
| SIM Sultangazi | NO2 | +1 d | 9.8 | 6.6 | 7.1 | yes | yes |
| SIM Sultangazi | NO2 | +2 d | 12.0 | 7.0 | 7.7 | yes | yes |
| SIM Sultangazi | O3 | +1 d | 13.9 | 10.3 | 10.7 | yes | yes |
| SIM Sultangazi | O3 | +2 d | 14.0 | 11.0 | 11.5 | yes | yes |
| İBB Sultangazi 1 | PM10 | +1 d | 7.9 | 8.7 | 12.6 | no | no |
| İBB Sultangazi 1 | PM10 | +2 d | 9.5 | 10.4 | 13.9 | no | no |
| İBB Sultangazi 2 | PM10 | +1 d | 5.3 | 6.5 | 15.0 | no | no |
| İBB Sultangazi 2 | PM10 | +2 d | 6.0 | 6.1 | 17.2 | no | no |
| SIM Ümraniye | PM2.5 | +1 d | 3.7 | 2.5 | 2.5 | yes | yes |
| SIM Ümraniye | PM2.5 | +2 d | 4.4 | 2.9 | 2.9 | yes | yes |
| SIM Ümraniye | PM10 | +1 d | 10.0 | 7.2 | 7.8 | yes | yes |
| SIM Ümraniye | PM10 | +2 d | 11.2 | 8.1 | 8.6 | yes | yes |
| SIM Ümraniye | NO2 | +1 d | 9.5 | 8.9 | 11.0 | not clear | no |
| SIM Ümraniye | NO2 | +2 d | 11.2 | 10.5 | 12.8 | not clear | no |
| İBB Ümraniye 1 | PM10 | +1 d | 7.8 (CAMS) | 6.6 | 6.8 | yes | yes |
| İBB Ümraniye 1 | PM10 | +2 d | 7.8 (CAMS) | 7.3 | 7.3 | not clear | not clear |
| İBB Ümraniye 1 | NO2 | +1 d | 11.2 | 7.1 | 7.0 | yes | yes |
| İBB Ümraniye 1 | NO2 | +2 d | 13.8 | 8.1 | 7.4 | yes | yes |
| İBB Ümraniye 1 | O3 | +1 d | 7.5 | 9.3 | 9.0 | no | no |
| İBB Ümraniye 1 | O3 | +2 d | 7.8 | 9.6 | 8.4 | no | no |

The better baseline is persistence unless marked CAMS.

The pooled model beat both baselines in 18 of 24 series and was clearly better in 15. The held out model beat both in 15 of 24 and was clearly better in 13. At the national network stations the model reduced the persistence error by roughly 20 % to 40 %. For example, PM2.5 MAE at SIM Sultangazi fell from 4.9 to 3.1 µg/m³ (+1 d) and from 6.1 to 3.6 µg/m³ (+2 d), and NO2 MAE at İBB Ümraniye 1 fell from 11.2 to 7.1 µg/m³ (+1 d).

Transfer to unseen stations worked for PM2.5, NO2 at Sultangazi and İBB Ümraniye 1, and ozone at SIM Sultangazi. It did not work for PM10 at SIM Sultangazi or NO2 at SIM Ümraniye, which lost their gain when the pilot stations were held out.

The model failed at three series: PM10 at İBB Sultangazi 1 and 2, and ozone at İBB Ümraniye 1. All three had been flagged in the audit or baseline analysis. İBB Sultangazi 1 PM10 averaged only 9 µg/m³ from January to March 2026, İBB Ümraniye 1 ozone dropped to a 2026 mean of 19 µg/m³ against 30 to 36 µg/m³ in earlier years, and İBB Sultangazi 2 PM10 is unusually smooth from day to day (persistence MAE 5.3 µg/m³ against 14.1 at the national station in the same district). We interpret these failures as a mismatch between a model trained mostly on national network stations and series that are either faulty or differently processed, but we have not confirmed the cause.

### 4.3 Operational choice

For the forecast service the model is used where it clearly beat the better baseline (15 series), and the better baseline is used for the other 9. This choice was made with the test year, so the test year is no longer an independent check of the choice itself. It must be checked again on data from December 2026 onward.

### 4.4 Prediction intervals

Mean empirical coverage of the 80 % intervals in the test year was 86 % for PM2.5, 84 % for NO2, 81 % for ozone and 79 % for PM10. Coverage was lowest for PM10 at İBB Sultangazi 1 (68 %) and SIM Sultangazi (74 % to 76 %). The calibration months contain fewer high PM10 days than winter, so PM10 intervals were too narrow in winter. Mean interval widths were 10 to 13 µg/m³ for PM2.5, 21 to 34 for PM10, 23 to 32 for NO2 and 28 to 38 for ozone.

### 4.5 Event skill at the WHO guideline levels

Using the WHO 2021 guideline levels as event thresholds, the model mostly reduced false alarms compared with persistence. At SIM Sultangazi, PM2.5 CSI rose from 0.69 (persistence) to 0.78 and FAR fell from 0.18 to 0.09. At İBB Ümraniye 1, NO2 CSI rose from 0.59 to 0.73. At these low thresholds events occur on most days (for example 281 of 354 days for PM2.5 at SIM Sultangazi), so event scores at the guideline level say little about warnings for rare high days. Ozone exceedances were too rare to score (9 days at SIM Sultangazi, none at İBB Ümraniye 1).

---

## 5. Draft alert rules

> **Draft, pending clinical review.** The levels and messages below were derived from published guidance only. No clinician has reviewed them.

### 5.1 Target group and sources

The first target group is adults with asthma or COPD who live or work in the two pilot districts. Levels combine the WHO 2021 guideline levels (WHO, 2021) with the European Air Quality Index bands of the European Environment Agency, which were revised in 2024 to follow the WHO guidelines (EEA, 2024).

### 5.2 Levels

Each pollutant receives a level from its forecast daily value. The worst pollutant sets the level of the day, and a district takes the highest level among its stations.

**Table 3.** Draft alert levels (µg/m³, daily mean, ozone as highest 8 hour mean).

| Level | Name | PM2.5 | PM10 | NO2 | O3 |
|---|---|---|---|---|---|
| 0 | Low | up to 15 | up to 45 | up to 25 | up to 100 |
| 1 | Moderate | above 15 | above 45 | above 25 | above 100 |
| 2 | High | above 50 | above 120 | above 60 | above 120 |
| 3 | Very high | above 90 | above 195 | above 100 | above 160 |

The European index applies these bands to hourly values. Applying them to daily values makes the levels less strict than the index. Whether daily or hourly values are more suitable for this group is an open clinical question.

Level 1 is shown in the app but does not trigger a push notification, because it occurred on about nine of ten days in the test year. Level 2 triggers a push the day before, and level 3 two days before and again the day before. Messages point users to their own action plan and to emergency help, and never advise changing medicine.

### 5.3 Test year frequency and verification

In the test year the observed share of level 2 or higher days was 4 % in Sultangazi (14 days) and 16 % in Ümraniye (57 days, one of them level 3). Almost all were NO2 days with a daily mean above 60 µg/m³, clustered in autumn and winter.

**Table 4.** Verification of the level 2 or higher push alert, test year, district level.

| District | Lead | Rule | Event days | Hits | Misses | False alarms | POD | FAR |
|---|---|---|---|---|---|---|---|---|
| Sultangazi | +1 d | median | 14 | 4 | 10 | 1 | 0.29 | 0.20 |
| Sultangazi | +1 d | upper 80 % bound | 14 | 12 | 2 | 43 | 0.86 | 0.78 |
| Sultangazi | +2 d | median | 14 | 4 | 10 | 2 | 0.29 | 0.33 |
| Ümraniye | +1 d | median | 57 | 29 | 28 | 21 | 0.51 | 0.42 |
| Ümraniye | +1 d | upper 80 % bound | 57 | 39 | 18 | 49 | 0.68 | 0.56 |
| Ümraniye | +2 d | median | 57 | 24 | 33 | 23 | 0.42 | 0.49 |

Warning on the median forecast keeps false alarms low but misses most high days in Sultangazi. Warning when the upper bound of the interval reaches level 2 catches most high days but makes most warnings false. The demo version uses the median for push alerts and shows the upper bound in the app as "possible high". The balance between misses and false alarms is a clinical and ethical decision, and we leave it to clinical review.

---

## 6. Discussion

### 6.1 What the results show

The results support a simple physical and statistical picture. CAMS carries information about the weather and transport that drive day to day changes, which persistence lacks. Station observations carry information about local emissions and local chemistry that a 10 km grid lacks. A model that combines the two reduces error beyond either source alone. The size of the CAMS biases (NO2 and PM10 too low, ozone too high) is consistent with grid dilution of traffic emissions and with ozone titration by nitric oxide near roads.

The pooled design without station identifiers is a deliberate choice for a city where most districts have no PM2.5 monitor. The held out experiment shows that this transfer works for some pollutants and not others. PM10 depends more on local sources such as construction, road dust and resuspension, which a pooled model cannot learn without local data.

### 6.2 Uncertainty and robustness

Several features of the evaluation limit how far the numbers can be trusted.

1. **One test year.** All scores come from a single year. Interannual variation in meteorology and emissions may change them.
2. **Few high days.** There were only 14 level 2 days in Sultangazi. POD and FAR values for the push alert therefore carry wide uncertainty that we have not yet quantified.
3. **Model selection on the test year.** The rule that chooses between model and baseline per series was set with the test year, which makes the reported operational skill optimistic.
4. **Uncleaned data.** Stuck sensors, zero runs and the flagged 2026 periods remain in both training and test data. This may lower the measured skill or, where faults persist, make persistence look better than it is.
5. **Location approximation.** National network stations use the CAMS cell of a nearby municipality station. At 10 km resolution this is unlikely to change the cell in most cases, but it is unverified.
6. **Interval calibration.** The intervals were calibrated on two autumn months and are too narrow for PM10 in winter.

### 6.3 Related work

Model output statistics has long been used to correct numerical weather and air quality forecasts at stations (Wilks, 2019). CAMS applies a similar correction for European stations, but not for Türkiye. Global learned models such as Aurora (Bodnar et al., 2024) improve the gridded forecast itself, at coarser resolution. Our contribution is narrower: an open, reproducible station level correction for Istanbul, scored against fair baselines, with calibrated intervals and a direct link to draft health alert levels.

### 6.4 Health communication

Evidence on whether air quality alerts change behaviour or health outcomes is mixed, and alerts can have unintended effects such as anxiety or extra emergency visits [references to be added]. For this reason the alert rules are framed as drafts, every message carries a "Draft, pending clinical review" label, and nine specific questions are prepared for clinical reviewers, including daily versus hourly thresholds, push levels and the acceptable rate of false alarms. The system is not a medical device.

---

## 7. Limitations

- Only 5 of 13 national network stations in Istanbul measure PM2.5, and the municipality network measures none. PM2.5 results rest on 4 training stations.
- Only 12 of the available stations were used. The remaining municipality stations were not included in this version.
- No weather forecast input was used. Boundary layer height, wind and stability, which theory identifies as key drivers, enter only through CAMS.
- Forecasts are at station locations. District maps require a method to fill the space between stations, and districts without a station will have higher uncertainty.
- The CAMS archive restricts the comparison to about three years, and the model period does not include a full repeat of rare episode types.
- The alert rules have not been reviewed by clinicians or tested with patients, and have not been compared with the national air quality index bands.

---

## 8. Conclusions and next steps

A gradient boosting correction of the CAMS regional forecast with recent station observations beat both persistence and raw CAMS in most station, pollutant and lead combinations in a full test year in two Istanbul districts, with roughly calibrated 80 % intervals. The method is light, uses only open data and runs in about a minute. Its failures coincide with station series that the data audit had already flagged, which underlines that data quality limits forecast quality.

Planned next steps are: clean the station data and retrain, add the remaining municipality stations with a network flag, add weather forecast inputs for boundary layer height, wind and stability, obtain the true coordinates of national network stations, calibrate intervals by season, rescore on data from December 2026 onward, and complete clinical review of the alert levels and messages before any use with patients.

---

## Data and code availability

All code is in the project repository: data download and audit scripts, baselines (`pipeline/baselines.py`), model training (`pipeline/train_model.py`) and alert rules (`pipeline/alert_rules.py`). Score tables are in `data/processed/baselines/`, `data/processed/model/` and `data/processed/alerts/`. CAMS and ERA5 data are available from the Copernicus Atmosphere and Climate Data Stores under the Copernicus licence. Station data are available from the national monitoring network download page and the Istanbul Metropolitan Municipality open data portal. [Repository link to be added.]

## Author contributions

[To be added.]

## Competing interests

[To be added.]

## Acknowledgements

This work contains modified Copernicus Atmosphere Monitoring Service and Copernicus Climate Change Service information. Neither the European Commission nor ECMWF is responsible for any use of this information. [Further acknowledgements to be added.]

---

## References

Arya, S. P. (2001). *Introduction to Micrometeorology*, 2nd ed. Academic Press, San Diego.

Bodnar, C., Bruinsma, W. P., Lucic, A., et al. (2024). Aurora: A foundation model of the atmosphere. arXiv:2405.13063.

European Environment Agency (2024). European Air Quality Index. https://airindex.eea.europa.eu/AQI

Hersbach, H., Bell, B., Berrisford, P., Hirahara, S., Horányi, A., Muñoz-Sabater, J., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146(730), 1999 to 2049.

Holton, J. R. and Hakim, G. J. (2012). *An Introduction to Dynamic Meteorology*, 5th ed. Academic Press, Oxford.

Jolliffe, I. T. and Stephenson, D. B. (eds.) (2012). *Forecast Verification: A Practitioner's Guide in Atmospheric Science*, 2nd ed. Wiley, Chichester.

Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics*, 17(3), 1217 to 1241.

Marécal, V., Peuch, V.-H., Andersson, C., et al. (2015). A regional air quality forecasting system over Europe: the MACC-II daily ensemble production. *Geoscientific Model Development*, 8, 2777 to 2813.

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825 to 2830.

Romano, Y., Patterson, E. and Candès, E. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems*, 32.

Wilks, D. S. (2019). *Statistical Methods in the Atmospheric Sciences*, 4th ed. Elsevier, Amsterdam.

World Health Organization (2021). *WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide*. World Health Organization, Geneva.

**Course notes cited by title only:** "AI for Climate Action" (MIT 6.S891, Spring 2026), lecture "Benchmarks and Evaluation". "MTO 311E" course notes on homogeneity and trend analysis. "MTO 426E Micrometeorology" lecture notes.

**Data sources:** CAMS European air quality forecasts (Atmosphere Data Store). ERA5 hourly data on single levels (Climate Data Store). National Air Quality Monitoring Network station data download (sim.csb.gov.tr). Istanbul Metropolitan Municipality open data portal (data.ibb.gov.tr).
