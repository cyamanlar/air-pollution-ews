# Correcting a regional air quality forecast with station data for health warnings at Istanbul monitoring stations

**Draft manuscript, not peer reviewed.** Version of 20 December 2026. Revised after two independent reviews. All numbers come from one run of the pipeline under the protocol frozen on 20 December 2026 (`docs/08-frozen-protocol.md`), and all tables are generated from the score files (`docs/tables.md`).

**Authors:** [Author names to be added]

**Affiliations:** [Affiliations to be added]

**Corresponding author:** [Name and contact to be added]

> The alert levels and health messages described in Section 5 are drafts based on published guidance. They have not been reviewed by a clinician and must not be used to advise patients.

---

## Abstract

**Background.** Istanbul has more than fifteen million residents, frequent exceedances of the World Health Organization (WHO) 2021 air quality guideline levels and, to our knowledge, no public, verified station level air pollution forecast for health warnings. The Copernicus Atmosphere Monitoring Service (CAMS) regional ensemble covers the city at about 10 km resolution, but the CAMS forecasts optimised at observation sites do not include Türkiye.

**Methods.** We forecast daily PM2.5, PM10, NO2 and ozone (highest 8 hour mean) one and two days ahead at five monitoring stations in two pilot districts, Sultangazi on the European side and Ümraniye on the Asian side. Forecasts are issued at 10 UTC, when CAMS guarantees both forecast days. After a quality audit of the national and municipal networks, we compared six forecasts on identical days: persistence, raw CAMS, CAMS with a 30 day running bias correction, CAMS with a Kalman filter bias correction, a linear model output statistics (MOS) regression, and a gradient boosting model with conformalized 80 % prediction intervals. Models were fitted on January 2024 to September 2025 and tested on December 2025 to November 2026. The method used for each series was chosen on January to November 2025, without the test year. Skill was measured against persistence and against the Kalman filter, with a paired block bootstrap over all series, and high values were scored with a threshold-weighted error and extremal dependence scores. Forecasts were mapped to draft alert levels for adults with asthma or chronic obstructive pulmonary disease (COPD).

**Results.** The draft level 2 warning, issued one day ahead from the method chosen per series, caught only 3 of 14 high days in Sultangazi (95 % interval 0.08 to 0.48) and 20 of 57 in Ümraniye (0.24 to 0.48). Raw CAMS was strongly biased (NO2 and PM10 too low, ozone too high). A Kalman filter bias correction, which needs no training, was the best of the five reference forecasts in 11 of 24 station, pollutant and lead combinations. The method chosen per series reduced the mean absolute error by 20.9 % against persistence and by 9.6 % against the Kalman filter. Over all series the gain against the Kalman filter was clear (12.9 skill points, 95 % interval 8.3 to 19.0), but it came only from particulate matter: 47.6 points for PM2.5 and 12.0 for PM10, none for NO2, and none for ozone, where the gradient boosting model was clearly worse than the Kalman filter. For PM2.5 the gain came from a linear MOS regression, which the gradient boosting model did not improve on. The gradient boosting model added value over the Kalman filter for PM10 only (13.9 points, 95 % interval 6.2 to 24.5). It was clearly better than the best reference in 1 of 24 series and clearly worse in 9.

**Conclusions.** At Istanbul stations most of the achievable gain comes from removing the CAMS bias with recent observations. A linear regression adds value for PM2.5, and gradient boosting adds value only for PM10. The warnings miss most high days. The contribution of this work is an open, audited station forecast for a region outside the CAMS station product, verified against strong references and linked to draft health alerts. The forecasts are for station locations, not districts. A prospective test on data from December 2026 onward, cleaner data and clinical review are needed before any public use.

**Keywords:** air quality forecasting, CAMS, model output statistics, Kalman filter, gradient boosting, conformal prediction, early warning, Istanbul, asthma, COPD

---

## 1. Introduction

Fine particulate matter (PM2.5), coarse particles (PM10), nitrogen dioxide (NO2) and ozone (O3) are linked to respiratory and cardiovascular illness and death. In 2021 the WHO lowered its guideline levels to a daily mean of 15 µg/m³ for PM2.5, 45 µg/m³ for PM10 and 25 µg/m³ for NO2, and to 100 µg/m³ for the highest 8 hour mean of ozone (WHO, 2021). People with asthma or COPD are among those most sensitive to short episodes of high pollution, and advance warning gives them time to plan activity and keep their medicine at hand.

Short term pollution levels in a city depend strongly on meteorology. A shallow atmospheric boundary layer, a capping inversion and weak winds limit vertical and horizontal mixing and let emissions build up near the ground (Arya, 2001). Synoptic conditions such as a stagnant anticyclone favour such episodes, while frontal passages clear the air (Holton and Hakim, 2012). Chemical transport models represent these processes, but at regional resolution they smooth out local sources such as traffic.

The CAMS regional ensemble provides daily forecasts of the four pollutants over Europe, including Istanbul, as the median of several chemical transport models at 0.1° (Marécal et al., 2015). The current system has 11 members (Colette et al., 2025). At this resolution the forecasts carry systematic errors at urban stations, and post-processing with station observations has long been used to remove them. Classical methods include running mean and Kalman filter bias correction and analog ensembles (Kang et al., 2008, and Djalalova et al., 2015). Machine learning has since been applied to the same task. Ivatt and Evans (2020) used gradient boosted trees to predict the ozone bias of a global chemical transport model. Bertrand et al. (2023) corrected the CAMS regional ensemble at about 1,500 European stations with linear, random forest and gradient boosting models, reduced the RMSE by 20 to 54 % and beat persistence. Petetin et al. (2022) compared several corrections of CAMS ozone and found that the method with the best average error is not always the best at detecting exceedances. CAMS now offers forecasts optimised at observation sites, but only for stations that report to the European Environment Agency, and Türkiye is not among the covered countries. Learned global models such as Aurora (Bodnar et al., 2025) improve the gridded forecast itself, at coarser resolution and without a link to local health thresholds.

In Istanbul, PM10 variability has been linked to meteorology and emission sources (Unal et al., 2011), and the city is one of the air pollution hot spots of the East Mediterranean (Kanakidou et al., 2011). Several machine learning studies have forecast pollutant levels at Istanbul stations (Kaya and Gündüz Öğüdücü, 2020, AL-Rousan et al., 2025, and Mutlu, 2026). They work at one or a few stations. The study we could examine in detail used same-hour meteorology as input and reported no forecast baseline (AL-Rousan et al., 2025), so it does not show the skill an operational warning would have.

Short term exposure to these pollutants is associated with mortality (Orellano et al., 2020) and with emergency visits and admissions for asthma (Zheng et al., 2015). Whether warnings reduce this burden is less clear (Section 6.4).

The gap we address is therefore one of application and verification rather than of method. Istanbul has an open regional forecast and two open station networks, but no published, open system that post-processes CAMS at its stations, compares the result with the standard corrections used elsewhere, and links it to health warnings. This paper reports a first version of such a system for two pilot districts. Its specific aims are:

