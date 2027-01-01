# Live NO2 for Sultangazi: source search

Checked on 1 January 2027. Status: a source is identified and the first real read on the project computer worked. The series was then added to the daily forecast (docs/10-live-forecast.md).

## Result

The best source is the station already used for training: the national network (SIM) station Sultangazi-MTHM. Its public download form can be read by a script, so the manual export is not the only way. No new model is needed, because the frozen protocol already contains this station.

## Sources compared

| Source | Live NO2 for Sultangazi | Finding |
|---|---|---|
| National network (SIM) download form | Yes, measured | **Chosen.** Same station as the training data. Another public project reads hourly PM2.5 from the same form every day from a computer at home |
| World Air Quality Index (aqicn.org) | Yes, a copy of SIM | Backup for viewing only. Values are index points, and the terms forbid redistribution as cached or archived data and use in paid services. The public forecast log would conflict with this |
| Municipality (IBB) service | No | The Sultangazi 1 and 2 series used here have only PM10. Sultangazi 3 was excluded in the data audit |
| OpenAQ | Not confirmed | The API needs an account key. By the account of the project above, its data for Türkiye come from the same national network |
| aqi.in | Unclear | The page does not say whether the value is measured or modelled |
| European Environment Agency | Not confirmed | The CAMS product built on its stations excludes Türkiye (docs/04-data-sources.md) |

## What it would change

Test year (December 2025 to November 2026), High alert, one day ahead, same forecasts as docs/07-alert-rules.md. It assumes that live values equal the exported ones and arrive in time.

| District | High days | Warned without SIM | False alarms without SIM | Warned with SIM | False alarms with SIM |
|---|---|---|---|---|---|
| Sultangazi | 14 | 0 | 0 | 3 | 3 |
| Ümraniye | 57 | 8 | 5 | 20 | 9 |

**A live source does not solve the main weakness.** In Sultangazi the alert would still miss 11 of 14 High days (hit rate 21 %, 95 % Wilson interval 8 to 48 %), and half of its alerts would be false. Of the 14 days, 13 were NO2 days. The forecast is too low on most of them, which is a model and threshold problem.

**A live NO2 feed also opens a better alert, still to be proven.** Same test year, NO2 above 60 µg/m³ at SIM Sultangazi, one day ahead, 356 days with 13 such days:

| Method | Hits | False alarms | MAE (µg/m³) |
|---|---|---|---|
| Persistence | 4 | 6 | 9.6 |
| Raw CAMS (needs no live data) | 0 | 0 | 19.4 |
| CAMS, 30 day running bias correction | 8 | 3 | 8.0 |
| CAMS, Kalman filter | 6 | 3 | 7.0 |
| Linear MOS | 8 | 9 | 9.1 |
| Model (the frozen choice) | 3 | 3 | 6.3 |

The model has the lowest average error but flattens the peaks. The running bias correction catches more High days with the same number of false alarms, and it needs recent NO2 measurements every day. This comparison was made on a test year that has been used many times, with only 13 events, so it is a hypothesis. A study of CAMS ozone forecasts in Spain found the same pattern: gradient boosting had among the lowest errors but damped the peaks, and simpler corrections could detect high episodes better (Petetin et al., 2022). It may be scored beside the frozen alert, not in its place.

## First real read

On 1 January 2027 at 11:53 UTC, `pipeline/live_sim.py --check` ran on the project computer.

| Check | Result |
|---|---|
| Newest value, both stations, all pollutants they measure | 11:00 UTC, 0.9 h old |
| Hours available in the 24 h before the 10 UTC issue time | 24 of 24 (18 needed) |
| Agreement with the manual exports | Identical on 173 to 191 shared hours per series |

This shows that the reading and the time conversion are right. It does not test the accuracy of the sensors, because both files come from the same source. It also ran almost two hours after the issue time, so it does not prove that all hours are there at 10 UTC. Live values can be revised later, and one day cannot show how often. Ümraniye-MTHM returns no O3, as in the audit.

## After it goes live

1. Repeat the check on several days just after 10 UTC. Live values are not yet validated by the network and can change later.
2. Check in the log how often a series is withheld.
3. Score the running bias correction beside the frozen alert (docs/14-second-alert-rule.md).

The methods stay frozen. The SIM series belong to the frozen protocol, so this adds coverage and not a new method. The start date of each live series must be reported, and earlier days are not filled in.

## Station coordinates

A public copy of the network's station list gives coordinates that the exports lack.

| Station | Latitude, longitude | Type | CAMS cell |
|---|---|---|---|
| Sultangazi-MTHM | 41.10771, 28.87432 | Heating | Same as now |
| Ümraniye-MTHM | 41.02444, 29.09975 | Urban traffic | The cell west of the one used now, by a margin of about 20 m (coordinates are not exact enough to decide) |

The frozen protocol keeps the current cell. A later version should test both cells for Ümraniye.

## Sources

- National network download form: https://sim.csb.gov.tr/STN/STN_Report/StationDataDownloadNew
- Public project that reads the same form, with the station list: https://github.com/birtohum/kac-sigara
- World Air Quality Index, Sultangazi: https://aqicn.org/city/turkey/istanbul/sultangazi/mthm
- World Air Quality Index, terms: https://aqicn.org/data-platform/tos
- aqi.in, Sultangazi NO2: https://www.aqi.in/dashboard/turkey/istanbul-province/istanbul/sultangazi/no2
- Petetin et al. (2022), Atmospheric Chemistry and Physics 22, 11603: https://doi.org/10.5194/acp-22-11603-2022
