# Pipeline

Python 3.12 or newer. Install once from the repository root:

```
python -m venv .venv
.venv\Scripts\activate        (Windows)   or   source .venv/bin/activate
pip install -r pipeline/requirements.txt
```

Run every script from the repository root. See `docs/04-data-sources.md` for the order and the reasons.

| Script | What it does |
|---|---|
| `download_ibb.py` | Hourly station data from the Istanbul municipality open data service |
| `download_openaq.py` | Hourly station data from OpenAQ (use `--list-only` first) |
| `read_sim_exports.py` | Reads hand made Excel exports from the national network in `data/raw/sim/` |
| `download_cams_forecast.py` | CAMS European forecasts for the Istanbul box (baseline 2 and model input) |
| `download_era5.py` | ERA5 hourly weather for the Istanbul box |
| `download_cams_reanalysis.py` | CAMS reanalysis, cut to the Istanbul box (optional, large) |
| `audit_stations.py` | Coverage, gaps, outliers, stuck sensors and PM2.5 above PM10 checks |
| `check_gridded.py` | Completeness and value checks for ERA5 and CAMS, CAMS against stations |
| `extract_cams_points.py` | CAMS forecast at station locations, one small table |
| `baselines.py` | Scores persistence and raw CAMS for the pilot stations (step 5) |
| `train_model.py` | Trains and tests the day +1 and +2 forecast model, with intervals (step 6) |
| `verification.py` | Shared scores: skill per pollutant, paired block bootstrap over all series, threshold-weighted error, SEDI, Wilson intervals |
| `alert_rules.py` | Turns forecasts into draft alert levels and tests them on the test year (step 7) |
| `package_e.py` | Exploratory methods scored beside the frozen ones, writes `docs/11-package-e.md` |
| `make_tables.py` | Writes all result tables to `docs/tables.md` from the score files |
| `export_dashboard.py` | Writes the data file for the map dashboard (step 8) |
| `live_forecast.py` | Issues the daily live forecast with the frozen methods, see `docs/10-live-forecast.md` |
| `netcdf3.py` | Reads the daily CAMS files with numpy only, for computers that block the netCDF4 library |
| `publish.py` | Commits the live forecast files and pushes them only if the publication check passes |
| `config.py`, `gridtools.py`, `stations.py` | Shared settings and helpers |

Credentials are read by the client libraries from your own local settings. Nothing private is stored in this repository.

Notebooks for exploration go in `notebooks/`.