1. to audit the available station, reanalysis and forecast data,
2. to score persistence, raw CAMS and three standard corrections of CAMS,
3. to test whether a gradient boosting correction beats all of them one and two days ahead, including at stations not used in training,
4. to choose a forecast method per series without using the test year, to measure skill per pollutant with a test over all series, and to quantify forecast uncertainty, and
5. to draft alert levels for adults with asthma or COPD and measure how often they would be correct, with confidence intervals.

We follow a principle common in forecast verification and in machine learning for climate applications: a model is kept only if it beats simple baselines on held out data under the same conditions (Wilks, 2019, and the course notes "AI for Climate Action", Benchmarks and Evaluation).

**Problem statement.** Adults with asthma or COPD in Sultangazi and Ümraniye have no reliable forecast that warns them one to two days before high air pollution days. This paper forecasts at the monitoring stations of these districts. A district level product would need a validated spatial method, which is outside its scope.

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

Forecasts are issued daily at 10 UTC (13:00 Istanbul time). CAMS guarantees the regional forecast hours 0 to 48 of the 00 UTC run by 08 UTC and hours 49 to 72 by 10 UTC (ECMWF, 2026). An earlier version of this work issued at 08 UTC, when part of the +2 d window was not yet guaranteed. All scores in this paper use the 10 UTC issue time. Targets are Istanbul calendar days. Lead +1 d is the next day (CAMS lead hours 21 to 44 of the 00 UTC run) and lead +2 d is the day after (lead hours 45 to 68). The daily value is the mean for PM2.5, PM10 and NO2 and the highest 8 hour running mean for ozone, the metrics used in health guidelines. A day counts only if at least 18 hourly values are present. Negative values were removed. No other cleaning was applied in this version.

### 3.2 Reference forecasts

Five reference forecasts were scored. All use only data known at issue time.

- **Persistence.** The forecast for both leads is the mean of the last 24 observed hours before issue (07 to 10 UTC of the issue day included). For ozone it is the highest 8 hour mean of the previous day.
- **Raw CAMS.** The CAMS daily value at the grid cell nearest the station, with no correction.
- **CAMS bias corrected.** Raw CAMS minus its mean error over the last 30 target days already observed at issue time, with at least 10 such days.
- **CAMS Kalman filter.** Raw CAMS minus a bias estimate from a scalar Kalman filter that treats the bias as a random walk and is updated with each observed target day (Kang et al., 2008). The ratio of the random walk variance to the observation error variance was fixed at 0.06 and not tuned.
- **Linear MOS.** A linear regression of the observed value on persistence and raw CAMS, fitted per station, pollutant and lead on the training period.

A target day ends at 21 UTC, so the bias estimates for issue day d use target days up to d − 1. All forecasts are scored on exactly the same days: days where the observation and all six forecasts exist.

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

ERA5 was not used as an input. It is released about five days after real time and cannot describe tomorrow's weather. The model therefore sees meteorology only through the CAMS fields. It also does not see the recent error of CAMS, which the Kalman filter and running bias correction use.

Hyperparameters were fixed once before testing and not tuned on the test year: learning rate 0.05, 300 iterations, 15 leaves, at least 40 days per leaf, L2 regularisation 1.0 and a fixed random seed.

### 3.4 Training, calibration and test periods

| Period | Target days | Use |
|---|---|---|
| Training | 1 January 2024 to 30 September 2025 | Fit models |
| Calibration | 1 October to 30 November 2025 | Set interval width |
| Test | 1 December 2025 to 30 November 2026 | All reported scores |

Twelve stations were used for training: the five pilot stations (SIM Sultangazi, SIM Ümraniye, İBB Sultangazi 1, İBB Sultangazi 2, İBB Ümraniye 1) and seven other national network stations. The number of training stations per pollutant was 4 for PM2.5, 10 for PM10, 12 for NO2 and 7 for ozone. National network exports contain no coordinates, so their CAMS cell was taken from the nearest municipality station in the same or a neighbouring district.

To test transfer to unseen locations, the same model was also trained with all Sultangazi and Ümraniye stations held out and then scored at those stations.

The forecast service uses, for each pilot series, one of the six methods. To keep the test year independent of this choice, a second gradient boosting model was fitted on 2024 only, the linear MOS was refitted on 2024 only, and all six methods were scored on January to November 2025 (the selection period). The method with the lowest MAE in the selection period was used for that series in the test year.

### 3.5 Uncertainty

Two further gradient boosting models per pollutant and lead estimate the 10th and 90th percentiles. Their interval was widened or narrowed on the calibration months by conformalized quantile regression (Romano et al., 2019), with a target coverage of 80 %.

### 3.6 Verification

Continuous scores were MAE, bias (forecast minus observed) and Pearson correlation. The skill of a method against a reference is one minus the ratio of their MAE. Because the MAE scale differs between pollutants and stations, skill is averaged per pollutant and over all 24 series rather than raw MAE (Table 4).

For single series, the model was called clearly better than a reference when the 95 % interval of the MAE difference, from a moving block bootstrap with 7 day blocks (Künsch, 1989), lay entirely below zero, and clearly worse when it lay entirely above zero. The model was compared with the better of persistence and raw CAMS, and with the best of all five references. Because the best reference is picked with the test year, the second comparison favours the references.

To compare methods over all series at once, we used a paired block bootstrap. The statistic is the mean over series of the MAE difference divided by the persistence MAE, in skill points. Blocks of 7 days are drawn jointly for all series, so the dependence between stations and pollutants on the same day is kept (2,000 resamples). The test is reported for all series and per pollutant.

