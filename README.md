# Istanbul Air Pollution Early Warning System

A public research project to forecast daily air pollution at monitoring stations in two Istanbul districts one and two days ahead, and to turn the forecast into clear warnings for adults with asthma or COPD.

> **Status: research prototype.** The forecasts are tested on past data only. Alert levels and health messages are a **draft, pending clinical review**. Nothing here is medical advice or a medical device.

**Live demo:** the map dashboard in `dashboard/` is published with GitHub Pages (see "Dashboard" below). It shows the live forecast issued each day at 10 UTC for the municipality stations (`docs/10-live-forecast.md`) and replays the test year (December 2025 to November 2026).

## Why

Air pollution makes asthma and COPD worse, and Istanbul often exceeds the WHO air quality guideline levels. Public air quality maps show today's measurements, but people with lung disease need to know about tomorrow so they can plan. Existing European forecasts (CAMS) cover Istanbul, but at station level they carry large biases: in our data NO2 is too low by about 17 µg/m³ and ozone too high by about 33 µg/m³ on average. The station corrected CAMS product used in Europe does not cover Türkiye. This project builds that local correction for Istanbul and links it to simple alerts.

## What it does

1. Takes the CAMS European air quality forecast for the next two days.
2. Corrects it at each station with recent measurements. Standard bias corrections (Kalman filter, 30 day running mean, linear MOS) and a gradient boosting model are compared, and each station and pollutant uses the method that worked best in 2025.
3. Scores every method on a held back test year against "tomorrow looks like today" (persistence) and raw CAMS. The choice of method is made on 2025 data, never on the test year.
4. Turns the forecast into four alert levels (Low, Moderate, High, Very high) based on the WHO 2021 guidelines and the European Air Quality Index, with draft messages for adults with asthma or COPD.
5. Shows forecasts, measurements and alert levels on a map.

Pilot districts: **Sultangazi** (European side) and **Ümraniye** (Asian side). Pollutants: PM2.5, PM10, NO2 and ozone.

## Results so far

Test year December 2025 to November 2026, never used for fitting. Forecasts are issued at 10 UTC, when CAMS guarantees both forecast days. All result tables are in `docs/tables.md`. The test year was looked at while the method set was redesigned, so the protocol is frozen as of 20 December 2026 and will be tested on new data from December 2026 onward (`docs/08-frozen-protocol.md`).

| What | Result |
|---|---|
| Model against persistence and raw CAMS | Better in 18 of 24 station, pollutant and lead cases, clearly better (95 % interval) in 15 |
| Model against standard CAMS corrections | Lowest error of six methods in 6 of 24 cases, clearly better than the best correction in 1, clearly worse in 9. A Kalman filter bias correction of CAMS is the best single reference in 11 of 24 |
| Forecast service | Uses, per case, the method with the lowest error in 2025 (chosen without the test year). Mean skill 20.9 % against persistence and 9.6 % against the Kalman filter |
| Where statistical correction helps | Only for particles. Gain over the Kalman filter: PM2.5 47.6 skill points (from a linear regression, gradient boosting does not improve on it), PM10 12.0 (from gradient boosting), both clear in a paired bootstrap. NO2 and ozone none |
| High values | Smoother methods have the lowest error above the 90th percentile but miss more events. The Kalman filter catches the most (62 % one day ahead) |
| Stations never seen in training | Better than persistence and raw CAMS in 14 of 24 cases, but clearly worse than the best correction in 16 |
| Prediction intervals | 80 % intervals cover 80 to 86 % of days on average. PM10 intervals are too narrow in winter |
| Alerts | The WHO guideline level is exceeded on about 9 days in 10. "High" days (mostly NO2) occur 14 times a year in Sultangazi and 57 times in Ümraniye. One day ahead the High alert misses most of them: it catches 3 of 14 in Sultangazi (95 % interval 0.08 to 0.48) and 20 of 57 in Ümraniye |

## Documentation

Numbered by project step in `docs/`.

