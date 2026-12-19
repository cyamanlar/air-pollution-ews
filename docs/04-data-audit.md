# Step 4b. Data audit

Status: complete for the first data pull. Last updated 14 December 2026.

Station numbers come from `pipeline/audit_stations.py`, and gridded data checks from `pipeline/check_gridded.py`, for 1 January 2019 to 31 December 2025 (UTC) unless stated. Nothing was removed from the data. Problems are counted and flagged only. Output tables are in `data/processed/audit/`.

Part A covers the national network (SIM). Part B covers the municipality network, ERA5 and CAMS.

# Part A. National network stations

## 1. What was collected

- Source: National Air Quality Monitoring Network (SIM), station data download page, hourly values, exported by hand to Excel.
- Istanbul list: 13 stations. 4 were dropped after a check of the last 12 months (Fikirtepe, Şirinevler, Üsküdar, and Kandilli as a main station) because of long gaps or missing pollutants.
- Kept: 9 stations for 2019 to 2025, plus Kandilli for 2019 to 2023 as a spare station for testing.
- Times in the exports are Istanbul local time (UTC+3) and are converted to UTC. Each 2019 to 2025 block starts at 00:00 local time.

## 2. Coverage (share of hours with a value, 2019 to 2025, percent)

| Station | PM2.5 | PM10 | NO2 | O3 |
|---|---|---|---|---|
| Silivri | 97 | 97 | 97 | 96 |
| Sultangazi | 96 | 96 | 96 | 92 |
| Ümraniye | 96 | 96 | 92 | none |
| Arnavutköy | 97 | 98 | 98 | 93 |
| Kağıthane | 94 | none | 94 | 93 |
| Şile | none | 97 | 98 | 98 |
| Sultanbeyli | none | 97 | 96 | 93 |
| Başakşehir | none | 95 | 95 | 95 |
| Mecidiyeköy (Şişli) | none | 93 | 88 | none |
| Kandilli (Üsküdar), 2019 to 2023 only | none | 94 | 96 | none |

Only 5 of 13 Istanbul stations measure PM2.5. This limits PM2.5 work to those 5 sites and is the main data risk of the project.

## 3. Quality flags

| Check | Rule | Result |
|---|---|---|
| Long gaps | Longest run of missing hours | Gaps over 3 weeks: Ümraniye NO2 (115 days, 2025), Mecidiyeköy NO2 (160 days, 2024), Sultangazi O3 (93 days, 2025), Başakşehir all pollutants (50 days, 2025) |
| Negative values | Below 0 | Arnavutköy PM2.5 (566 h), NO2 (111 h), O3 (47 h). Single hours elsewhere |
| Stuck sensor | 12 or more identical hourly values in a row | Arnavutköy O3 (2,233 h), PM2.5 (1,123 h), PM10 (872 h). Silivri O3 (31 h). None elsewhere |
| Spikes | Hour far from both neighbours (robust z above 8) | Under 0.3 percent of hours at every station. Most likely real short events, kept for review |
| PM2.5 above PM10 | PM2.5 more than 5 µg/m³ and 20 percent above PM10 at the same hour | Arnavutköy 1,322 h (about 5 percent in 2020 and 2024). Silivri 170 h, Sultangazi 111 h, Ümraniye 93 h |

### Arnavutköy

Arnavutköy has full coverage but the worst quality: long runs of exact zeros (O3 at zero in 18 percent of 2020 hours), negative PM2.5 values and periods where PM2.5 exceeds PM10. Decision: keep it, remove zero runs and negative values before training, and report its results separately.

## 4. Points to note for modelling

- **2020 lockdown.** The median NO2 across stations in April was 23 µg/m³ in 2019, 15 in 2020 and 24 in 2021. Spring 2020 is unusual and is flagged as a separate period in training and evaluation.
- **Hour convention.** It is not yet confirmed whether a value labelled 13:00 covers 12:00 to 13:00 or 13:00 to 14:00. This is checked against the daily cycle of NO2 and against CAMS once CAMS is downloaded. An error here would shift every forecast by one hour.
- **Units.** All exported pollutants are in µg/m³, including CO.
- **Station locations.** The exports do not contain coordinates. Coordinates come from the station pages or the municipality station list and are added before the map work.

## 5. Station coverage by district and pilot options

PM2.5 is measured in 5 districts: Silivri, Sultangazi, Ümraniye, Arnavutköy and Kağıthane. Silivri and Arnavutköy lie on the western edge of the city with lower population density, so they are better used as reference and test sites. A pilot district needs a reliable PM2.5 station and a large resident population.

Candidate pilot districts:

1. **Sultangazi**, European side. PM2.5 96 percent, all four pollutants measured.
2. **Ümraniye**, Asian side. PM2.5 96 percent, no O3.
3. **Kağıthane**, central European side, near the business districts. PM2.5 94 percent, no PM10.

**Decision (14 December 2026): two pilots, Sultangazi on the European side and Ümraniye on the Asian side.** Ozone alerts in Ümraniye rely on CAMS and nearby stations because the station has no O3.

Districts without a station would rely on the gridded CAMS forecast with a correction learned at nearby stations. Their uncertainty is higher and the dashboard must say so.


# Part B. Municipality stations, ERA5 and CAMS

## 6. Istanbul municipality stations (İBB)