High values were scored without selecting days by the observation, which favours forecasts that warn too often (the forecaster's dilemma, Lerch et al., 2017). The threshold t is the station's 90th percentile in the training period. The threshold-weighted absolute error |max(f, t) − max(o, t)| is the threshold-weighted CRPS of a point forecast and counts only errors above t. Exceedances of t were also scored as events with probability of detection (POD), false alarm ratio (FAR) and the symmetric extremal dependence index (SEDI, Ferro and Stephenson, 2011), which does not degenerate for rare events. The model's 90th percentile was scored with the pinball loss. Alert POD and FAR carry 95 % Wilson score intervals (Jolliffe and Stephenson, 2012).

The test year was looked at while the method set was redesigned after the first review. Repeated use of one test set can inflate skill (Tashman, 2000, and Kapoor and Narayanan, 2023). The protocol is therefore frozen as of 20 December 2026, and the frozen methods will be scored on target days from 1 December 2026 onward as a prospective test.

---

## 4. Results

### 4.1 Reference forecasts

In the test year persistence had a lower MAE than raw CAMS at almost every pilot station and pollutant (Table 1). Daily pollution in Istanbul changes slowly, and persistence has no systematic bias. Raw CAMS was better at timing. For PM2.5 its correlation with observations was 0.72 to 0.82, against 0.14 to 0.57 for persistence. Its error came mainly from bias, and removing this bias gave most of the gain. The Kalman filter or running bias correction beat persistence in 8 of the 12 series at +1 d. Over both leads the Kalman filter was the best reference in 11 of 24 series, the linear MOS in 8, persistence in 4 and the running bias correction in 1. Persistence stayed best only for PM10 at İBB Sultangazi 1 and 2, the two series with doubtful data. Errors at +2 d were only slightly larger than at +1 d for the corrected forecasts.

**Table 1.** MAE (µg/m³) of the reference forecasts in the test year, December 2025 to November 2026, lead +1 d.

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

**Table 1b.** As Table 1, lead +2 d.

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

### 4.2 Model against the reference forecasts

Table 2 compares the pooled model with the better of persistence and raw CAMS and with the best of the five references for each series. The model beat persistence and raw CAMS in 18 of 24 series, clearly in 15. Against the best reference it had the lowest MAE in 6 of 24, was clearly better in 1 (NO2 at SIM Sultangazi, +1 d) and clearly worse in 9. With the pilot stations held out (Table 3) it beat persistence and raw CAMS in 14, clearly in 13, and was clearly worse than the best reference in 16. Transfer to unseen stations is weak, especially for PM10.

**Table 2.** Test year MAE (µg/m³), pooled model (trained on all 12 stations) against the reference forecasts, and the method chosen on the selection period. "Clearly" means the 95 % block bootstrap interval of the MAE difference excludes zero.

| Station | Pollutant | Lead | Better of persistence and raw CAMS | Clearly better than it | Best reference | Best reference MAE | Model MAE | Model against best reference | Method chosen on 2025 | Chosen method MAE |
|---|---|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | +1 d | persistence 4.79 | yes | linear MOS | 3.11 | 3.0 | better, not clear | linear MOS | 3.11 |
| SIM Sultangazi | PM2.5 | +2 d | persistence 6.08 | yes | linear MOS | 3.33 | 3.46 | worse, not clear | linear MOS | 3.33 |
| SIM Sultangazi | PM10 | +1 d | persistence 13.64 | yes | Kalman filter | 9.75 | 10.23 | worse, not clear | model | 10.23 |
| SIM Sultangazi | PM10 | +2 d | persistence 16.43 | yes | bias corrected | 10.62 | 11.62 | worse, not clear | Kalman filter | 10.63 |
| SIM Sultangazi | NO2 | +1 d | persistence 9.61 | yes | Kalman filter | 6.98 | 6.3 | clearly better | model | 6.3 |
| SIM Sultangazi | NO2 | +2 d | persistence 11.92 | yes | Kalman filter | 7.7 | 7.04 | better, not clear | model | 7.04 |
| SIM Sultangazi | O3 | +1 d | persistence 14.04 | yes | Kalman filter | 9.28 | 10.33 | clearly worse | Kalman filter | 9.28 |
| SIM Sultangazi | O3 | +2 d | persistence 14.13 | yes | Kalman filter | 9.52 | 11.11 | clearly worse | Kalman filter | 9.52 |
| İBB Sultangazi 1 | PM10 | +1 d | persistence 7.81 | no | persistence | 7.81 | 8.26 | worse, not clear | model | 8.26 |
| İBB Sultangazi 1 | PM10 | +2 d | persistence 9.5 | no | persistence | 9.5 | 10.06 | worse, not clear | linear MOS | 14.77 |
| İBB Sultangazi 2 | PM10 | +1 d | persistence 5.24 | no | persistence | 5.24 | 6.23 | clearly worse | persistence | 5.24 |
| İBB Sultangazi 2 | PM10 | +2 d | persistence 6.03 | no | persistence | 6.03 | 6.28 | worse, not clear | persistence | 6.03 |
| SIM Ümraniye | PM2.5 | +1 d | persistence 3.67 | yes | linear MOS | 2.27 | 2.46 | worse, not clear | linear MOS | 2.27 |
| SIM Ümraniye | PM2.5 | +2 d | persistence 4.34 | yes | linear MOS | 2.41 | 2.89 | clearly worse | linear MOS | 2.41 |
| SIM Ümraniye | PM10 | +1 d | persistence 9.78 | yes | linear MOS | 7.11 | 6.98 | better, not clear | bias corrected | 7.8 |
| SIM Ümraniye | PM10 | +2 d | persistence 11.14 | yes | linear MOS | 7.54 | 8.03 | worse, not clear | bias corrected | 7.81 |
| SIM Ümraniye | NO2 | +1 d | persistence 9.4 | no | Kalman filter | 8.67 | 8.62 | better, not clear | linear MOS | 9.1 |
| SIM Ümraniye | NO2 | +2 d | persistence 11.18 | no | Kalman filter | 9.26 | 10.26 | worse, not clear | linear MOS | 10.55 |
| İBB Ümraniye 1 | PM10 | +1 d | raw CAMS 7.76 | yes | Kalman filter | 6.33 | 6.32 | better, not clear | Kalman filter | 6.33 |
| İBB Ümraniye 1 | PM10 | +2 d | raw CAMS 7.82 | no | Kalman filter | 6.46 | 7.31 | clearly worse | Kalman filter | 6.46 |
| İBB Ümraniye 1 | NO2 | +1 d | persistence 11.02 | yes | linear MOS | 6.63 | 7.2 | clearly worse | model | 7.2 |
| İBB Ümraniye 1 | NO2 | +2 d | persistence 13.68 | yes | linear MOS | 7.46 | 8.04 | clearly worse | bias corrected | 7.7 |
| İBB Ümraniye 1 | O3 | +1 d | persistence 7.46 | no | Kalman filter | 7.41 | 9.32 | clearly worse | Kalman filter | 7.41 |
| İBB Ümraniye 1 | O3 | +2 d | persistence 7.76 | no | Kalman filter | 7.23 | 9.62 | clearly worse | Kalman filter | 7.23 |

**Table 3.** As Table 2, model trained without any pilot station.

| Station | Pollutant | Lead | Better of persistence and raw CAMS | Clearly better than it | Best reference | Best reference MAE | Model MAE | Model against best reference |
|---|---|---|---|---|---|---|---|---|
| SIM Sultangazi | PM2.5 | +1 d | persistence 4.79 | yes | linear MOS | 3.11 | 3.48 | worse, not clear |
| SIM Sultangazi | PM2.5 | +2 d | persistence 6.08 | yes | linear MOS | 3.33 | 3.74 | clearly worse |
| SIM Sultangazi | PM10 | +1 d | persistence 13.64 | no | Kalman filter | 9.75 | 14.44 | clearly worse |
| SIM Sultangazi | PM10 | +2 d | persistence 16.43 | no | bias corrected | 10.62 | 16.84 | clearly worse |
| SIM Sultangazi | NO2 | +1 d | persistence 9.61 | yes | Kalman filter | 6.98 | 7.1 | worse, not clear |
| SIM Sultangazi | NO2 | +2 d | persistence 11.92 | yes | Kalman filter | 7.7 | 7.62 | better, not clear |
| SIM Sultangazi | O3 | +1 d | persistence 14.04 | yes | Kalman filter | 9.28 | 10.71 | clearly worse |
| SIM Sultangazi | O3 | +2 d | persistence 14.13 | yes | Kalman filter | 9.52 | 11.59 | clearly worse |
| İBB Sultangazi 1 | PM10 | +1 d | persistence 7.81 | no | persistence | 7.81 | 12.26 | clearly worse |
| İBB Sultangazi 1 | PM10 | +2 d | persistence 9.5 | no | persistence | 9.5 | 13.81 | clearly worse |
| İBB Sultangazi 2 | PM10 | +1 d | persistence 5.24 | no | persistence | 5.24 | 15.04 | clearly worse |
| İBB Sultangazi 2 | PM10 | +2 d | persistence 6.03 | no | persistence | 6.03 | 17.04 | clearly worse |
| SIM Ümraniye | PM2.5 | +1 d | persistence 3.67 | yes | linear MOS | 2.27 | 2.45 | worse, not clear |
| SIM Ümraniye | PM2.5 | +2 d | persistence 4.34 | yes | linear MOS | 2.41 | 2.82 | clearly worse |
| SIM Ümraniye | PM10 | +1 d | persistence 9.78 | yes | linear MOS | 7.11 | 7.74 | worse, not clear |
| SIM Ümraniye | PM10 | +2 d | persistence 11.14 | yes | linear MOS | 7.54 | 8.62 | clearly worse |
| SIM Ümraniye | NO2 | +1 d | persistence 9.4 | no | Kalman filter | 8.67 | 10.74 | clearly worse |
| SIM Ümraniye | NO2 | +2 d | persistence 11.18 | no | Kalman filter | 9.26 | 12.38 | clearly worse |
| İBB Ümraniye 1 | PM10 | +1 d | raw CAMS 7.76 | yes | Kalman filter | 6.33 | 6.54 | worse, not clear |
| İBB Ümraniye 1 | PM10 | +2 d | raw CAMS 7.82 | no | Kalman filter | 6.46 | 7.16 | clearly worse |
| İBB Ümraniye 1 | NO2 | +1 d | persistence 11.02 | yes | linear MOS | 6.63 | 6.92 | worse, not clear |
| İBB Ümraniye 1 | NO2 | +2 d | persistence 13.68 | yes | linear MOS | 7.46 | 7.45 | better, not clear |
| İBB Ümraniye 1 | O3 | +1 d | persistence 7.46 | no | Kalman filter | 7.41 | 9.03 | clearly worse |
| İBB Ümraniye 1 | O3 | +2 d | persistence 7.76 | no | Kalman filter | 7.23 | 8.4 | clearly worse |

### 4.3 Skill by pollutant

Averaged over the 24 series, the method chosen per series had a skill of 20.9 % against persistence and 9.6 % against the Kalman filter, and the model alone 18.1 % and 6.3 % (Table 4). Over all series both gains against the Kalman filter were clear in the paired bootstrap (Table 4c). Per pollutant the picture is narrower (Tables 4b and 4c). For PM2.5 the chosen method gained 47.6 skill points over the Kalman filter, and for PM10 12.0 points, both clear. For NO2 neither the model nor the chosen method differed clearly from the Kalman filter. For ozone the model was clearly worse than the Kalman filter (−18.7 points), and the chosen method used the Kalman filter at all four ozone series. The Kalman filter itself was clearly better than persistence for NO2 and ozone, but not for PM10 or PM2.5. In short, the CAMS bias correction does the work for gases, and the statistical models add value only for particulate matter. For PM2.5 the linear MOS was clearly better than the gradient boosting model (4.0 points, Table 4c), so the PM2.5 gain is a linear regression result. The gradient boosting model adds value over the Kalman filter only for PM10.

**Table 4.** Overall skill, pooled run, 24 pilot series.

| Method | Mean skill vs persistence (%) | Mean skill vs Kalman filter (%) | Mean MAE, 24 series (µg/m³) |
|---|---|---|---|
| selected method | 20.9 | 9.6 | 7.33 |
| model | 18.1 | 6.3 | 7.54 |
| Kalman filter | 8.0 | 0.0 | 7.9 |
| linear MOS | 1.0 | -10.4 | 8.93 |
| bias corrected | 0.0 | -8.5 | 8.66 |
| persistence | 0.0 | -19.1 | 9.42 |
| raw CAMS | -147.0 | -164.4 | 21.61 |

**Table 4b.** Mean skill against the Kalman filter by pollutant and lead (%).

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

**Table 4c.** Paired 7 day block bootstrap of skill differences, in points of skill against persistence. "Clear" means the 95 % interval excludes zero.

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

### 4.4 Choice of method per series

On the selection period the Kalman filter was chosen for 7 series, the linear MOS for 7, the model for 5, the running bias correction for 3 and persistence for 2. In the test year this choice beat persistence and raw CAMS in 20 of 24 series, matched or beat the test year's best reference in 14 of 24, and gave the highest mean skill of all methods (Table 4). It was also clearly better than the model alone over all series (2.8 skill points, 95 % interval 0.5 to 5.0). One choice failed: for PM10 at İBB Sultangazi 1 at +2 d the linear MOS was chosen (MAE 14.77 against 9.50 for persistence), most likely because of the instrument problem in early 2026.

### 4.5 Seasons

The model had the lowest mean MAE in December to February (8.35 µg/m³, Kalman filter 9.64), and the chosen method in March to May (7.21, Kalman filter 8.22) and June to August (5.81, Kalman filter 5.98). The Kalman filter was lowest in September to November (7.80, chosen method 7.98) (Table 5a).

**Table 5a.** Mean MAE by season (µg/m³), 24 pilot series.

| Season | selected method | model | Kalman filter | linear MOS | persistence |
|---|---|---|---|---|---|
| Dec to Feb | 8.39 | 8.35 | 9.64 | 10.86 | 10.63 |
| Jun to Aug | 5.81 | 6.19 | 5.98 | 7.43 | 7.16 |
| Mar to May | 7.21 | 7.36 | 8.22 | 8.85 | 9.06 |
| Sep to Nov | 7.98 | 8.33 | 7.8 | 8.65 | 10.96 |

### 4.6 High values

No method was good at the highest values (Table 5b). With 442 values above the training 90th percentile in the 24 series, the threshold-weighted error at +1 d was lowest for the linear MOS (0.94), the model (0.98) and the chosen method (1.02), ahead of persistence (1.20) and the Kalman filter (1.31). The event scores order the methods differently. The Kalman filter detected the most exceedances (POD 0.62, FAR 0.40, SEDI 0.64), while the chosen method detected 0.53 with fewer false alarms (FAR 0.35), and the model 0.49. Methods that are smoother and closer to the median have lower threshold-weighted error but miss more events. This agrees with Petetin et al. (2022) for CAMS ozone. Raw CAMS detected only 14 % of exceedances. The model's 90th percentile had a mean pinball loss of 1.86 at +1 d and 2.16 at +2 d.

**Table 5b.** High values above the station's training 90th percentile, test year, 24 series summed. twAE is the threshold-weighted absolute error (µg/m³ averaged over all days). SEDI is averaged over series.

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

### 4.7 Prediction intervals

Mean empirical coverage of the model's 80 % intervals in the test year was 86 % for PM2.5, 84 % for NO2, 81 % for ozone and 80 % for PM10. Coverage was lowest for PM10 at İBB Sultangazi 1 (69 % to 72 %) and SIM Sultangazi (72 % at +1 d). The calibration months contain fewer high PM10 days than winter, so PM10 intervals were too narrow in winter. Mean interval widths were about 11 µg/m³ for PM2.5, 28 for PM10, 27 for NO2 and 34 for ozone. The reference methods have no intervals yet.

### 4.8 Event skill at the WHO guideline levels

At the WHO 2021 guideline levels events occur on most days (281 of 354 days for PM2.5 at SIM Sultangazi), so these scores say little about warnings for rare high days. For that series the CSI was 0.70 for persistence, 0.71 for the Kalman filter, 0.80 for the model and 0.83 for the linear MOS. Ozone exceedances were too rare to score.

### 4.9 Exploratory methods scored beside the frozen protocol

After the protocol was frozen, five further methods were scored on the same test year days (`pipeline/package_e.py`, `docs/11-package-e.md`). Because the test year had already been seen, these results are exploratory and do not change the frozen forecast. A rolling linear MOS refitted each month on the last 365 observed days, an equal weight combination of the four corrections, and three versions of the gradient boosting model with the recent CAMS error (Kalman filter and 30 day running estimates) and the network as extra inputs: one as before, one with days above the training 90th percentile weighted three times, and one trained on hourly data cleaned of stuck values, zero runs and hours with PM2.5 above PM10.

Adding the recent CAMS error improved the model clearly (2.9 skill points over all series, 95 % interval 1.2 to 4.4). The new model was clearly better than the Kalman filter for NO2 (4.1 points, 0.1 to 8.2), which the frozen model was not, and it matched the method chosen per series overall (0.0 points, −2.7 to 2.7). It remained clearly worse than the Kalman filter for ozone. The equal weight combination had the lowest mean MAE of all methods (7.08 µg/m³, against 7.32 for the chosen method) and the lowest MAE in 8 of 24 series, but was not clearly better than the chosen method overall and was clearly worse for PM2.5, where the linear MOS dominates. Refitting the linear MOS each month gained 14.6 points over the static fit, mostly for ozone and PM10, which is consistent with slow drift in the CAMS error. Weighting high days raised the detection of values above the 90th percentile at +1 d from 0.49 to 0.60, close to the Kalman filter (0.61), at the cost of more false alarms and 4.0 points of average skill. Cleaning removed under 2.5 % of hours at the pilot and most training stations (9.4 % of PM2.5 hours at Arnavutköy) and changed the skill by 0.2 points.

Tracking the interval offset online with each observed day (an adaptive conformal method) brought the 80 % intervals to 79 to 80 % coverage for every pollutant, raised winter PM10 coverage from 73 % to 82 %, and gave the Kalman filter an interval with 79 to 80 % coverage. For the alerts, lowering the NO2 level 2 threshold from 60 to 50 µg/m³ roughly doubled the event days (30 in Sultangazi and 123 in Ümraniye) and raised the share caught by the chosen method to 0.47 and 0.44. These methods will be scored beside the frozen ones in the prospective test.

---

## 5. Draft alert rules

> **Draft, pending clinical review.** The levels and messages below were derived from published guidance only. No clinician has reviewed them.

### 5.1 Target group and sources

The first target group is adults with asthma or COPD who live or work in the two pilot districts. Levels combine the WHO 2021 guideline levels (WHO, 2021) with the European Air Quality Index bands of the European Environment Agency, which were revised in 2024 to follow the WHO guidelines (EEA, 2024).

### 5.2 Levels

Each pollutant receives a level from its forecast daily value. The worst pollutant sets the level of the day, and a district takes the highest level among its stations.

**Table 6.** Draft alert levels (µg/m³, daily mean, ozone as highest 8 hour mean).

| Level | Name | PM2.5 | PM10 | NO2 | O3 |
|---|---|---|---|---|---|
| 0 | Low | up to 15 | up to 45 | up to 25 | up to 100 |
| 1 | Moderate | above 15 | above 45 | above 25 | above 100 |
| 2 | High | above 50 | above 120 | above 60 | above 120 |
| 3 | Very high | above 90 | above 195 | above 100 | above 160 |

The European index applies these bands to hourly values. Applying them to daily values makes the levels less strict than the index. Whether daily or hourly values are more suitable for this group is an open clinical question.

Level 1 is shown in the app but does not trigger a push notification, because it occurred on about nine of ten days in the test year. Level 2 triggers a push the day before, and level 3 two days before and again the day before. Messages point users to their own action plan and to emergency help, and never advise changing medicine.

### 5.3 Test year frequency and verification

Forecasts came from the method chosen per series on the selection period. In the test year the observed share of level 2 or higher days was 4 % in Sultangazi (14 days) and 15 % in Ümraniye (56 days at level 2 and 1 at level 3). Almost all were NO2 days with a daily mean above 60 µg/m³, clustered in autumn and winter. The forecasts gave level 2 less often than it occurred (2 % and 8 % of days at +1 d), because every method underestimates high days.

**Table 7.** Verification of the level 2 or higher push alert, test year, lead +1 d. A district takes the highest level among its stations. Brackets give 95 % Wilson intervals. The upper bound rule uses the model's 80 % interval where the model is the chosen method, and the median elsewhere.

| District | Forecast | Rule | Event days | Hits | Misses | False alarms | POD (95 % interval) | FAR (95 % interval) | SEDI |
|---|---|---|---|---|---|---|---|---|---|
| Sultangazi | CAMS Kalman filter everywhere | median forecast | 14 | 7 | 7 | 7 | 0.5 (0.27 to 0.73) | 0.5 (0.27 to 0.73) | 0.73 |
| Sultangazi | model everywhere | median forecast | 14 | 3 | 11 | 3 | 0.21 (0.08 to 0.48) | 0.5 (0.19 to 0.81) | 0.53 |
| Sultangazi | persistence everywhere | median forecast | 14 | 4 | 10 | 6 | 0.29 (0.12 to 0.55) | 0.6 (0.31 to 0.83) | 0.55 |
| Sultangazi | selected method | median forecast | 14 | 3 | 11 | 3 | 0.21 (0.08 to 0.48) | 0.5 (0.19 to 0.81) | 0.53 |
| Sultangazi | selected method | upper 80 % bound | 14 | 11 | 3 | 38 | 0.79 (0.52 to 0.92) | 0.78 (0.64 to 0.87) | 0.83 |
| Ümraniye | CAMS Kalman filter everywhere | median forecast | 57 | 27 | 30 | 21 | 0.47 (0.35 to 0.6) | 0.44 (0.31 to 0.58) | 0.6 |
| Ümraniye | model everywhere | median forecast | 57 | 17 | 40 | 8 | 0.3 (0.2 to 0.43) | 0.32 (0.17 to 0.52) | 0.53 |
| Ümraniye | persistence everywhere | median forecast | 57 | 31 | 26 | 27 | 0.54 (0.42 to 0.67) | 0.47 (0.34 to 0.59) | 0.64 |
| Ümraniye | selected method | median forecast | 57 | 20 | 37 | 8 | 0.35 (0.24 to 0.48) | 0.29 (0.15 to 0.47) | 0.58 |
| Ümraniye | selected method | upper 80 % bound | 57 | 30 | 27 | 39 | 0.53 (0.4 to 0.65) | 0.56 (0.45 to 0.68) | 0.57 |

Warning on the median of the chosen method keeps false alarms low but misses most high days: 11 of 14 in Sultangazi and 37 of 57 in Ümraniye. The Kalman filter everywhere caught 7 of 14 and 27 of 57, and persistence 4 and 31, both with more false alarms. Warning on the upper bound catches 11 of 14 in Sultangazi, but most warnings are then false. The Kalman result was found on the test year and is not used to change the frozen rule. It will be scored beside the chosen method in the prospective test. With 14 events in Sultangazi the intervals are wide, so these results show the trade-off but cannot rank the methods reliably. The balance between misses and false alarms is a clinical and ethical decision, and we leave it to clinical review. The demo version uses the median for push alerts and shows the upper bound in the app as "possible high".

---

## 6. Discussion

### 6.1 What the results show

CAMS carries information about the weather and transport that drive day to day changes, which persistence lacks. Station observations carry information about local emissions and local chemistry that a 10 km grid lacks. The size of the CAMS biases (NO2 and PM10 too low, ozone too high) is consistent with grid dilution of traffic emissions and with ozone titration by nitric oxide near roads. Because these biases change slowly, a running mean or Kalman filter estimate of the recent CAMS error removes most of them. This explains why the Kalman filter, which needs no training data, is such a strong reference.

The statistical models add value beyond this only for particulate matter. For PM2.5 the linear MOS and the model both gained more than 40 skill points over the Kalman filter, for PM10 about 12, and for NO2 and ozone nothing. For gases the CAMS bias is the main error and the Kalman filter removes it. For particles the relation between CAMS and the observations is strong but not a simple offset, and a regression captures it. For PM2.5, CAMS has a high correlation with the observations (0.79 one day ahead) but too large a day to day range, so a regression slope fixes it and an additive correction cannot. A ratio (log scale) Kalman filter, scored beside the frozen methods, did not fix it either: it was 20.9 skill points worse than the additive filter for PM2.5 and worse still for NO2 and PM10, because multiplying a weakly correlated CAMS forecast also multiplies its errors (`docs/09-third-review-checks.md`). For PM10 a linear regression is not enough, and here the gradient boosting model was clearly better than both the linear MOS and the Kalman filter. Three reasons for the modest result of the gradient boosting model are likely. First, the model does not see the recent CAMS error that the Kalman filter uses. An exploratory run on the selection period only, never the test year, added the Kalman filter bias estimate as an input and increased the number of series where the model beat the best reference. Second, the absolute error loss targets the median, which pulls forecasts towards typical days and lowers the detection of exceedances. Third, the training data cover only 21 months at 12 stations, far less than the roughly 1,500 European stations used by Bertrand et al. (2023).

The pooled design without station identifiers is a deliberate choice for a city where most districts have no PM2.5 monitor. Against the stronger references, however, transfer to unseen stations is weak. PM10 depends more on local sources such as construction, road dust and resuspension, which a pooled model cannot learn without local data.

### 6.2 Uncertainty and robustness

1. **Test year reuse.** The test year was looked at while the method set was redesigned. The protocol is now frozen, and only the prospective test from December 2026 onward is free of this.
2. **One test year.** All scores come from a single year. Interannual variation in meteorology and emissions may change them.
3. **Few high days.** There were only 14 level 2 days in Sultangazi, and the 95 % interval of the POD runs from 0.08 to 0.48.
4. **Selection on 11 months.** The method per series was chosen on January to November 2025 with a model fitted on 2024 only. A choice on a short period can fail, as it did for PM10 at İBB Sultangazi 1.
5. **Best reference picked on the test year.** The comparison with the best reference per series favours the references. The mean skill and the paired test over all series (Tables 4 and 4c) avoid this.
6. **Uncleaned data.** Stuck sensors, zero runs and the flagged 2026 periods remain in both training and test data.
7. **Location approximation.** National network stations use the CAMS cell of a nearby municipality station.
8. **Interval calibration.** The intervals were calibrated on two autumn months, are too narrow for PM10 in winter, and exist only for the model.

### 6.3 Related work and originality

Our methods are not new. Running mean and Kalman filter corrections of air quality forecasts are long established (Delle Monache et al., 2006, Kang et al., 2008, and Djalalova et al., 2015), gradient boosting corrections of chemical transport models have been shown globally (Ivatt and Evans, 2020) and for the CAMS regional ensemble in Europe (Bertrand et al., 2023). The CAMS station product itself is a statistical post-processing of the ensemble (Colette et al., 2025). Statistical corrections of CAMS with calibrated uncertainty have been shown in Italy (Casciaro et al., 2022, preprint, and Riccio and Chianese, 2024). Probabilistic post-processing of ensembles by ensemble model output statistics (Gneiting et al., 2005) and forecast combination (Wang et al., 2023) are standard, and we have not yet applied them. The trade-off between average error and exceedance detection is known (Petetin et al., 2022). Global learned models such as Aurora (Bodnar et al., 2025) improve the gridded forecast at coarser resolution. Earlier Istanbul studies forecast pollutant levels with machine learning at single sites or explained them with interpretable models (Kaya and Gündüz Öğüdücü, 2020, AL-Rousan et al., 2025, Birinci et al., 2026, and Mutlu, 2026), without operational issue times or CAMS references.

The contribution of this work lies elsewhere. To our knowledge it is the first open and reproducible post-processing of CAMS at Istanbul stations, a region outside the CAMS station product. It joins the national and municipal networks after a documented audit that explains where forecasting fails. It scores a machine learning model against the standard corrections at an issue time when all inputs are guaranteed, chooses the method per series without the test year, tests skill per pollutant over all series, scores high values without the forecaster's dilemma, and freezes the protocol for a prospective test. It also links the forecast to draft alert levels for a defined risk group. The Ministry of Environment, Urbanisation and Climate Change runs a WRF and CMAQ modelling system, but we found no public, verified station forecast from it.

### 6.4 Health communication

Evidence on whether air quality alerts improve health is mixed. In Toronto, alerts were followed by about 25 % fewer asthma emergency visits but showed no clear effect on other cardiovascular or respiratory outcomes (Chen et al., 2018). In Wales, people at high risk who received personal alerts had more emergency attendances and respiratory admissions than a comparison group (Lyons et al., 2016). A Cochrane review of personal interventions for people with long-term respiratory conditions rated the evidence on alerts as very low certainty and found no trial that measured exacerbations or quality of life (Janjua et al., 2021). Alerts do change behaviour: smog alerts in Los Angeles reduced outdoor activity (Neidell, 2009). For this reason the alert rules are framed as drafts, every message carries a "Draft, pending clinical review" label, and nine specific questions are prepared for clinical reviewers, including daily versus hourly thresholds, push levels and the acceptable rate of false alarms. The system is not a medical device. Any future use with patients should include an evaluation of behaviour and health care use, not only of forecast skill.

---

## 7. Limitations

- Only 5 of 13 national network stations in Istanbul measure PM2.5, and the municipality network measures none. PM2.5 results rest on 4 training stations.
- Only 12 of the available stations were used. The remaining municipality stations were not included in this version.
- No weather forecast input was used. Boundary layer height, wind and stability, which theory identifies as key drivers, enter only through CAMS.
- The model does not yet use the recent CAMS error as an input, and it is fitted for the median, not for high days.
- Only the CAMS ensemble median was used. The individual ensemble members, which would allow a probabilistic correction, were not.
- Forecasts are at station locations. District levels take the highest station level and are not a validated spatial product.
- The test year was used during the redesign of the method set. Only the prospective test will give an unbiased estimate.
- The CAMS European system was upgraded on 13 November 2024 (inside the training period) and on 13 November 2025 (new emissions and model changes, 18 days before the test year and inside the calibration months). The linear MOS, the gradient boosting model and the interval widths were fitted on older versions and are not refitted. A check of the static 2024 fits by month found no sharp break at either date, but in the winter after the 2025 upgrade the static methods kept 1 to 2 µg/m³ less of their advantage over the Kalman filter than in the winter before (`docs/09-third-review-checks.md`). Season and upgrade fall on the same date, so the cause cannot be separated.
- The CAMS archive restricts the comparison to about three years, and the model period does not include a full repeat of rare episode types.
- The alert rules have not been reviewed by clinicians or tested with patients, and have not been compared with the national air quality index bands.

---

## 8. Conclusions and next steps

The draft warning, as it stands, misses most high pollution days: one day ahead it caught 3 of 14 in Sultangazi and 20 of 57 in Ümraniye. Correcting the CAMS regional forecast with recent station observations removes most of its large bias at Istanbul stations, and a simple Kalman filter bias correction does most of this work. Statistical post-processing adds clear value beyond the Kalman filter only for particulate matter, by about 48 skill points for PM2.5 and 12 for PM10. For PM2.5 a linear regression is enough, and gradient boosting adds value only for PM10. For NO2 and ozone neither adds anything. Choosing the method per series on an earlier period, without the test year, gave the highest mean skill. Data quality limits forecast quality: the worst series are those the audit flagged. All results are for monitoring stations, not for districts.

The protocol is frozen as of 20 December 2026 (`docs/08-frozen-protocol.md`). The frozen methods will be scored on target days from 1 December 2026, first after 28 February 2027 and in full after 30 November 2027. Exploratory methods scored after the freeze (Section 4.9) suggest that the recent CAMS error as a model input, a combination of the corrections, a monthly refitted MOS and online interval tracking are the most promising, and they will be scored beside the frozen methods. Ensemble model output statistics on the CAMS ensemble members and weather forecast inputs remain to be tested. Clinical review of the alert levels and messages is needed before any use with patients.

---

## Data and code availability

All code is in the project repository: data download and audit scripts, reference forecasts (`pipeline/baselines.py`, `pipeline/reference_forecasts.py`), model training, method selection and verification (`pipeline/train_model.py`, `pipeline/verification.py`), alert rules (`pipeline/alert_rules.py`) and the result tables (`pipeline/make_tables.py`, `docs/tables.md`). Score tables are in `data/processed/baselines/`, `data/processed/model/` and `data/processed/alerts/`. CAMS and ERA5 data are available from the Copernicus Atmosphere and Climate Data Stores under the Copernicus licence. Station data are available from the national monitoring network download page and the Istanbul Metropolitan Municipality open data portal. [Repository link to be added.]

## Author contributions

[To be added.]

## Competing interests

[To be added.]

## Acknowledgements

This work contains modified Copernicus Atmosphere Monitoring Service and Copernicus Climate Change Service information. Neither the European Commission nor ECMWF is responsible for any use of this information. [Further acknowledgements to be added.]

---

## References

AL-Rousan, N., Al-Najjar, H. and Elhaty, I. A. (2025). Machine learning framework for forecasting air pollution: Evaluating seasonal and climatic influences in Istanbul, Turkey. *PLOS ONE*. https://doi.org/10.1371/journal.pone.0330716

Arya, S. P. (2001). *Introduction to Micrometeorology*, 2nd ed. Academic Press, San Diego.

Bertrand, J.-M., Meleux, F., Ung, A., Descombes, G. and Colette, A. (2023). Technical note: Improving the European air quality forecast of the Copernicus Atmosphere Monitoring Service using machine learning techniques. *Atmospheric Chemistry and Physics*, 23, 5317 to 5333. https://doi.org/10.5194/acp-23-5317-2023

Birinci, E., Ekmekcioğlu, Ö., Ozdemir, H., et al. (2026). Interpretable machine learning framework for air quality prediction in Istanbul using Shapley additive explanations (SHAP). *Stochastic Environmental Research and Risk Assessment*, 40, 37. https://doi.org/10.1007/s00477-026-03168-4

Bodnar, C., Bruinsma, W. P., Lucic, A., et al. (2025). A foundation model for the Earth system. *Nature*, 641, 1180 to 1187. https://doi.org/10.1038/s41586-025-09005-y

Casciaro, G., Cavaiola, M. and Mazzino, A. (2022). Calibrating the CAMS European multi-model air quality forecasts for regional air pollution monitoring. Preprint, arXiv:2201.13355. https://arxiv.org/abs/2201.13355

Chen, H., Li, Q., Kaufman, J. S., Wang, J., Copes, R., Su, Y. and Benmarhnia, T. (2018). Effect of air quality alerts on human health: a regression discontinuity analysis in Toronto, Canada. *The Lancet Planetary Health*, 2(1), e19 to e26. https://doi.org/10.1016/S2542-5196(17)30185-7

Colette, A., et al. (2025). Copernicus Atmosphere Monitoring Service, Regional Air Quality Production System v1.0. *Geoscientific Model Development*, 18, 6835 to 6883. https://doi.org/10.5194/gmd-18-6835-2025

Delle Monache, L., Nipen, T., Deng, X., Zhou, Y. and Stull, R. (2006). Ozone ensemble forecasts: 2. A Kalman filter predictor bias correction. *Journal of Geophysical Research*, 111, D05308. https://doi.org/10.1029/2005JD006311

Djalalova, I., Delle Monache, L. and Wilczak, J. (2015). PM2.5 analog forecast and Kalman filter post-processing for the Community Multiscale Air Quality (CMAQ) model. *Atmospheric Environment*. https://doi.org/10.1016/j.atmosenv.2015.02.021

ECMWF (2026). CAMS Regional: European air quality analysis and forecast data documentation (availability schedule). https://confluence.ecmwf.int/spaces/CKB/pages/202173092/CAMS+Regional+European+air+quality+analysis+and+forecast+data+documentation

ECMWF (2024). Upgrade (U9) to the CAMS European air quality products, implemented 13 November 2024. https://forum.ecmwf.int/t/upgrade-u9-to-the-cams-european-air-quality-products/8219

ECMWF (2025). Upgrade (U10) to the CAMS European air quality products, implemented 13 November 2025. https://forum.ecmwf.int/t/upgrade-u10-to-the-cams-european-air-quality-products/14390

European Environment Agency (2024). European Air Quality Index. https://airindex.eea.europa.eu/AQI

Ferro, C. A. T. and Stephenson, D. B. (2011). Extremal dependence indices: improved verification measures for deterministic forecasts of rare binary events. *Weather and Forecasting*, 26, 699 to 713. https://ore.exeter.ac.uk/repository/handle/10871/8521

Gneiting, T., Raftery, A. E., Westveld, A. H. and Goldman, T. (2005). Calibrated probabilistic forecasting using ensemble model output statistics and minimum CRPS estimation. *Monthly Weather Review*, 133, 1098 to 1118. https://sites.stat.washington.edu/raftery/Research/PDF/gneiting2005.pdf

Hersbach, H., Bell, B., Berrisford, P., Hirahara, S., Horányi, A., Muñoz-Sabater, J., et al. (2020). The ERA5 global reanalysis. *Quarterly Journal of the Royal Meteorological Society*, 146(730), 1999 to 2049. https://doi.org/10.1002/qj.3803

Holton, J. R. and Hakim, G. J. (2012). *An Introduction to Dynamic Meteorology*, 5th ed. Academic Press, Oxford.

Ivatt, P. D. and Evans, M. J. (2020). Improving the prediction of an atmospheric chemistry transport model using gradient-boosted regression trees. *Atmospheric Chemistry and Physics*, 20, 8063 to 8082. https://doi.org/10.5194/acp-20-8063-2020

Janjua, S., Powell, P., Atkinson, R., Stovold, E. and Fortescue, R. (2021). Individual-level interventions to reduce personal exposure to outdoor air pollution and their effects on people with long-term respiratory conditions. *Cochrane Database of Systematic Reviews*. https://doi.org/10.1002/14651858.CD013441.pub2

Jolliffe, I. T. and Stephenson, D. B. (eds.) (2012). *Forecast Verification: A Practitioner's Guide in Atmospheric Science*, 2nd ed. Wiley, Chichester.

Kanakidou, M., Mihalopoulos, N., Kindap, T., et al. (2011). Megacities as hot spots of air pollution in the East Mediterranean. *Atmospheric Environment*, 45, 1223 to 1235. https://doi.org/10.1016/j.atmosenv.2010.11.048

Kang, D., Mathur, R., Rao, S. T. and Yu, S. (2008). Bias adjustment techniques for improving ozone air quality forecasts. *Journal of Geophysical Research: Atmospheres*, 113. https://doi.org/10.1029/2008JD010151

Kapoor, S. and Narayanan, A. (2023). Leakage and the reproducibility crisis in machine-learning-based science. *Patterns*, 4(9). https://pmc.ncbi.nlm.nih.gov/articles/PMC10499856

Kaya, K. and Gündüz Öğüdücü, Ş. (2020). Deep flexible sequential (DFS) model for air pollution forecasting. *Scientific Reports*, 10. https://doi.org/10.1038/s41598-020-60102-6

Künsch, H. R. (1989). The jackknife and the bootstrap for general stationary observations. *The Annals of Statistics*, 17(3), 1217 to 1241. https://doi.org/10.1214/aos/1176347265

Lerch, S., Thorarinsdottir, T. L., Ravazzolo, F. and Gneiting, T. (2017). Forecaster's dilemma: extreme events and forecast evaluation. *Statistical Science*, 32(1), 106 to 127. https://doi.org/10.1214/16-STS588

Lyons, R. A., Rodgers, S. E., Thomas, S., et al. (2016). Effects of an air pollution personal alert system on health service usage in a high-risk general population: a quasi-experimental study using linked data. *Journal of Epidemiology and Community Health*. https://doi.org/10.1136/jech-2016-207222

Marécal, V., Peuch, V.-H., Andersson, C., et al. (2015). A regional air quality forecasting system over Europe: the MACC-II daily ensemble production. *Geoscientific Model Development*, 8, 2777 to 2813. https://doi.org/10.5194/gmd-8-2777-2015

Mutlu, A. (2026). Machine learning-based approaches to forecast PM in the Istanbul metropolitan area. *Journal of Ambient Intelligence and Smart Environments*, 18(2), 214 to 233. https://doi.org/10.1177/18761364261422912

Neidell, M. (2009). Information, avoidance behavior, and health: the effect of ozone on asthma hospitalizations. *Journal of Human Resources*, 44(2), 450 to 478. https://doi.org/10.3368/jhr.44.2.450

Orellano, P., Reynoso, J., Quaranta, N., Bardach, A. and Ciapponi, A. (2020). Short-term exposure to particulate matter (PM10 and PM2.5), nitrogen dioxide (NO2), and ozone (O3) and all-cause and cause-specific mortality: systematic review and meta-analysis. *Environment International*, 142, 105876. https://doi.org/10.1016/j.envint.2020.105876

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. *Journal of Machine Learning Research*, 12, 2825 to 2830.

Petetin, H., Bowdalo, D., Bretonnière, P.-A., et al. (2022). Model output statistics (MOS) applied to Copernicus Atmospheric Monitoring Service (CAMS) O3 forecasts: trade-offs between continuous and categorical skill scores. *Atmospheric Chemistry and Physics*, 22, 11603. https://doi.org/10.5194/acp-22-11603-2022

Riccio, A. and Chianese, E. (2024). Technical note: Accurate, reliable, and high-resolution air quality predictions by improving the Copernicus Atmosphere Monitoring Service using a novel statistical post-processing method. *Atmospheric Chemistry and Physics*, 24, 1673 to 1689. https://doi.org/10.5194/acp-24-1673-2024

Romano, Y., Patterson, E. and Candès, E. (2019). Conformalized quantile regression. *Advances in Neural Information Processing Systems*, 32.

Tashman, L. J. (2000). Out-of-sample tests of forecasting accuracy: an analysis and review. *International Journal of Forecasting*, 16(4), 437 to 450. https://ideas.repec.org/a/eee/intfor/v16y2000i4p437-450.html

Unal, Y. S., Toros, H., Deniz, A. and Incecik, S. (2011). Influence of meteorological factors and emission sources on spatial and temporal variations of PM10 concentrations in Istanbul metropolitan area. *Atmospheric Environment*, 45(31), 5504 to 5513. https://doi.org/10.1016/j.atmosenv.2011.06.039

Wang, X., Hyndman, R. J., Li, F. and Kang, Y. (2023). Forecast combinations: an over 50-year review. *International Journal of Forecasting*, 39(4), 1518 to 1547. https://econpapers.repec.org/RePEc:eee:intfor:v:39:y:2023:i:4:p:1518-1547

Wilks, D. S. (2019). *Statistical Methods in the Atmospheric Sciences*, 4th ed. Elsevier, Amsterdam.

World Health Organization (2021). *WHO global air quality guidelines: particulate matter (PM2.5 and PM10), ozone, nitrogen dioxide, sulfur dioxide and carbon monoxide*. World Health Organization, Geneva.

Zheng, X., Ding, H., Jiang, L., et al. (2015). Association between air pollutants and asthma emergency room visits and hospital admissions in time series studies: a systematic review and meta-analysis. *PLOS ONE*, 10(9), e0138146. https://doi.org/10.1371/journal.pone.0138146

**Course notes cited by title only:** "AI for Climate Action" (MIT 6.S891, Spring 2026), lecture "Benchmarks and Evaluation". "MTO 311E" course notes on homogeneity and trend analysis. "MTO 426E Micrometeorology" lecture notes.

**Data sources:** CAMS European air quality forecasts (Atmosphere Data Store). ERA5 hourly data on single levels (Climate Data Store). National Air Quality Monitoring Network station data download (sim.csb.gov.tr). Istanbul Metropolitan Municipality open data portal (data.ibb.gov.tr).
