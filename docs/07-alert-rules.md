# Step 7. Alert levels and health messages

> **DRAFT, PENDING CLINICAL REVIEW.** These rules and messages are based only on published guidance. No clinician has checked them yet. They must not be used to advise patients. Every screen, message and demo that shows them must carry the label "Draft, pending clinical review".

Status: first draft, 19 December 2026, re-scored the same day with the forecast choice made without the test year, and re-run on 20 December 2026 with the 10 UTC issue time and SEDI added. Script: `pipeline/alert_rules.py`. Numbers come from `data/processed/alerts/` after running it.

## 1. Who the alerts are for

Adults with asthma or COPD who live or work in the pilot districts, Sultangazi and Ümraniye. Children, pregnancy, heart disease and other groups are out of scope for this first version.

## 2. Sources

- WHO global air quality guidelines (2021). Guideline levels for 24 hour means: PM2.5 15, PM10 45, NO2 25 µg/m³. Ozone: 100 µg/m³ as 8 hour mean.
- European Air Quality Index, European Environment Agency (bands revised in 2024 to follow the WHO 2021 guidelines). Six bands from "good" to "extremely poor", with health advice for the general population and for sensitive groups. https://airindex.eea.europa.eu/AQI
- Petetin, H. et al. (2022). Model output statistics (MOS) applied to Copernicus Atmospheric Monitoring Service (CAMS) O3 forecasts: trade-offs between continuous and categorical skill scores. Atmospheric Chemistry and Physics, 22, 11603. https://doi.org/10.5194/acp-22-11603-2022

The European index starts its "moderate" band just above the WHO guideline level for each pollutant. This makes the two sources fit together.

## 3. Alert levels

The forecast gives a daily value per pollutant (mean for PM2.5, PM10 and NO2, highest 8 hour mean for ozone). Each pollutant gets a level. The worst pollutant sets the level of the day. A district takes the highest level of its stations.

| Level | Name | European index band | PM2.5 | PM10 | NO2 | O3 (8 h) |
|---|---|---|---|---|---|---|
| 0 | Low | good, fair | up to 15 | up to 45 | up to 25 | up to 100 |
| 1 | Moderate | moderate | above 15 | above 45 | above 25 | above 100 |
| 2 | High | poor | above 50 | above 120 | above 60 | above 120 |
| 3 | Very high | very poor, extremely poor | above 90 | above 195 | above 100 | above 160 |

All values in µg/m³. The European index applies these bands to hourly values. We apply them to daily values, which are lower than the hourly peaks of the same day, so our levels are less strict than the index. This choice is the first question for the clinician (section 8).

## 4. Draft messages for adults with asthma or COPD

The first sentence of each message follows the European index advice for sensitive groups. The other sentences are general self care points that a clinician must confirm.

| Level | Draft message |
|---|---|
| 0 Low | Air quality is expected to be good. Enjoy your usual activities. |
| 1 Moderate | Air pollution is expected to be above the WHO guideline level. If you notice symptoms, consider cutting down on hard exercise outdoors. Keep following your usual treatment plan. |
| 2 High | Air pollution is expected to be high. Consider cutting down on physical activity, especially outdoors, if you notice symptoms. Plan outdoor tasks for times and places with less traffic. Keep your reliever medicine with you and follow the action plan from your doctor or nurse. |
| 3 Very high | Air pollution is expected to be very high. Cut down on physical activity outdoors. Stay away from busy roads where you can. Keep your reliever medicine with you and follow your action plan. |

Every level 2 and 3 message also ends with: "If your breathing gets much worse, or your reliever does not help, get medical help at once (call 112)."

Each message names the pollutant that sets the level and the day (tomorrow or the day after). Every message carries the label "Draft, pending clinical review".

## 5. When to notify

| Level | In the app | Push notification |
|---|---|---|
| 0 Low | Shown | No |
| 1 Moderate | Shown | No |
| 2 High | Shown | Yes, the day before (forecast for tomorrow) |
| 3 Very high | Shown | Yes, two days ahead and again the day before |

Level 1 does not send a push message because it happens on most days (section 6). Pushing it every day would teach people to ignore alerts.

## 6. Test on the test year (December 2025 to November 2026)

