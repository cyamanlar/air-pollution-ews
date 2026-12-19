# Step 4a. Data sources and download plan

Checked on 13 December 2026. Access rules and archive windows change, so check again before each large download.

## What the data is for

| Role | Data |
|---|---|
| Target (what we forecast and score against) | Hourly station measurements of PM2.5, PM10, NO2 and O3 |
| Baseline 1 (tomorrow looks like today) | The same station data, shifted by 24 and 48 hours |
| Baseline 2 and main model input | CAMS European air quality forecast, ensemble median |
| Weather drivers | ERA5 hourly meteorology: boundary layer height, wind, temperature, humidity, rain, pressure, radiation, cloud |

## Study area and period

- Area: Istanbul province with a small buffer. North 41.75, west 27.75, south 40.50, east 30.25 (degrees).
- Long period, 2019 to November 2026: station data and ERA5. This gives seven years of seasons, including the 2020 lockdown, which must be flagged as unusual.
- Model period, January 2024 to November 2026: the CAMS forecast archive is a rolling window of about three years, so this is the period where we can compare the model with raw CAMS.
- Test set: the last 12 months plus a few whole stations that the model never sees in training.

## Download order

| # | Dataset | Why | Period | Variables | Format and size (estimate) | Access | Who |
|---|---|---|---|---|---|---|---|
| 1 | National network (SIM), hourly station exports | Main target. Official stations across all districts | 2019 to now | PM2.5, PM10, NO2, O3 (plus SO2, CO if offered) | Excel, a few MB per station and year | Public download page, no account seen. No API, so exports are made by hand | cansu |
| 2 | Istanbul Metropolitan Municipality air quality web service | Second station network with its own sites. Script download | 2019 to now | PM10, NO2, O3, SO2, CO and the index (PM2.5 to be checked) | JSON, small | Open data portal, no account | cansu runs script |
| 3 | OpenAQ | Cross check and gap filling. Same API for any city later | 2019 to now | PM2.5, PM10, NO2, O3 | Small | Free account. Istanbul coverage not yet confirmed, the script lists it first | cansu runs script |
| 4 | CAMS European air quality forecasts (ADS) | Baseline 2 and main ML input | 9 December 2023 (oldest day still offered on 14 December 2026) to now | Ensemble median, surface, PM2.5, PM10, NO2, O3, run 00 UTC, lead 0 to 71 h | NetCDF, about 150 MB per year for the box | Free account, accept the CAMS licence (CC BY) | cansu runs script |
| 5 | ERA5 single levels (CDS) | Weather drivers | 2019 to latest (about 5 days behind) | boundary_layer_height, 10 m wind (u, v), 2 m temperature, 2 m dewpoint, precipitation, surface pressure, solar radiation down, cloud cover, friction velocity | NetCDF, under 30 MB per year for the box | Same account, accept the ERA5 licence (CC BY) | cansu runs script |
| 6 | CAMS European air quality reanalysis (ADS), optional | Longer history of gridded pollution for 2019 to 2023 | 2019 to 2025 | Ensemble, surface, same four pollutants | No area option, so each monthly file covers all of Europe and is large. The script keeps only the Istanbul box (about 50 MB per year) and deletes the rest | Same account, accept licence | cansu runs script, overnight |

## Findings from the checks

1. **CAMS station optimised forecasts do not cover Istanbul.** The ADS request form for this product lists 38 countries and Türkiye is not one of them. It uses only stations that report to the European Environment Agency. So a station level, machine learning correction of CAMS for Istanbul does not exist yet. This is the gap our model fills.
2. **CAMS forecast archive is about three years.** On 14 December 2026 the oldest available day was 9 December 2023. The ADS page describes a three year rolling archive. Older forecasts are not offered there. The reanalysis (row 6) covers earlier years but it is an analysis, not a forecast, so it cannot replace baseline 2.
3. **CAMS timing.** Forecasts for lead 0 to 48 hours are published by 08:00 UTC (11:00 in Istanbul), lead 49 to 96 hours by 10:00 UTC. The ensemble is the median of eleven European models at 0.1 degree (about 10 km).
4. **SIM.** The station download page offers hourly or daily data, quick ranges up to one year, and export to Excel or PDF. Times are Istanbul local time (UTC+3) and are converted to UTC. Whether a value is labelled by the start or the end of its hour must be checked on the first export.
5. **Istanbul municipality web service.** It returns hourly concentrations and the index per station. Its documentation lists PM10, SO2, O3, NO2 and CO. PM2.5 has to be checked on real data. Some of its stations may also appear in SIM, so the audit removes duplicates by location.
6. **CERRA.** CERRA single levels (5.5 km) has 10 m wind and 2 m temperature but no boundary layer height. CERRA Land has precipitation, radiation and surface fluxes but no wind. Both are later options for finer detail, not first downloads.
7. **WRF.** Own WRF hindcasts can add boundary layer detail at district scale. They enter later as a test: keep them only if they improve the scores over ERA5.
8. **Live use.** ERA5 is about five days behind, so it is for training only. The live system needs a weather forecast. That choice belongs to step 8.

## How to run

From the repository root, after installing `pipeline/requirements.txt` (Python 3.12 or newer):

```
python pipeline/download_openaq.py --list-only
python pipeline/download_ibb.py --start 2019-01 --end 2026-11
python pipeline/download_openaq.py --start 2019-01-01 --end 2026-12-01
python pipeline/read_sim_exports.py
python pipeline/download_cams_forecast.py --start 2024-01 --end 2026-11
python pipeline/download_era5.py --start 2019-01 --end 2026-11
python pipeline/download_cams_reanalysis.py --start 2019-01 --end 2025-12
python pipeline/audit_stations.py --start 2019-01-01 --end 2026-11-30
```

Every script skips what is already downloaded, so it can be stopped and started again.

## Later sources (step 6 onward)

Roads and land use (OpenStreetMap), elevation, population by district, and district boundaries for the map. These go in `data/external/`.

## Sources

- CAMS European air quality forecasts, Atmosphere Data Store: https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-forecasts
- CAMS European air quality forecasts optimised at observation sites: https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-forecasts-optimised-at-observation-sites
- CAMS European air quality reanalyses: https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-reanalyses
- ERA5 hourly data on single levels: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels
- National Air Quality Monitoring Network, station data download: https://sim.csb.gov.tr/STN/STN_Report/StationDataDownloadNew
- Istanbul Metropolitan Municipality open data portal, air quality datasets: https://data.ibb.gov.tr
- OpenAQ API documentation: https://docs.openaq.org
