# Validation & Visualisation Standards (`docs/standards/`)

## 1. Statistical & Provenance Contracts
- **Zero silent imputation:** Suppressed OHID clinical cells (`City of London E09000001` and single secondary-suppressed cells) stay `NaN`; `clean.validate_panel` raises immediately if `E09000001` carries a numeric clinical rate.
- **Full-column-rank check:** Every regression design matrix in `models.py` and `sensitivity.py` passes `assert_full_rank()` (`np.linalg.matrix_rank(X) == X.shape[1]`) before estimation.
- **Strict JSON & SHA-256 provenance:** All metric files use `json.dumps(..., allow_nan=False)` and embed SHA-256 hashes of `london_air_health.csv`, `project.yaml`, `defra_la_crosswalk.csv`, and downstream CSV tables.
- **Namespace isolation:** `PAIR14_MODE=sample` writes exclusively under `data/sample/`, `outputs/*/sample/`, and `figures/sample/`.

## 2. Visualisation Rules (Cleveland & McGill, 1984; Okabe–Ito, 2008)
- **Perceptual hierarchy:** Position along a common scale > length from zero > area > colour hue.
- **No dual y-axes:** Multi-unit time series (`µg/m³` vs `DSR per 100,000`) are indexed to a common `2013 = 100` baseline on a single axis (`Figure 01B`) rather than plotted on manipulable dual vertical scales.
- **Spread alongside centre:** Temporal pollutant charts (`Figure 02`) show borough median, interquartile range (`p25–p75`), and `p10–p90` bands; dashboard KPIs always pair the median beside the mean.
- **Accessible colour:** Categorical series use the Okabe–Ito colorblind-safe palette; sequential Choropleths use monotonic `YlOrRd` / `Viridis` ramps.