| Document | Content |
|---|---|
| `docs/01-folder-review.md` | Background reading and what is useful from it |
| `docs/04-data-sources.md` | Which data to download, in which order, and why |
| `docs/04-data-audit.md` | Data quality audit of stations, ERA5 and CAMS |
| `docs/05-baselines.md` | Scores of five reference forecasts (persistence, raw CAMS and three standard CAMS corrections) and the bar for the model |
| `docs/06-model-card.md` | Forecast model, test results, limits |
| `docs/07-alert-rules.md` | Draft alert levels, messages, test on the test year, questions for a clinician |
| `docs/08-frozen-protocol.md` | The frozen forecast protocol and the plan for the prospective test |
| `docs/11-package-e.md` | Exploratory methods scored beside the frozen protocol (Kalman error as model input, combination, rolling MOS, interval tracking) |
| `docs/09-third-review-checks.md` | Extra reference forecasts, standard metrics and the CAMS upgrade check |
| `docs/10-live-forecast.md` | The daily live forecast, its frozen model files and its coverage |
| `docs/tables.md` | All result tables, generated by `pipeline/make_tables.py` |
| `docs/article-draft.md` | Draft research article |

## Repository layout

| Folder | Content |
|---|---|
| `pipeline/` | Python scripts: download, audit, baselines, model training, alert rules, dashboard export |
| `dashboard/` | Static map dashboard (HTML, JavaScript, Leaflet) and its data file |
| `docs/` | Project documents, one per step |
| `data/` | Local data only, not committed (see `data/README.md`) |
| `models/frozen/` | The frozen model files used by the live forecast |
| `scripts/` | The daily task that runs the live forecast |
| `LICENSE`, `THIRD-PARTY.md` | Rights, and the terms of data and software made by others |
| `api/`, `app/` | Forecast service and personal alert client (next steps) |

## Data sources

| Source | Use | Access |
|---|---|---|
| CAMS European air quality forecasts (Copernicus Atmosphere Monitoring Service) | Model input and baseline | Atmosphere Data Store, free account |
| ERA5 hourly reanalysis (Copernicus Climate Change Service) | Weather checks | Climate Data Store, free account |
| Istanbul Metropolitan Municipality air quality stations | Observations | Open data portal |
| National air quality monitoring network (Ministry of Environment, Urbanisation and Climate Change) | Observations, the only PM2.5 source | Manual Excel export from the ministry site |

Raw and processed data are not stored in this repository. The scripts in `pipeline/` download or read them again. The dashboard data file contains derived daily values for the five pilot stations. It contains modified Copernicus Atmosphere Monitoring Service information.

## How to run

Python 3.12 or newer. From the repository root:

```
python -m venv .venv
.venv\Scripts\activate            (Windows)
source .venv/bin/activate         (Linux, macOS)
pip install -r pipeline/requirements.txt
```

Then, in order (details in `pipeline/README.md` and `docs/04-data-sources.md`):

```
python pipeline/download_ibb.py
python pipeline/read_sim_exports.py
python pipeline/download_cams_forecast.py
python pipeline/extract_cams_points.py
python pipeline/baselines.py
python pipeline/train_model.py
python pipeline/alert_rules.py
python pipeline/make_tables.py
python pipeline/export_dashboard.py
```

The Copernicus downloads need a free account. The client libraries read your credentials from your own local settings. No credentials are stored in this repository.

## Dashboard

Open `dashboard/index.html` through any static web server, for example:

```
cd dashboard
python -m http.server 8000
```

and go to http://localhost:8000. The GitHub Actions workflow in `.github/workflows/pages.yml` publishes the same folder with GitHub Pages on every push to `main`.

## Limits

- One test year and five pilot stations. Results may not hold elsewhere or in other years.
- National network stations have no published coordinates in the exports, so their CAMS grid cell and map position are approximate.
- No weather forecast input yet. The model only sees weather through CAMS.
- The station data is not yet cleaned beyond removing negative values.
- Alert levels and messages have not been reviewed by a clinician.

## Roadmap

1. Clinical review of alert levels and messages.
2. Daily live forecasts: running since December 2026 for the municipality stations. National network stations need an automatic data feed.
3. Personal alert for one user from end to end.
4. More stations, data cleaning and weather forecast inputs.
5. Prospective test of the frozen protocol on December 2026 onward, with new methods (ensemble MOS on the CAMS members, forecast combination) scored beside it.

## Ethics

- Alerts carry the label "Draft, pending clinical review" until a clinician signs them off.
- Alerts never tell people to change their medicine. They point to the person's own action plan and to emergency help.
- The demo stores no personal health data.

## Rights

All rights reserved. You are welcome to read this repository and to cite it. Copying, changing or reusing the code or text needs written permission: open an [issue](https://github.com/cyamanlar/air-pollution-ews/issues) to ask. Data and software made by others keep their own terms, listed in `THIRD-PARTY.md`.

---

[© 2026 cyamanlar · github.com/cyamanlar/air-pollution-ews](https://github.com/cyamanlar/air-pollution-ews) · All rights reserved · air-pollution-ews v0.2
