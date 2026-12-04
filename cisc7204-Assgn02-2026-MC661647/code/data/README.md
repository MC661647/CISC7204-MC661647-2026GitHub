# Data Dictionary & Provenance (`data/`)

All modules downstream of `src/pair14/clean.py` read the processed tables documented below. Raw upstream files (`68` files, `393.23 MB`) are pinned by SHA-256 digest in `checksums.sha256` and `raw_manifest.json`.

## 1. Official Open Data Sources (Open Government Licence v3.0)

| ID | Dataset | Publisher | Coverage | Canonical Source URL |
|---|---|---|---|---|
| **S1** | Population-Weighted Annual Mean $\text{PM}_{2.5}$ by Local Authority | DEFRA UK-AIR (MAAQ / PCM) | 2013–2024 (12 CSVs) | `https://uk-air.defra.gov.uk/data/pcm-data` |
| **S2** | 1 km × 1 km Modelled Background Grids ($\text{NO}_2$, $\text{PM}_{10}$, $\text{PM}_{2.5}$) | DEFRA UK-AIR (PCM) | 2013–2024 (36 CSVs) | `https://uk-air.defra.gov.uk/data/pcm-data` |
| **S3** | Respiratory Disease, Public Health Outcomes & Wider Determinants | OHID Fingertips API | 2013/14–2024/25 | `https://fingertips.phe.org.uk/profile/inhale/data` |
| **S4** | London Air Quality Network (LAQN) Annual Station Objectives | Imperial College ERG | 2013–2024 (163 sites) | `https://api.erg.ic.ac.uk/AirQuality/Information/MonitoringSites/GroupName=London/Json` |
| **S5** | Land Area and Population Density, Ward and Borough | Greater London Authority / ONS | 2013–2024 | `https://data.london.gov.uk/dataset/land-area-and-population-density-ward-and-borough-e1zp8` |
| **S6** | Statistical GIS Boundary Files for London (`EPSG:27700`) | GLA / Ordnance Survey | 33 authorities | `https://data.london.gov.uk/dataset/statistical-gis-boundary-files-for-london-20od9` |

No individual patient data is accessed; all health series are aggregate public statistics released under the UK Open Government Licence v3.0.

## 2. Master Panel Schema (`processed/london_air_health.csv`, 396 rows × 44 columns)

| Column | Type | Unit / Coding | Source & Notes |
|---|---|---|---|
| `gss_code` | string | `E09000001`–`E09000033` | 9-character ONS Government Statistical Service code |
| `year` | int | `2013`–`2024` | Calendar year (matched to NHS financial year start `YYYY/YY+1` for admissions) |
| `borough_name` | string | Authority name | Canonical ONS name (`City of Westminster` 2013–2015 normalized to `Westminster`) |
| `zone` | string | `Inner London` / `Outer London` | Statutory ONS Inner (`14` incl. City; `13` analytic) vs Outer (`19`) classification |
| `inner_london` | int | `1` = Inner, `0` = Outer | Binary indicator derived from `ONS_INNER == 'T'` |
| `icb_code` | string | `QMJ`, `QMF`, `QRV`, `QKK`, `QWE` | Parent NHS Integrated Care Board code |
| `land_area_km2` | float | $\text{km}^2$ | Inland land area (`(HECTARES - NONLD_AREA) / 100`) |
| `pm25_popw_total` | float | $\mu\text{g/m}^3$ | DEFRA population-weighted annual mean total $\text{PM}_{2.5}$ (primary exposure) |
| `pm25_popw_anth` | float | $\mu\text{g/m}^3$ | DEFRA population-weighted anthropogenic (human-made) $\text{PM}_{2.5}$ |
| `pm25_popw_nonanth` | float | $\mu\text{g/m}^3$ | DEFRA non-anthropogenic background $\text{PM}_{2.5}$ |
| `no2_grid_mean` | float | $\mu\text{g/m}^3$ | Spatial mean of DEFRA 1 km × 1 km $\text{NO}_2$ centroids inside borough (`1,577` cells across London) |
| `no2_grid_max` | float | $\mu\text{g/m}^3$ | Maximum 1 km cell annual $\text{NO}_2$ concentration within borough |
| `pm10_grid_mean` | float | $\mu\text{g/m}^3$ | Spatial mean of DEFRA 1 km × 1 km gravimetric $\text{PM}_{10}$ centroids |
| `pm25_grid_mean` | float | $\mu\text{g/m}^3$ | Unweighted spatial mean of DEFRA 1 km × 1 km $\text{PM}_{2.5}$ centroids |
| `population_gla` | float | Residents | Mid-year / GLA borough resident population |
| `pop_density_km2` | float | $\text{persons/km}^2$ | Resident population per square kilometre |
| `log_pop_density` | float | $\ln(\text{persons/km}^2)$ | Natural log of population density |
| `imd_2019_score` | float | Index score | English Indices of Deprivation 2019 score (`OHID IID 93553`, higher = more deprived) |
| `imd_2025_score` | float | Index score | English Indices of Deprivation 2025 score (`OHID IID 94240`) |
| `smoking_prev_pct` | float | `%` | Adult (`18+`) current smoking prevalence from Annual Population Survey (`OHID IID 92443`) |
| `copd_adm_dsr_100k` | float | per `100,000` | Emergency hospital admissions for COPD aged `35+`, directly age-standardised (`OHID IID 92302`, `2013/14`–`2023/24`) |
| `child_asthma_adm_100k` | float | per `100,000` | Hospital admissions for asthma aged `<19` (`OHID IID 90810`, `2013/14`–`2024/25`) |
| `child_lrti_adm_10k` | float | per `10,000` | Emergency admissions for lower respiratory tract infections aged `0–4` (`OHID IID 94195`, `2013/14`–`2024/25`) |
| `resp_mort_dsr_100k` | float | per `100,000` | All-age mortality rate from respiratory disease, directly age-standardised (`OHID IID 93963`, `2013`–`2024`) |
| `is_analytic_borough` | bool | `True` (`32`), `False` (`City`) | `False` for `E09000001` where OHID suppresses clinical admission/mortality denominators |
| `covid_regime` | int | `1` in `2020–2021`, else `0` | Pandemic structural-break indicator |
