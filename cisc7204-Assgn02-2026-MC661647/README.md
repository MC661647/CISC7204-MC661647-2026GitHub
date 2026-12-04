# Assignment 02 - Air Quality and Public Health in Greater London (2013-2024)

CISC7204 Data Science and Data Visualisation, Class K, Pair 14.

- Katherine Ao Kit I (MC660004)
- Tom Ho Man Hou (MC661647)

An empirical twelve-year panel investigation into ambient PM2.5, NO2 and PM10
against respiratory hospital admissions across Greater London authorities,
accompanied by an interactive Plotly Dash explorer and a reproducible pipeline.

## What is where

| Path | Contents |
|---|---|
| `deliverables/` | Final report PDF and DOCX, slide deck, demo walkthrough script, submission archive (ZIP), cleaned dataset, `checksums.sha256` |
| `code/` | Unpacked archive: `src/pair14/`, `src/scripts/`, `notebooks/` (01-06, executed), `dashboard/`, `data/`, `figures/` (12 figures plus JSON provenance sidecars), `outputs/`, `tests/` |

The ZIP in `deliverables/` is the package as submitted. `code/` is the same
content unpacked so that files can be read without downloading.

## Reproduce

```bash
python -m pip install -r code/requirements.txt
python code/run_all.py --stage smoke      # offline synthetic fixture, ~20 s
python code/run_all.py --stage pipeline   # rebuild tables, metrics and 12 figures
python -m pytest code/tests -q            # contract and empirical-pinning suite
python code/dashboard/app.py              # Dash explorer on http://127.0.0.1:8050
```

## Main findings

- Population-weighted annual mean PM2.5 across the 32 boroughs fell 36.9%, from
  14.11 ug/m3 in 2013 to 8.91 ug/m3 in 2024; 1 km grid NO2 fell 39.3%, from
  29.00 to 17.59 ug/m3.
- Every London borough cleared the 10 ug/m3 UK Environment Act target by
  2023-2024, but none of the 33 authorities met the WHO 2021 guideline of
  5.0 ug/m3.
- Borough fixed effects absorb PM2.5 (regional secondary aerosol moves in
  lockstep across boroughs) while locally emitted traffic NO2 survives:
  +8.97 COPD admissions per 100,000 per +1 ug/m3 NO2 (p = 0.001).
- 2020 is a structural break: respiratory admissions fell 3-4 times faster than
  pollution, which inflates naive 2013-2024 correlations.

## Data and licensing

Upstream sources: DEFRA UK-AIR, OHID Fingertips, Greater London Authority,
Imperial College ERG LondonAir, ONS Geography. Crown copyright, used under the
Open Government Licence v3.0. Raw files are not redistributed; see
`code/data/raw_manifest.json` for URLs and digests.