Re-run on 20 December 2026 with the forecast issue time moved to 10 UTC, when CAMS guarantees both forecast days (`docs/08-frozen-protocol.md`). Forecasts come from step 6: for each station, pollutant and lead day, the method with the lowest error in January to November 2025 (the gradient boosting model, a Kalman filter or running bias correction of CAMS, a linear MOS or persistence). The test year was not used for this choice. 365 days per district. For comparison the same alerts were also scored with the Kalman filter everywhere, persistence everywhere and the model everywhere.

### How often each level happens

| District | Level | Observed share of days | Forecast share, +1 d |
|---|---|---|---|
| Sultangazi | 0 Low | 10 % | 4 % |
| Sultangazi | 1 Moderate | 86 % | 94 % |
| Sultangazi | 2 High | 4 % (14 days) | 2 % |
| Sultangazi | 3 Very high | 0 % | 0 % |
| Ümraniye | 0 Low | 8 % | 7 % |
| Ümraniye | 1 Moderate | 76 % | 85 % |
| Ümraniye | 2 High | 15 % (56 days) | 8 % |
| Ümraniye | 3 Very high | 0.3 % (1 day) | 0 % |

The WHO guideline level is exceeded on about nine days in ten in both districts, mostly because of PM10 in Sultangazi and NO2 in Ümraniye. Level 2 days are rare and almost all are NO2 days (daily mean above 60 µg/m³). They cluster in autumn and winter. The forecasts give level 2 less often than it happens, because every method underestimates high values (docs/06-model-card.md, section 5).

### How well the level 2 push alert works

"Hits" are level 2 or higher days that were warned for, "misses" were not warned for, "false alarms" were warned for but did not happen. POD is the share of event days that got a warning, FAR the share of warnings that were false. SEDI (symmetric extremal dependence index) is a score for rare events, 1 for a perfect forecast and 0 for no skill. The brackets give 95 % Wilson intervals, which are wide because there are few high days. The upper bound rule warns when the upper end of the 80 % interval reaches level 2. Intervals exist only where the model is used, so elsewhere the upper bound equals the median forecast.

| District | Lead | Forecast | Rule | Event days | Warnings | Hits | Misses | False alarms | POD (95 % interval) | FAR (95 % interval) | SEDI |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Sultangazi | +1 d | selected method | median | 14 | 6 | 3 | 11 | 3 | 0.21 (0.08 to 0.48) | 0.50 (0.19 to 0.81) | 0.53 |
| Sultangazi | +1 d | selected method | upper bound | 14 | 49 | 11 | 3 | 38 | 0.79 (0.52 to 0.92) | 0.78 (0.64 to 0.87) | 0.83 |
| Sultangazi | +1 d | CAMS Kalman filter everywhere | median | 14 | 14 | 7 | 7 | 7 | 0.50 (0.27 to 0.73) | 0.50 (0.27 to 0.73) | 0.73 |
| Sultangazi | +1 d | persistence everywhere | median | 14 | 10 | 4 | 10 | 6 | 0.29 (0.12 to 0.55) | 0.60 (0.31 to 0.83) | 0.55 |
| Sultangazi | +1 d | model everywhere | median | 14 | 6 | 3 | 11 | 3 | 0.21 (0.08 to 0.48) | 0.50 (0.19 to 0.81) | 0.53 |
| Ümraniye | +1 d | selected method | median | 57 | 28 | 20 | 37 | 8 | 0.35 (0.24 to 0.48) | 0.29 (0.15 to 0.47) | 0.58 |
| Ümraniye | +1 d | selected method | upper bound | 57 | 69 | 30 | 27 | 39 | 0.53 (0.40 to 0.65) | 0.56 (0.45 to 0.68) | 0.57 |
| Ümraniye | +1 d | CAMS Kalman filter everywhere | median | 57 | 48 | 27 | 30 | 21 | 0.47 (0.35 to 0.60) | 0.44 (0.31 to 0.58) | 0.60 |
| Ümraniye | +1 d | persistence everywhere | median | 57 | 58 | 31 | 26 | 27 | 0.54 (0.42 to 0.67) | 0.47 (0.34 to 0.59) | 0.64 |
| Ümraniye | +1 d | model everywhere | median | 57 | 25 | 17 | 40 | 8 | 0.30 (0.20 to 0.43) | 0.32 (0.17 to 0.52) | 0.53 |

