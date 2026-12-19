# Step 7. Alert levels and health messages

> **DRAFT, PENDING CLINICAL REVIEW.** These rules and messages are based only on published guidance. No clinician has checked them yet. They must not be used to advise patients. Every screen, message and demo that shows them must carry the label "Draft, pending clinical review".

Status: first draft, 19 December 2026. Script: `pipeline/alert_rules.py`. Numbers come from `data/processed/alerts/` after running it.

## 1. Who the alerts are for

Adults with asthma or COPD who live or work in the pilot districts, Sultangazi and Ümraniye. Children, pregnancy, heart disease and other groups are out of scope for this first version.

## 2. Sources

- WHO global air quality guidelines (2021). Guideline levels for 24 hour means: PM2.5 15, PM10 45, NO2 25 µg/m³. Ozone: 100 µg/m³ as 8 hour mean.
- European Air Quality Index, European Environment Agency (bands revised in 2024 to follow the WHO 2021 guidelines). Six bands from "good" to "extremely poor", with health advice for the general population and for sensitive groups. https://airindex.eea.europa.eu/AQI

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

Forecasts come from step 6: the model where it clearly beat the baselines, otherwise the better baseline. 365 days per district.

### How often each level happens

| District | Level | Observed share of days | Forecast share, +1 d |
|---|---|---|---|
| Sultangazi | 0 Low | 10 % | 9 % |
| Sultangazi | 1 Moderate | 86 % | 90 % |
| Sultangazi | 2 High | 4 % (14 days) | 1 % |
| Sultangazi | 3 Very high | 0 % | 0 % |
| Ümraniye | 0 Low | 8 % | 6 % |
| Ümraniye | 1 Moderate | 76 % | 81 % |
| Ümraniye | 2 High | 15 % (56 days) | 13 % |
| Ümraniye | 3 Very high | 0.3 % (1 day) | 0.3 % |

The WHO guideline level is exceeded on about nine days in ten in both districts, mostly because of PM10 in Sultangazi and NO2 in Ümraniye. Level 2 days are rare and almost all are NO2 days (daily mean above 60 µg/m³). They cluster in autumn and winter.

### How well the level 2 push alert works

"Hits" are level 2 or higher days that were warned for, "misses" were not warned for, "false alarms" were warned for but did not happen. Two ways to set the warning are compared: the median forecast, and the upper end of the 80 % forecast interval (warn if level 2 is possible).

| District | Lead | Rule | Event days | Warnings | Hits | Misses | False alarms | POD | FAR |
|---|---|---|---|---|---|---|---|---|---|
| Sultangazi | +1 d | median | 14 | 5 | 4 | 10 | 1 | 0.29 | 0.20 |
| Sultangazi | +1 d | upper bound | 14 | 55 | 12 | 2 | 43 | 0.86 | 0.78 |
| Ümraniye | +1 d | median | 57 | 50 | 29 | 28 | 21 | 0.51 | 0.42 |
| Ümraniye | +1 d | upper bound | 57 | 88 | 39 | 18 | 49 | 0.68 | 0.56 |

POD is the share of event days that got a warning. FAR is the share of warnings that were false. Results for +2 d and for level 1 are in `data/processed/alerts/verification.csv`.

What this means:

1. With the median forecast the alert is quiet but misses most level 2 days in Sultangazi (10 of 14) and half in Ümraniye.
2. With the upper bound it catches most level 2 days but about three in four warnings in Sultangazi are false.
3. The choice between missing events and sending false alarms is a clinical and ethical choice, not a technical one. It goes to the clinician (section 8). Until then the demo uses the median forecast and shows the upper bound as "possible high" in the app only, without a push message.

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
4. **Misses or false alarms.** In Sultangazi, warning on the upper bound catches 12 of 14 high days but sends 43 false alarms in a year. Warning on the median sends 1 false alarm but misses 10. Which is safer for patients?
5. **Message content.** Are the self care sentences (reliever with you, follow your action plan, avoid busy roads, call 112) correct and complete? Is anything missing, such as advice on indoor air or masks?
6. **Risk of harm.** Could alerts cause anxiety, extra emergency visits or wrong medicine use? How should the messages be worded to avoid this?
7. **Personal levels.** Should people be able to choose a lower or higher alert level based on their own disease?
8. **Ozone.** Ozone events were rare in the test year. Is the ozone threshold (above 120 for level 2) right for this group?
9. **Sign-off.** Who signs off the final rules, and how often should they be reviewed?

## 9. Limits

- Only two districts and one test year. Level 2 days are few (14 in Sultangazi), so the verification numbers are uncertain.
- District levels come from a few stations. A station near a busy road can set the level for the whole district.
- The rules have not been tested with patients.
- The national air quality index shown on the ministry monitoring site was not compared with these levels. If its bands differ, the app must explain why its level can differ.

## 10. How to run

```
python pipeline/train_model.py
python pipeline/alert_rules.py
```

The first script writes the forecasts. The second turns them into levels and writes `district_days.csv`, `frequency.csv` and `verification.csv` to `data/processed/alerts/`.
