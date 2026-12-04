# Codebook & Methodological Specification — Greater London Air Quality & Health

**CISC7204 · Class K — Pair 14 · Version 1.0.0 · Protocol `audit-verified-v1.0`**

This codebook defines the populations, administrative crosswalks, derived variables, statistical estimators, and interpretive guardrails governing every figure and table in Pair 14's submission.

## 1. Row Populations & Suppression Rules

| Population | Rows | Authorities | Years | Definition & Role |
|---|---:|---:|---:|---|
| **Geographic frame** | `396` | `33` (`E09000001`–`E09000033`) | `2013–2024` | All 32 London Boroughs + City of London; used for pollution compliance and Choropleth fills |
| **Analytic borough panel** | `384` | `32` (`E09000002`–`E09000033`) | `2013–2024` | Primary health-exposure panel (`City of London` excluded due to OHID small-number suppression) |
| **COPD regression universe** | `352` | `32` | `2013–2023` | Complete balanced panel for `IID=92302` (`2024/25` COPD 35+ LA release not yet published by OHID) |
| **Paediatric asthma universe** | `383` | `32` | `2013–2024` | `383/384` cells non-null (`1` secondary small-count suppression cell retained as `NaN`) |
| **Ex-COVID sensitivity panel** | `320` (`288` COPD) | `32` | `2013–19, 2022–24` | Analytic panel with `2020–2021` pandemic years removed |
| **NHS ICB macro panel** | `60` | `5` London ICBs | `2013–2024` | `QMJ`, `QMF`, `QRV`, `QKK`, `QWE` × 12 years for all-ages respiratory admissions (`IID=93575`) |

## 2. Three Real-World Data Audits Resolved in Code

1. **Administrative Boundary Mismatch (`NHS ICB` vs `Local Authority`):** OHID's aggregate *Emergency hospital admissions for respiratory disease* (`IID=93575`) is published only for NHS clinical geographies (`ICB`, `Sub-ICB`, `NHS Region`), not London Boroughs. Rather than interpolating clinical commissioning data across non-coterminous borough lines, we analyse OHID's three true borough-level respiratory admission cohorts (`COPD 35+`, `Paediatric Asthma <19`, `Child LRTI 0–4`) alongside `All-Age Respiratory Mortality`, and perform an explicit 5-ICB population-weighted cross-check on `IID=93575`.
2. **DEFRA Code & Name Evolution (`2013–2024`):** DEFRA `popwmpm25` files used numeric UWE Local Authority codes (`326`–`358`) in `2013–2020` before adopting ONS GSS codes (`E09000001`–`E09000033`) in `2021–2024`, and recorded code `358` as `"City of Westminster"` in `2013–2015` vs `"Westminster"` in `2016–2020`. `config/defra_la_crosswalk.csv` and `clean.norm_borough_name()` reconcile all `396/396` rows and cross-verify `2018–2024` values against OHID PHOF `IID=93867` (max absolute discrepancy `0.00005 µg/m³`).
3. **Temporal Alignment (`Calendar Year` vs `NHS Financial Year`):** DEFRA models calendar years (`1 Jan–31 Dec YYYY`), whereas NHS Hospital Episode Statistics (HES) report financial years (`1 Apr YYYY–31 Mar YYYY+1`, a 9-month contemporaneous overlap plus Jan–Mar winter quarter). Lag 1 (`t-1`) and 2-year cumulative mean (`0.5*(X_t + X_{t-1})`) specifications explicitly test sensitivity to this boundary offset.

## 3. Model Specifications & Reference Coding

- **Clustered Inference:** All OLS (`M1`–`M4`) and Poisson GLM (`M5`) standard errors are clustered at the borough level (`cov_type="cluster"`, `G = 32` borough clusters) to account for within-borough serial correlation (`Durbin–Watson = 0.60` in pooled `M2`).
- **Reference Levels:** `zone = Outer London` (`inner_london = 0`), `covid_regime = 0` (`non-pandemic`), `year = 2013`.
- **Subsample Typology Stability:** Exploratory $k$-means (`k = 3`, silhouette `0.287`) is evaluated across `20` random `80%` borough draws with `StandardScaler` refitted inside each draw (`mean ARI = 0.953`). Clusters describe continuous regions of urban-environmental feature space, not discrete causal categories.