- 28 stations, 2019 to November 2026, hourly. PM10, NO2, O3, SO2 and CO. **No station measures PM2.5.**
- 26 stations have more than 80 percent coverage for NO2 or PM10. Beylikdüzü and Mobil are below 80 percent for both.
- Several stations do not measure every pollutant. Sultangazi 1, 2 and 3 measure only PM10. Büyükada and Kandilli 1 have no NO2. Yenibosna and Üsküdar 1 have no O3. D-100 and Esenler have under 25 percent O3.
- **Mobil** is a mobile unit parked 90 m from Alibeyköy. It has 3,312 stuck PM10 hours, 1,361 stuck O3 hours and 702 negative NO2 hours. Decision: leave it out.
- Other flagged series: Sultangazi 3 PM10 (471 stuck hours), Sultangazi 1 PM10 (211 stuck hours), Sancaktepe PM10 (261 stuck hours), Kandilli 1 O3 (463 spikes).
- Station pairs closer than 2 km: Mobil and Alibeyköy (0.09 km), Üsküdar 1 and Selimiye (1.2 km), Kadıköy and Selimiye (1.5 km), Sultangazi 1 and 2 (1.7 km). Close pairs must stay in the same fold when whole stations are held out for testing.
- Possible overlap with SIM by name: Sultangazi, Ümraniye, Kağıthane, Kandilli and Arnavutköy. This is checked by location once SIM coordinates are added.

## 7. ERA5

- 95 of 95 months (January 2019 to November 2026), 69,384 hours, no missing values.
- Value ranges are physically plausible: boundary layer height 10 to 3,736 m (mean 534 m), 2 m temperature −20.5 to 41.0 °C, precipitation up to 14.8 mm per hour, surface pressure 925 to 1,044 hPa (the box includes hills).
- Accumulated fields (precipitation, solar radiation) and instantaneous fields arrive in separate files and are both complete.
- Gap: friction velocity is missing for October 2026. It is refilled or dropped as a feature.

## 8. CAMS forecasts

- 1,088 daily forecasts from 9 December 2023 to 30 November 2026, 72 hourly lead times from the 00 UTC run, 0.1° grid (12 by 26 cells over the box). No missing days. 1 to 8 December 2023 have left the rolling archive.
- Variables: PM2.5, PM10, NO2 and O3 at the surface, in µg/m³, ensemble median.

## 9. Hour label check

Mean weekday NO2 by hour, 2024 and 2025, at the municipality stations peaks at 06 UTC (09 Istanbul time) in the morning and 20 UTC in the evening. A morning traffic peak at 09 local time is expected. If the data were in UTC already, the peak would fall at 06 local time, which is too early. This supports the UTC+3 conversion. The CAMS box mean peaks at 04 UTC, but the box mean is dominated by sea and rural cells, so a station by station check is still planned.

## 10. Raw CAMS against stations (baseline preview)

CAMS forecast for tomorrow (lead 21 to 44 hours, Istanbul day), nearest grid cell, daily means, 2024 and 2025, municipality stations. Median over stations:

| Pollutant | Observed mean | CAMS mean | Bias (CAMS minus observed) | RMSE | Correlation |
|---|---|---|---|---|---|
| NO2 | 34.7 | 21.9 | −16.6 | 21.4 | 0.67 |
| O3 | 30.9 | 61.1 | +33.4 | 35.5 | 0.69 |
| PM10 | 32.2 | 23.8 | −7.8 | 16.6 | 0.66 |

Interpretation. A 10 km grid smooths traffic hot spots, so CAMS underestimates NO2 at urban stations. Near roads, fresh nitric oxide from traffic removes ozone, a process the grid cannot resolve, so CAMS overestimates O3. The day to day timing is captured (correlation about 0.7) while the level is wrong. This pattern is what a station level statistical correction can fix, and it sets the bar for step 5.

Stations with very low correlation need a closer look before training: Selimiye NO2 (0.19), Çatladıkapı NO2 (0.15), Yenibosna PM10 (0.13), Sultangazi 3 PM10 (0.17). D-100 is a roadside station and its PM10 is 62 µg/m³ above CAMS on average, so it is not representative of a district.

## 11. What this means for the pilots

- **Ümraniye** is well covered: SIM Ümraniye for PM2.5, PM10 and NO2, and İBB Ümraniye 1 for NO2, O3 and PM10, which CAMS tracks well (PM10 r 0.76, NO2 r 0.73).
- **Sultangazi** depends on the SIM station for PM2.5, NO2 and O3. The three İBB Sultangazi stations add PM10 only, and Sultangazi 3 should be left out.

## 12. Open items

- Add coordinates for SIM stations and confirm overlaps with İBB by location.
- Station level hour check against CAMS.
- Refill friction velocity for October 2026.
- Remove zero runs, negative values and stuck periods in a cleaning step before training (step 5).

## Sources

- Istanbul Metropolitan Municipality open data portal, air quality station measurement web service: https://data.ibb.gov.tr
- ERA5 hourly data on single levels: https://cds.climate.copernicus.eu/datasets/reanalysis-era5-single-levels
- CAMS European air quality forecasts: https://ads.atmosphere.copernicus.eu/datasets/cams-europe-air-quality-forecasts

- National Air Quality Monitoring Network, station data download: https://sim.csb.gov.tr/STN/STN_Report/StationDataDownloadNew
- Quality control ideas follow the homogeneity testing approach from the course notes "MTO 311E" (cited by title only).