Results for +2 d and for level 1 are in `data/processed/alerts/verification.csv`.

What this means:

1. With the median forecast of the selected method the alert is quiet but misses most level 2 days: 11 of 14 in Sultangazi and 37 of 57 in Ümraniye.
2. The Kalman filter everywhere catches more level 2 days (7 of 14 and 27 of 57), and persistence catches 31 of 57 in Ümraniye, both with more false alarms. The methods with the lowest average error are not the best at catching high days, as found for CAMS ozone corrections in Europe (Petetin et al., 2022). This was seen on the test year, so it does not change the frozen rule. The Kalman filter is scored beside the selected method in the prospective test from December 2026 onward.
3. With the upper bound the alert catches 11 of 14 level 2 days in Sultangazi, but about three in four warnings are false.
4. With 14 events in Sultangazi the POD interval of the selected method runs from 0.08 to 0.48. These numbers show the trade-off, but they cannot rank methods reliably. More years or more stations are needed.
5. The choice between missing events and sending false alarms is a clinical and ethical choice, not a technical one. It goes to the clinician (section 8). Until then the demo uses the median forecast and shows the upper bound as "possible high" in the app only, without a push message.

## 7. Safety and wording rules

- Every alert says "Draft, pending clinical review" until a clinician signs off.
- Alerts never tell people to change or stop their medicine. They only point to the person's own action plan and to emergency help.
- Alerts give the forecast level, the pollutant, the day and the uncertainty ("possible" when only the upper bound reaches the level).
- The app is not a medical device and says so.
- No personal health data leaves the person's phone in the demo.
- Messages will be written in Turkish and English. The Turkish text needs the same clinical review.

## 8. Questions for the clinician

1. **Daily or hourly values.** Should the levels use daily means (as now) or hourly peaks, as the European index does? Hourly peaks would give a higher level on days with short peaks, for example during rush hour.
2. **Thresholds for this group.** Are the European index bands right for adults with asthma or COPD, or should level 2 start lower (for example at a WHO interim target such as PM2.5 above 25 or NO2 above 50)?
3. **Push level.** Is level 2 the right level to send a push message? Should level 1 ever be pushed, for example to people with severe or unstable disease?
4. **Misses or false alarms.** In Sultangazi, warning on the upper bound catches 11 of 14 high days but sends 38 false alarms in a year. Warning on the median sends 1 false alarm but misses 10. Which is safer for patients?
5. **Message content.** Are the self care sentences (reliever with you, follow your action plan, avoid busy roads, call 112) correct and complete? Is anything missing, such as advice on indoor air or masks?
6. **Risk of harm.** Could alerts cause anxiety, extra emergency visits or wrong medicine use? How should the messages be worded to avoid this?
7. **Personal levels.** Should people be able to choose a lower or higher alert level based on their own disease?
8. **Ozone.** Ozone events were rare in the test year. Is the ozone threshold (above 120 for level 2) right for this group?
9. **Sign-off.** Who signs off the final rules, and how often should they be reviewed?

## 9. Limits

- Only two districts and one test year. Level 2 days are few (14 in Sultangazi), so the verification numbers are uncertain (see the 95 % intervals in section 6). The test year was also looked at while the method set was redesigned, so the prospective test from December 2026 onward (`docs/08-frozen-protocol.md`) is the fair check.
- Level 2 is driven almost only by NO2, so the clinician should confirm that a daily NO2 threshold is the right trigger for this group.
- District levels come from a few stations. A station near a busy road can set the level for the whole district.
- The rules have not been tested with patients.
- The national air quality index shown on the ministry monitoring site was not compared with these levels. If its bands differ, the app must explain why its level can differ.

## 10. How to run

```
python pipeline/train_model.py
python pipeline/alert_rules.py
```

The first script writes the forecasts. The second turns them into levels and writes `district_days.csv`, `frequency.csv` and `verification.csv` (with 95 % Wilson intervals) to `data/processed/alerts/`.
