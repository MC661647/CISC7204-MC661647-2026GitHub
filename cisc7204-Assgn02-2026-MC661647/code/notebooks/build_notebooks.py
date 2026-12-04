"""Build and optionally execute the 6 narrative Jupyter notebooks in clean kernels.

    python notebooks/build_notebooks.py            # write .ipynb files
    python notebooks/build_notebooks.py --execute  # write and run in fresh Python 3 kernels

Following the CISC7204 reproducibility rule: all computation lives in `src/pair14`;
each notebook narrates the methodological reasoning, prints audited tables, and embeds
the generated figures so numbers in the notebooks, report, and slides never drift.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

HERE = Path(__file__).resolve().parent

PREAMBLE = """\
import sys
from pathlib import Path

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
from IPython.display import Image, display
from pair14 import clean, config, io, models, sensitivity, spatial, temporal

pd.set_option("display.width", 130)
pd.set_option("display.max_columns", 30)

def show(fig_name: str):
    p = config.figures_dir() / fig_name
    display(Image(filename=str(p)))
    return p

print(config.summarise())"""


def md(text: str) -> tuple[str, str]:
    return "markdown", text.strip()


def code(text: str) -> tuple[str, str]:
    return "code", text.strip()


NOTEBOOKS: list[dict] = [
    {
        "name": "01_Data_Acquisition_And_Audit",
        "cells": [
            md("""
# 01 · Data Acquisition, Harmonisation, and Administrative Audit

**Course:** CISC7204 Data Science and Data Visualisation · **Pair 14:** Katherine Ao Kit I (`MC660004`) & Tom Ho Man Hou (`MC661647`)

**Question.** What do official UK public health and environmental portals actually publish at the Greater London borough scale for 2013–2024, and where do administrative boundaries diverge from a naive proposal?

