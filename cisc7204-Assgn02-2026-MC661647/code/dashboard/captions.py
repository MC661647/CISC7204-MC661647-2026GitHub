"""Dynamic KPI & honest methodological caption builders for the Dash Explorer."""

from __future__ import annotations

import sys
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pair14 import clean, schema  # noqa: E402


def kpi_summary(
    df_slice: pd.DataFrame,
    pollutant: str = "pm25_popw_total",
    outcome: str = "copd_adm_dsr_100k",
) -> dict[str, str]:
    if df_slice.empty:
        return {
            "headline": "No records match the current filter selection.",
            "pollutant_kpi": "n/a",
            "outcome_kpi": "n/a",
            "corr_kpi": "n/a",
            "who_kpi": "n/a",
        }
    ana = clean.analytic_panel(df_slice)
    p_meta = schema.POLLUTANT_META[pollutant]
    o_meta = schema.OUTCOME_META[outcome]

    p_med = float(ana[pollutant].median()) if not ana.empty else np.nan
    p_mean = float(ana[pollutant].mean()) if not ana.empty else np.nan
    o_valid = ana[outcome].dropna()
    o_med = float(o_valid.median()) if not o_valid.empty else np.nan
    o_mean = float(o_valid.mean()) if not o_valid.empty else np.nan

    pair = ana[[pollutant, outcome]].dropna()
    r_val = float(pair[pollutant].corr(pair[outcome])) if len(pair) >= 4 else np.nan
    exceed_who = float(100.0 * (df_slice[pollutant] > p_meta["who_2021"]).mean())

    return {
        "headline": (
            f"Showing {len(ana)} analytic borough-years across {ana['gss_code'].nunique()} London boroughs "
            f"({df_slice['year'].min()}–{df_slice['year'].max()})."
        ),
        "pollutant_kpi": f"Median {p_med:.1f} (mean {p_mean:.1f}) {p_meta['unit']}",
        "outcome_kpi": f"Median {o_med:.1f} (mean {o_mean:.1f}) {o_meta['unit']}" if np.isfinite(o_med) else "n/a (2024 COPD pending)",
        "corr_kpi": f"r = {r_val:+.2f} (n = {len(pair)})" if np.isfinite(r_val) else "Insufficient pairs",
        "who_kpi": f"{exceed_who:.0f}% above WHO ({p_meta['who_2021']} {p_meta['unit']})",
    }


def method_guardrail_note(exclude_covid: bool, selected_gss: str | None = None) -> str:
    city_note = (
        " City of London (E09000001) is displayed on pollution maps but excluded from admission regressions "
        "because OHID suppresses its clinical rates due to small resident population (~9k); it is never zero-imputed."
    )
    covid_note = (
        " COVID-19 shock years (2020–2021) are currently excluded from this slice."
        if exclude_covid
        else " Slice includes 2020–2021 COVID-19 years, when hospital avoidance and lockdowns depressed admissions simultaneously with NO2/PM2.5."
    )
    sel_note = f" Active borough highlight: {selected_gss}." if selected_gss else ""
    return (
        "Ecological guardrail: Borough-year correlations describe aggregate population associations, "
        "not individual causal risk." + covid_note + city_note + sel_note
    )
