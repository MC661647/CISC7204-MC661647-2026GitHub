# START HERE — Submission Guide (CISC7204 Class K · Pair 14)

**Project:** *Air Quality and Public Health: Investigating the Link Between Urban Air Pollution and Respiratory Hospital Admissions in Greater London (2013–2024)*  
**Pair 14 Members:** Katherine Ao Kit I (`MC660004`) · Tom Ho Man Hou (`MC661647`)  
**Version:** `1.0.0` · **Protocol:** `audit-verified-v1.0`

This archive is the **reproducible code, data, notebook, and interactive dashboard package** accompanying Pair 14's Final Report and Final Presentation Slide Deck. Every headline number in the report and slide deck is read directly from `outputs/metrics/*.json` and `outputs/tables/*.csv`, pinned by automated `pytest` assertions.

## 1. Complete Submission Deliverables

| Deliverable | File | Role |
|---|---|---|
| **Final Report (PDF & DOCX)** | `cisc7204-Class_K-Pair_14-FinalReport.pdf` / `.docx` | 10-section academic report with full methodology, diagnostics, Pair 14 individual storytelling, and manual |
| **Slide Deck (PPTX)** | `cisc7204-Class_K-Pair_14-FinalPPT.pptx` | Executive & technical presentation deck synchronised to the report tables and figures |
| **Walkthrough Script** | `DEMO_WALKTHROUGH_SCRIPT.md` | Structured narration script for live or recorded dashboard & pipeline demonstration |
| **Reproducible GitHub Archive** | `cisc7204-Class_K-Pair_14-FinalProjectArchive.zip` | Complete code, cleaned datasets (`london_air_health.csv`), 6 executed notebooks, 12 figures + sidecars, Dash app, and test suite |

## 2. Reproducing Every Result

```bash
make setup       # pip install -r requirements.txt
make smoke       # offline synthetic fixture verification (~20s, isolated under */sample/)
make pipeline    # regenerate all empirical tables, strict JSON metrics, and 12 figures (~22s)
make test        # run full pytest contract & empirical-pinning test suite
make notebooks   # rebuild and execute notebooks 01-06 in fresh Python 3 kernels
make dashboard   # launch interactive Plotly Dash explorer on http://127.0.0.1:8050
```

On Windows machines without GNU `make`, every command runs identically via `python run_all.py --stage <smoke|data|pipeline|dashboard>`.

## 3. Data Packaging & Checksum Chain

Unlike multi-gigabyte raw archives, our cleaned master analytical datasets (`data/processed/london_air_health.csv`, `london_icb_respiratory.csv`, `laqn_station_annual.csv`, and `london_boroughs_wgs84.geojson`) are compact (~2.1 MB total) and **shipped directly inside this archive**, so `python run_all.py --stage pipeline` and `python dashboard/app.py` work out of the box with zero external downloads!

The 68 upstream raw files (393.2 MB across DEFRA 1 km grids, DEFRA Local Authority files, OHID Fingertips exports, GLA demographics, and ERG LondonAir JSONs) are excluded from the `.zip` to keep the archive lightweight, while every single raw file's exact download URL and SHA-256 digest is recorded in `data/raw_manifest.json` and `data/checksums.sha256` (`python run_all.py --stage data` re-downloads and verifies them byte-for-byte).

## 4. Ten-Minute Marker Walkthrough

1. Open `notebooks/01_Data_Acquisition_And_Audit.ipynb` — see the three real administrative discoveries (NHS ICB vs. Borough split, City of London suppression, and DEFRA 2013–2015 *City of Westminster* naming shift).
2. Inspect `figures/01_dual_choropleth_timeseries.png` alongside `figures/01_dual_choropleth_timeseries.json` — our coordinated spatial-temporal visual and its cryptographic provenance sidecar.
3. Open `notebooks/04_Panel_Regression_And_Lags.ipynb` — inspect why local traffic $\text{NO}_2$ survives Borough Fixed Effects (`M3`, `p = 0.001`) whereas regional secondary $\text{PM}_{2.5}$ is absorbed by London-wide year effects.
4. Run `python -m pytest tests -v` — verify all data-contract, rank-deficiency, tamper-detection, and empirical-number tests pass.
