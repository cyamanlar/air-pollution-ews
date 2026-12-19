# Step 1: Source review note

Date: 13 December 2026. Status: done. This repository is public. Sources are cited by title only and no course material is copied here.

## What was reviewed

| Source | What it is |
|---|---|
| MIT course notes | MIT 6.S891 / 12.S992 / 6.S893 "AI for Climate Action", Spring 2026. Lecture slides and assigned readings. |
| ITU course notes | ITU Department of Meteorological Engineering course notes (MTO courses) and the textbooks used in them. |

## Short verdict

The ITU course notes and textbooks give us the **physics** of why Istanbul pollution episodes happen (shallow boundary layer, inversions, low wind) and the **data checking methods** we need for the audit. The MIT course gives us the **ML discipline**: fair baselines, distribution shift, uncertainty, humans in the loop and a pathway to impact. Neither source contains an air quality dataset, a health study, or an Istanbul case study. Those still have to come from outside.

## Most useful sources

### ITU course notes and textbooks (atmospheric science)

1. **MTO 426E Micrometeorology, lecture notes 1 to 3**, and the textbook **Arya, S. P. (2001). Introduction to Micrometeorology, 2nd ed. Academic Press.**
   - The notes state that most air pollution is dispersed, deposited and transformed inside the boundary layer.
   - They explain mixing height, the capping inversion, the stable night layer and the residual layer, and note that mixing height is very important for air quality work.
   - **Use:** this is the scientific core of our feature set. Features to build: boundary layer height (ERA5 `blh`), 10 m wind speed, a stability index (for example T850 minus T2m, or a Richardson number proxy), a night time inversion flag, and hour of day.
2. **MTO214 Atmospheric Thermodynamics, chapter on atmospheric statics and vertical stability.** **Use:** stability and lapse rate definitions for the model card.
3. **MTO 311E course notes on homogeneity and trend analysis, harmonic analysis and smoothing.**
   - Covers the SNHT, Buishand range, Pettitt and Von Neumann ratio tests for breaks in station records (sensor swaps, relocations).
   - **Use:** step 4 data audit. Run break tests on each Istanbul station series before training. Harmonic analysis gives a clean way to model daily and weekly cycles.
4. **MTO 252E Climatology and MTO344E / MTO 322E Synoptic Meteorology course notes**, with **Holton, J. R. and Hakim, G. J. (2012). An Introduction to Dynamic Meteorology, 5th ed. Academic Press.**
   - Synoptic notes cover anticyclones, fronts and advection.
   - **Use:** the idea of a "synoptic regime" feature (stagnant high pressure versus frontal passage). Our ERA5 pipeline will use standard open tools (xarray, MetPy).
5. **MTO254 Climate Science course notes on wind climatology.** **Use:** a wind rose per station in the data audit, to show which wind directions bring polluted air to each pilot district.
6. **MTO313 Remote Sensing course notes.** **Use:** background only, if we later add Sentinel 5P NO2 as a feature.
7. **Ahrens, C. D. Meteorology Today. Cengage.** **Use:** plain language explanations of inversions and smog for the dashboard and pitch.

Not relevant: aviation meteorology, engineering ethics (general only), space environment, hydrology, energy meteorology, planetary atmospheres.

### MIT course notes and readings (AI and problem framing)

1. **Bodnar, C. et al. Aurora: A Foundation Model of the Atmosphere (course reading).** The most directly relevant paper in either source. Aurora is fine tuned on CAMS analysis and makes 5 day air pollution forecasts at 0.4 degrees that match or beat CAMS on 74% of targets. It also lists why this is hard: CAMS data starts in 2015, changes with model upgrades, and pollutant values are skewed and sparse.
   - **Use:** it confirms our choice to start from CAMS and correct it locally, rather than build a global model. It is also a strong related work line for the pitch. Our gap: Aurora works at about 40 km, and we work at station and district level with health thresholds.
2. **Lecture "Benchmarks and Evaluation".** Fair comparisons, ablations, and metrics for imbalanced data (accuracy looks good when rare events are missed).
   - **Use:** step 5 and 6 rules. Compare the ML model against persistence and raw CAMS under the same split. Score alerts with hit rate, false alarm ratio and CSI, not only RMSE, because bad air days are rare.
3. **Lecture "Data-Centric Research"**, with readings **Koh, P. W. et al. WILDS: A Benchmark of in-the-Wild Distribution Shifts** and **Beucler, T. et al. Climate-invariant machine learning (Science Advances).**
   - Choose inputs with real physical meaning, handle gaps and sampling bias, and test on data from a different period or place.
   - **Use:** split by time (train on early years, test on the latest winter), and also hold out whole stations to check if the model works in districts it has not seen.
4. **Readings Brettin, A. E. and Zanna, L. Estimation of temperature and precipitation uncertainties using quantile neural networks**, and **Poisot, T. Conformal prediction quantifies the uncertainty of species distribution models.**
   - **Use:** give a range, not a single number. A warning can then say "likely unhealthy" with a stated confidence, which clinicians and users will ask about.
5. **Lectures "Active learning, testing, measurement, and inference" and "Interpretability and Decision Support".**
   - **Use:** the model may abstain when unsure, and the clinician partner reviews alert wording. SHAP style explanations let us say "high because of low wind and a shallow boundary layer".
6. **Lectures "Pathway to Impact" and "Application Driven Innovation in ML"**, with reading **Rolnick, D. et al. (2024). Application-Driven Innovation in Machine Learning (ICML).**
   - Good benchmark scores are not impact. Map stakeholders, involve partners early, and plan deployment and downstream effects.
   - **Use:** the structure for step 11 (presentation) and for the key question "who will use this and how do you know it helps".
7. **Lectures on data assimilation, super-resolution and downscaling, and emulators.**
   - **Use:** background for explaining why we use model output statistics (bias correction) and not dynamical downscaling at first. WRF stays an optional test, which matches the current plan.
8. **Lecture "Impacts, Adaptation, and Vulnerability"** and reading **GPAI (2021). Climate Change and AI: Recommendations for Government Action.** Early warning systems are listed as a recognised adaptation option. **Use:** one framing sentence for the pitch.

Not relevant: power grid, energy markets, biodiversity and ocean topics.

## Gaps (still needed from outside these sources)

- Istanbul station data (Ministry of Environment network, IBB) and CAMS and ERA5 downloads.
- Health evidence on PM2.5, NO2 and asthma or COPD, and evidence on whether alerts change behaviour.
- A clinician to review alert levels and wording.
- An Istanbul episode study (for example a winter inversion event) to show in the demo.

## What this means for the next steps

- Step 4 (data audit): station inventory, gap and break tests (MTO 311E methods), seasonal wind roses.
- Step 5 (baselines): persistence and raw CAMS, scored with the same metrics (MIT evaluation lecture).
- Step 6 (model): CAMS plus ERA5 boundary layer features, time based split, quantile output, and an ablation that removes the meteorology features to prove they add value.
