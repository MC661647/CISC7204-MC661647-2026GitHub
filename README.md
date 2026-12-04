# CISC7204 Assignment Artefacts - MC661647

Assignment work for **CISC7204 Data Science and Data Visualisation**
(University of Macau), kept separate from the Semester Project product.

Assignments 01 and 02 are **alternatives**: only one is submitted. This
repository holds **Assignment 02**.

| Path | Contents |
|---|---|
| `cisc7204-Assgn02-2026-MC661647/deliverables/` | Final report (PDF and DOCX), slide deck (PPTX), dashboard walkthrough script, the complete reproducible archive (ZIP), the cleaned dataset, and package checksums |
| `cisc7204-Assgn02-2026-MC661647/code/` | The same archive unpacked: `src/`, six executed notebooks, twelve publication figures with provenance sidecars, the Dash application, `outputs/`, `tests/` |

## Assignment 02 - Air quality and respiratory health in Greater London

Pair 14: Katherine Ao Kit I (MC660004) and Tom Ho Man Hou (MC661647).
A twelve-year panel (2013-2024) linking PM2.5, NO2 and PM10 to respiratory
hospital admissions across 33 Greater London authorities, with a reproducible
pipeline and an interactive Dash explorer.

Start with [`cisc7204-Assgn02-2026-MC661647/README.md`](cisc7204-Assgn02-2026-MC661647/README.md).

## Links

- Portfolio: <https://mc661647.github.io>
- Semester project: <https://github.com/MC661647/cisc7204-Class_K-Team_01-FinalProject>

## Note on data

Raw upstream sources (DEFRA grids, OHID Fingertips exports, GLA demographics) are
not redistributed here. Every upstream file's URL and SHA-256 digest is recorded
in `code/data/raw_manifest.json` and `code/data/checksums.sha256`, and
`python run_all.py --stage data` re-downloads and verifies them. The cleaned
analytical tables (~2.1 MB) ship inside the archive so the pipeline and dashboard
run without any download.
