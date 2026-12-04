# Air Quality and Public Health in Greater London (2013–2024)

**CISC7204 · Data Science and Data Visualisation · Class K — Pair 14**  
**Authors:** Katherine Ao Kit I (`MC660004`) · Tom Ho Man Hou (`MC661647`)  
**Version:** `1.0.0` · **Protocol:** `audit-verified-v1.0`

An empirical, reproducible twelve-year panel investigation into ambient air pollutant fluctuations ($\text{PM}_{2.5}$, $\text{NO}_2$, $\text{PM}_{10}$) and respiratory hospital admission rates across Greater London authorities from 2013 to 2024, accompanied by an interactive Plotly Dash explorer.

## Headline Empirical Evidence

- **Geographic & Temporal Scope:** 33 Greater London administrative authorities (`E09000001`–`E09000033`) observed annually across 2013–2024 (`396` authority-years). Clinical regression models cover the **32 London Boroughs (`384` borough-years)** because the Office for Health Improvement and Disparities ([OHID Fingertips](https://fingertips.phe.org.uk/profile/inhale/data)) suppresses hospital admission and mortality rates in the City of London (`E09000001`, resident population ~9k–11k); suppressed cells are retained as `NaN` and never zero-imputed.
- **Substantial Pollution Decline, Persistent WHO Gap:** Across the 32 boroughs, population-weighted annual mean $\text{PM}_{2.5}$ ([DEFRA UK-AIR](https://uk-air.defra.gov.uk/data/pcm-data)) fell **36.9%** from **14.11 µg/m³** (`2013`) to **8.91 µg/m³** (`2024`; trough **8.30 µg/m³** in `2023`), while spatial 1 km grid $\text{NO}_2$ fell **39.3%** from **29.00 µg/m³** to **17.59 µg/m³**. Every London borough cleared the 10 µg/m³ UK Environment Act 2040 target by 2023–2024, yet **0 of 33 authorities** met the [WHO 2021 Air Quality Guideline](https://www.who.int/publications/i/item/9789240034228) of **5.0 µg/m³**.
- **Sensor Validation:** Borough-year Urban Background continuous monitors from the [Imperial College ERG London Air Quality Network (LAQN)](https://api.erg.ic.ac.uk/AirQuality/Information/MonitoringSites/GroupName=London/Json) (`163` distinct London stations) correlate at **$r = +0.69$** ($\text{NO}_2$, `240` borough-years) and **$r = +0.63$** ($\text{PM}_{2.5}$, `107` borough-years) against DEFRA modelled estimates.
- **Endpoint Divergence & COVID-19 Structural Break:** In 2020, hospital admissions dropped 3–4× more sharply than pollution (`-49.2%` COPD, `-58.9%` paediatric asthma, `-83.8%` infant LRTI, `-56.8%` London-wide all-ages respiratory admissions vs. `-20.9%` $\text{PM}_{2.5}$), creating mechanical upward bias in naive 2013–2024 correlations.

| Endpoint (OHID Indicator) | Pollutant | Pooled $r$ (95% Cluster CI) | Ex-COVID $r$ (excl. 2020–21) | Confounder-Adjusted Slope `M2` ($p$) | Borough FE Slope `M3` ($p$) |
|---|---|---:|---:|---:|---:|
| **COPD 35+ DSR** (`IID 92302`, /100k) | $\text{PM}_{2.5}$ (pop-weighted) | **+0.521** `[+0.46, +0.60]` | **+0.446** | **+18.15** (`p < 0.001`) | +3.95 (`p = 0.305`) |
| **COPD 35+ DSR** (`IID 92302`, /100k) | $\text{NO}_2$ (1 km grid) | **+0.548** `[+0.34, +0.76]` | **+0.504** | **+7.27** (`p = 0.047`) | **+8.97** (`p = 0.001`) |
| **Paediatric Asthma <19** (`IID 90810`, /100k) | $\text{PM}_{2.5}$ (pop-weighted) | **+0.414** `[+0.29, +0.53]` | **+0.325** | **+7.74** (`p = 0.002`) | +5.40 (`p = 0.119`) |
| **All-Age Resp. Mortality** (`IID 93963`, /100k) | $\text{PM}_{2.5}$ (pop-weighted) | **+0.474** `[+0.38, +0.58]` | **+0.398** | **+3.76** (`p < 0.001`) | +0.70 (`p = 0.505`) |
| **Child LRTI 0–4 yrs** (`IID 94195`, /10k) | $\text{PM}_{2.5}$ (pop-weighted) | **-0.241** `[-0.31, -0.17]` | **-0.503** | **-13.34** (`p < 0.001`) | -6.18 (`p < 0.001`) |

**Why $\text{NO}_2$ survives Borough Fixed Effects (`M3`) while $\text{PM}_{2.5}$ attenuates:** $\text{PM}_{2.5}$ in South-East England is dominated by regional secondary aerosols and transboundary transport, moving nearly in lockstep across all 32 boroughs each year (Two-Way FE inflates the $\text{PM}_{2.5}$ clustered SE fourfold from `3.82` to `15.84`). Locally emitted road-transport $\text{NO}_2$ fell faster in Central/Inner ULEZ boroughs than in Outer boroughs, preserving within-borough statistical leverage (`+8.97` COPD admissions per 100,000 per `+1 µg/m³` $\text{NO}_2$, `p = 0.001`).

## Quick Start

```bash
python3 -m pip install -r requirements.txt
python3 run_all.py --stage smoke      # offline synthetic fixture check (~20s)
python3 run_all.py --stage pipeline   # rebuild all empirical tables, metrics & 12 figures
python3 -m pytest tests -q            # run automated verification suite
python3 dashboard/app.py              # launch interactive Dash explorer at http://127.0.0.1:8050
```

To regenerate and execute all six narrative Jupyter notebooks in clean Python 3 kernels:

```bash
python3 notebooks/build_notebooks.py --execute
```

## Repository Structure

| Path | Contents |
|---|---|
| `src/pair14/` | Core Python package: `config`, `schema`, `provenance`, `io`, `clean`, `spatial`, `temporal`, `models`, `sensitivity`, `synth`, `viz` |
| `src/scripts/` | Stage CLI entry points (`00_make_sample.py` through `06_figures.py`) |
| `notebooks/` | Six clean-kernel executed Jupyter notebooks (`01`–`06`) + `build_notebooks.py` |
| `dashboard/` | Interactive Plotly Dash web application (`app.py`, `data_access.py`, `captions.py`) |
| `data/` | Processed `london_air_health.csv`, NHS ICB & LAQN tables, GeoJSON boundaries, `checksums.sha256`, and `data/README.md` |
| `figures/` | Twelve 220-DPI publication figures, each paired with a SHA-256 `.json` provenance sidecar |
| `outputs/` | Empirical CSV tables (`outputs/tables/`) and strict RFC-8259 JSON metrics (`outputs/metrics/`) |
| `docs/` | `codebook.md` and `docs/standards/` (`validation.md`, `viz-guidelines.md`, `code-style.md`, `naming-conventions.md`) |
| `config/` | `project.yaml`, `defra_la_crosswalk.csv`, and `reference_snapshots.json` |
| `tests/` | `pytest` contract, rank-deficiency, tamper-detection, dashboard, and empirical-pinning tests |

## Licence & Attribution

Code is released for academic portfolio assessment in CISC7204 (University of Macau). Public datasets from DEFRA UK-AIR, OHID Fingertips, Greater London Authority, Imperial College ERG LondonAir, and ONS Geography are Crown copyright and used under the **Open Government Licence v3.0**.
