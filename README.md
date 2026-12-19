# Istanbul Air Pollution Early Warning System

An open project to forecast daily air pollution in Istanbul districts one and two days ahead, and to turn the forecast into clear warnings for adults with asthma or COPD.

> **Status: research prototype.** The forecasts are tested on past data only. Alert levels and health messages are a **draft, pending clinical review**. Nothing here is medical advice or a medical device.

**Live demo:** the map dashboard in `dashboard/` is published with GitHub Pages (see "Dashboard" below). It replays the test year (December 2025 to November 2026). It is not a live forecast yet.

## Why

Air pollution makes asthma and COPD worse, and Istanbul often exceeds the WHO air quality guideline levels. Public air quality maps show today's measurements, but people with lung disease need to know about tomorrow so they can plan. Existing European forecasts (CAMS) cover Istanbul, but at station level they carry large biases: in our data NO2 is too low by about 17 µg/m³ and ozone too high by about 33 µg/m³ on average. The station corrected CAMS product used in Europe does not cover Türkiye. This project builds that local correction for Istanbul and links it to simple alerts.

## What it does

1. Takes the CAMS European air quality forecast for the next two days.
2. Corrects it at each station with recent measurements, using gradient boosting.
3. Keeps the corrected forecast only where it beats two simple baselines on a held back test year: "tomorrow looks like today" (persistence) and raw CAMS.
4. Turns the forecast into four alert levels (Low, Moderate, High, Very high) based on the WHO 2021 guidelines and the European Air Quality Index, with draft messages for adults with asthma or COPD.
5. Shows forecasts, measurements and alert levels on a map.

Pilot districts: **Sultangazi** (European side) and **Ümraniye** (Asian side). Pollutants: PM2.5, PM10, NO2 and ozone.

## Results so far

Test year December 2025 to November 2026, never used for fitting. Full numbers are in the docs.

| What | Result |
|---|---|
| Model against both baselines | Better in 18 of 24 station, pollutant and lead cases, clearly better (95 % interval) in 15 |
| Typical gain where it works | Error 20 to 40 % lower than persistence at the national network stations, for example PM2.5 at Sultangazi 4.9 to 3.1 µg/m³ at +1 day |
| Where it fails | PM10 at the two municipality stations in Sultangazi and ozone at the municipality station in Ümraniye. These series were already flagged in the data audit. The better baseline is used there |
| Stations never seen in training | Still better in 15 of 24 cases |
| Prediction intervals | 80 % intervals cover 79 to 86 % of days on average. PM10 intervals are too narrow in winter |
| Alerts | The WHO guideline level is exceeded on about 9 days in 10. "High" days (mostly NO2) occur 14 times a year in Sultangazi and 57 times in Ümraniye. With the median forecast the High alert catches 4 of 14 in Sultangazi and 29 of 57 in Ümraniye |

## Documentation

Numbered by project step in `docs/`.

| Document | Content |
|---|---|
| `docs/01-folder-review.md` | Background reading and what is useful from it |
| `docs/04-data-sources.md` | Which data to download, in which order, and why |
| `docs/04-data-audit.md` | Data quality audit of stations, ERA5 and CAMS |
| `docs/05-baselines.md` | Baseline scores (persistence and raw CAMS) and the bar for the model |
| `docs/06-model-card.md` | Forecast model, test results, limits |
| `docs/07-alert-rules.md` | Draft alert levels, messages, test on the test year, questions for a clinician |

## Repository layout

| Folder | Content |
|---|---|
| `pipeline/` | Python scripts: download, audit, baselines, model training, alert rules, dashboard export |
| `dashboard/` | Static map dashboard (HTML, JavaScript, Leaflet) and its data file |
| `docs/` | Project documents, one per step |
| `data/` | Local data only, not committed (see `data/README.md`) |
| `models/` | Trained model files, not committed |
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
2. Daily live forecasts: automatic download of CAMS and station data, published to the dashboard every morning.
3. Personal alert for one user from end to end.
4. More stations, data cleaning and weather forecast inputs.

## Ethics

- Alerts carry the label "Draft, pending clinical review" until a clinician signs them off.
- Alerts never tell people to change their medicine. They point to the person's own action plan and to emergency help.
- The demo stores no personal health data.