Three real-world discoveries shape every downstream stage:
1. **NHS vs. Borough Geography Split:** All-ages aggregate `Emergency hospital admissions for respiratory disease` (OHID `IID=93575`) is published only for NHS clinical geographies (London's 5 Integrated Care Boards and London NHS Region), whereas at the London Borough (`E09`) scale OHID publishes three age-specific respiratory hospital admission cohorts (`IID=92302` COPD 35+ DSR, `IID=90810` Paediatric Asthma <19, `IID=94195` Child LRTI 0–4) plus all-age respiratory mortality (`IID=93963`).
2. **City of London (`E09000001`) Small-Population Suppression:** Across all clinical admission and mortality indicators, OHID suppresses the City of London (~9,000–11,000 residents), leaving **exact N = 32 analytic London Boroughs** (`384` borough-years). Suppressed cells remain `NaN` and are never imputed as zero.
3. **DEFRA Code & Naming Shifts:** DEFRA Local Authority PM2.5 files used UWE numeric codes (`326`–`358`) in 2013–2020 (naming code `358` *City of Westminster* in 2013–2015 and *Westminster* in 2016–2020) before switching to 9-character ONS GSS codes (`E09000001`–`E09000033`) in 2021–2024.
"""),
            code(PREAMBLE),
            md("## 1.1 Structural & Cross-Source Reconciliation Audit"),
            code("""
panel = io.load_panel()
audit = clean.validate_panel(panel, label=f"panel_{config.mode()}")
pd.Series(audit, name="verified_value").to_frame()"""),
            md("## 1.2 Annual Panel Summary (32 Analytic Boroughs, 2013–2024)"),
            code("""
clean.summarise_by_year(panel).round(2)"""),
            md("## 1.3 NHS London Region All-Ages Respiratory Admissions (`IID=93575`)"),
            code("""
icb = io.load_icb()
icb[(icb["geography_level"] == "NHS_Region") & (icb["indicator_id"] == 93575)][
    ["year", "time_period", "dsr_100k", "admissions_count", "population"]
].sort_values("year").round(2)"""),
        ],
    },
    {
        "name": "02_Spatial_And_Temporal_EDA",
        "cells": [
            md("""
# 02 · Spatial Inequality, Sensor Validation, and WHO Compliance

**Question.** How did ambient PM2.5 and NO2 evolve across Greater London between 2013 and 2024, how well do DEFRA 1 km modelled grids align with physical London Air Quality Network (LAQN) monitors, and how wide is the Inner-vs-Outer London health divide?
"""),
            code(PREAMBLE),
            md("## 2.1 Coordinated Dual-Panel Spatial & Temporal Overview"),
            code("""
show("01_dual_choropleth_timeseries.png")"""),
            md("## 2.2 WHO 2021 Guideline vs. UK Statutory Limit Compliance"),
            code("""
panel = io.load_panel()
temporal.who_compliance_by_year(panel)"""),
            code("""
show("02_pollution_trajectories_who.png")"""),
            md("## 2.3 Physical LAQN Monitoring Stations vs. DEFRA Modelled Grids"),
            code("""
laqn = io.load_laqn()
val = spatial.laqn_vs_defra_validation(panel, laqn)
print("Urban Background NO2 r vs DEFRA 1km grid:", round(val["bg_no2_pearson_r"], 3))
print("Urban Background PM2.5 r vs DEFRA pop-weighted:", round(val["bg_pm25_pearson_r"], 3))
show("03_roadside_vs_background_laqn.png")"""),
            md("## 2.4 Inner vs. Outer London & Deprivation Gradient"),
            code("""
spatial.inner_outer_comparison(panel).round(3)"""),
            code("""
spatial.deprivation_tertiles(panel).round(2)"""),
            code("""
show("04_inner_outer_gradient.png")"""),
        ],
    },
    {
        "name": "03_Correlation_And_Confounding",
        "cells": [
            md("""
# 03 · Bivariate Correlation Inference & Ecological Confounding

**Question.** Across Greater London borough-years, how strongly do ambient pollutant concentrations correlate with respiratory hospital admissions, and why do chronic/asthma endpoints diverge from early-childhood infectious admissions?

Confidence intervals resample **whole borough histories** (`G = 32` clusters) rather than treating repeated annual observations of the same borough as independent draws.
"""),
            code(PREAMBLE),
            md("## 3.1 Full-Panel Borough-Clustered Correlations (2013–2024)"),
            code("""
panel = io.load_panel()
corr_full = models.correlation_matrix_table(panel, exclude_covid=False)
corr_full[["x", "y", "n_obs", "pearson_r", "pearson_ci_low", "pearson_ci_high", "spearman_rho"]].round(3)"""),
            md("## 3.2 Ex-COVID Correlations (Excluding 2020–2021 Pandemic Years)"),
            code("""
corr_exc = models.correlation_matrix_table(panel, exclude_covid=True)
corr_exc[["x", "y", "n_obs", "pearson_r", "pearson_ci_low", "pearson_ci_high", "spearman_rho"]].round(3)"""),
            code("""
show("05_bivariate_correlations.png")"""),
            md("## 3.3 Decomposing the 2020–2021 COVID-19 Structural Break"),
            code("""
icb = io.load_icb()
brk = temporal.covid_structural_break(panel, icb)
brk["regime_table"].round(2)"""),
            code("""
show("06_covid_structural_break.png")"""),
        ],
    },
    {
        "name": "04_Panel_Regression_And_Lags",
        "cells": [
            md("""
# 04 · Panel Regression, Fixed Effects, GLM Rates, and Lagged Exposure

**Question.** Does the positive pollution–admission association survive adjustment for socioeconomic deprivation (IMD), smoking prevalence, population density, urban zone, COVID-19 regime, and borough/year fixed effects?

**Key atmospheric-econometric finding:** Because PM2.5 is a regionally transported secondary aerosol, annual PM2.5 fluctuations move nearly in lockstep across all 32 London boroughs; adding Borough + Year Fixed Effects (`M4`) absorbs >95% of PM2.5 variation and inflates its clustered standard error fourfold (`3.82 -> 15.84`). By contrast, locally emitted traffic **NO2** varies across boroughs over time (Central/Inner ULEZ rollouts) and **retains a statistically significant within-borough slope (`M3`: +8.97 COPD DSR per +1 µg/m³ NO2, p = 0.001)**.
"""),
            code(PREAMBLE),
            md("## 4.1 Progressive Panel Specifications (`M1`–`M4`) with Clustered SEs"),
            code("""
panel = io.load_panel()
copd_pm25 = models.fit_progressive_panel_models(panel, "copd_adm_dsr_100k", "pm25_popw_total")
copd_no2 = models.fit_progressive_panel_models(panel, "copd_adm_dsr_100k", "no2_grid_mean")
asthma_pm25 = models.fit_progressive_panel_models(panel, "child_asthma_adm_100k", "pm25_popw_total")
pd.concat([copd_pm25["table"], copd_no2["table"], asthma_pm25["table"]], ignore_index=True).round(4)"""),
            code("""
show("07_panel_regression_forest.png")"""),
            md("## 4.2 Quasi-Poisson / Clustered Poisson GLM Rate Models (`M5`)"),
            code("""
pd.DataFrame([
    copd_pm25["glm_rate_model"],
    copd_no2["glm_rate_model"],
    asthma_pm25["glm_rate_model"],
]).round(4)"""),
            md("## 4.3 Temporal Lag Analysis (`t`, `t-1`, `t-2`, and 2-Year Cumulative Mean)"),
            code("""
lag_df = models.fit_lag_models(panel)
lag_df.round(4)"""),
            code("""
show("08_lag_distributed_response.png")"""),
            md("## 4.4 Regression Assumption Diagnostics & VIF Check"),
            code("""
copd_pm25["vif"].round(3)"""),
            code("""
show("11_model_diagnostics.png")"""),
        ],
    },
    {
        "name": "05_COVID_Sensitivity_And_Typology",
        "cells": [
            md("""
# 05 · COVID-19 Sensitivity, Anthropogenic PM2.5, ICB Scale & Borough Typology

**Question.** Are our findings robust to dropping 2020–2021 entirely, switching from total to anthropogenic PM2.5, aggregating up to the 5 NHS Integrated Care Boards (all-ages `IID=93575`), and partitioning boroughs into exploratory environmental-health profiles?
"""),
            code(PREAMBLE),
            md("## 5.1 Multi-Window & Pollutant-Definition Sensitivity Grid"),
            code("""
panel = io.load_panel()
sens = sensitivity.covid_and_metric_sensitivity(panel)
sens[sens["outcome"] == "copd_adm_dsr_100k"].round(4)"""),
            code("""
show("09_sensitivity_covid_exclusion.png")"""),
            md("## 5.2 NHS 5-ICB Macro Cross-Check (`IID=93575` All-Ages Respiratory Admissions)"),
            code("""
icb = io.load_icb()
icb_res = sensitivity.icb_all_ages_macro_check(panel, icb)
{k: round(v, 4) if isinstance(v, float) else v for k, v in icb_res.items() if k != "icb_panel"}"""),
            md("## 5.3 Exploratory Borough Typology (`k = 3`, Refitted-Scaler Subsample ARI)"),
            code("""
typ = spatial.borough_typology(panel)
print(f"Chosen k = {typ['chosen_k']} | Silhouette = {typ['silhouette_at_chosen_k']:.3f} | 20-draw refitted ARI = {typ['subsample_ari_mean']:.3f}")
typ["cluster_summary"].round(2)"""),
            code("""
show("10_borough_typology_pca.png")"""),
        ],
    },
    {
        "name": "06_Visual_And_Statistical_Audit",
        "cells": [
            md("""
# 06 · Visual Encoding & Provenance Audit

**Question.** Does every figure in the repository exist, carry a verified SHA-256 provenance `.json` sidecar matching the active panel, and obey Cleveland & McGill's perceptual hierarchy?
"""),
            code(PREAMBLE),
            code("""
import json
from pair14 import provenance

fig_files = sorted(config.figures_dir().glob("*.png"))
rows = []
for fp in fig_files:
    sc = json.loads(fp.with_suffix(".json").read_text(encoding="utf-8"))
    provenance.check(sc)
    rows.append({
        "figure": fp.name,
        "encoding": sc.get("encoding"),
        "question_answered": sc.get("question_answered"),
        "sha256_prefix": sc.get("figure_sha256", "")[:12],
        "sidecar_verified": True,
    })
audit_df = pd.DataFrame(rows)
audit_df"""),
            code("""
show("12_dashboard_overview.png")"""),
        ],
    },
]


def build_one(spec: dict) -> Path:
    nb = nbf.v4.new_notebook()
    nb.cells = [
        nbf.v4.new_markdown_cell(src) if kind == "markdown" else nbf.v4.new_code_cell(src)
        for kind, src in spec["cells"]
    ]
    nb.metadata["kernelspec"] = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata["language_info"] = {"name": "python"}
    target = HERE / f"{spec['name']}.ipynb"
    nbf.write(nb, target)
    print(f"[built] {target.name}")
    return target


def execute_one(target: Path) -> None:
    nb = nbf.read(target, as_version=4)
    client = NotebookClient(
        nb, timeout=600, kernel_name="python3", resources={"metadata": {"path": str(HERE)}}
    )
    client.execute()
    nbf.write(nb, target)
    print(f"[executed] {target.name}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    args = parser.parse_args()
    for spec in NOTEBOOKS:
        t = build_one(spec)
        if args.execute:
            execute_one(t)
    print(f"\nCompleted {len(NOTEBOOKS)} notebooks in {HERE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
