"""Temporal trajectories, WHO/UK compliance, and COVID-19 structural break decomposition."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from . import clean, schema


def annual_percentile_band(df: pd.DataFrame, col: str) -> pd.DataFrame:
    """Compute annual distribution (mean, median, IQR, p10-p90) across 32 analytic boroughs."""
    ana = clean.analytic_panel(df).dropna(subset=[col])
    out = ana.groupby("year", as_index=False)[col].agg(
        n="count",
        mean="mean",
        std="std",
        p10=lambda s: float(s.quantile(0.10)),
        p25=lambda s: float(s.quantile(0.25)),
        median="median",
        p75=lambda s: float(s.quantile(0.75)),
        p90=lambda s: float(s.quantile(0.90)),
    )
    return out


def who_compliance_by_year(df: pd.DataFrame) -> pd.DataFrame:
    """Track share of all 33 Greater London authorities exceeding WHO 2021 and UK limits."""
    grp = df.groupby("year", as_index=False).agg(
        authorities=("gss_code", "count"),
        pm25_exceed_who5=("pm25_popw_total", lambda s: int((s > 5.0).sum())),
        pm25_exceed_uk10=("pm25_popw_total", lambda s: int((s > 10.0).sum())),
        no2_exceed_who10=("no2_grid_mean", lambda s: int((s > 10.0).sum())),
        no2_exceed_uk40=("no2_grid_mean", lambda s: int((s > 40.0).sum())),
        no2_max_cell_exceed_uk40=("no2_grid_max", lambda s: int((s > 40.0).sum())),
    )
    grp["pct_pm25_exceed_who5"] = 100.0 * grp["pm25_exceed_who5"] / grp["authorities"]
    grp["pct_pm25_exceed_uk10"] = 100.0 * grp["pm25_exceed_uk10"] / grp["authorities"]
    return grp


def covid_structural_break(df: pd.DataFrame, df_icb: pd.DataFrame) -> dict[str, Any]:
    """Quantify the 2020-2021 pandemic shock relative to 2017-2019 baseline and 2022-2024 recovery."""
    ana = clean.analytic_panel(df)
    regimes = []
    for reg_name, yrs in [
        ("Pre-COVID Baseline (2017-2019)", [2017, 2018, 2019]),
        ("Acute Lockdown Year (2020)", [2020]),
        ("Second Pandemic Year (2021)", [2021]),
        ("Post-COVID ULEZ Era (2022-2024)", [2022, 2023, 2024]),
    ]:
        sub = ana[ana["year"].isin(yrs)]
        reg_icb = df_icb[
            (df_icb["geography_level"] == "NHS_Region")
            & (df_icb["indicator_id"] == 93575)
            & (df_icb["year"].isin(yrs))
        ]
        regimes.append({
            "regime": reg_name,
            "pm25_mean": float(sub["pm25_popw_total"].mean()),
            "no2_mean": float(sub["no2_grid_mean"].mean()),
            "copd_dsr_mean": float(sub["copd_adm_dsr_100k"].mean()),
            "child_asthma_mean": float(sub["child_asthma_adm_100k"].mean()),
            "child_lrti_mean": float(sub["child_lrti_adm_10k"].mean()),
            "resp_mort_mean": float(sub["resp_mort_dsr_100k"].mean()),
            "london_all_resp_dsr_mean": float(reg_icb["dsr_100k"].mean()) if len(reg_icb) else None,
        })
    reg_df = pd.DataFrame(regimes)
    base = reg_df.iloc[0]
    shock20 = reg_df.iloc[1]
    pct_drops_2020 = {
        col: float(100.0 * (shock20[col] - base[col]) / base[col])
        for col in [
            "pm25_mean",
            "no2_mean",
            "copd_dsr_mean",
            "child_asthma_mean",
            "child_lrti_mean",
            "resp_mort_mean",
            "london_all_resp_dsr_mean",
        ]
        if shock20[col] is not None and base[col] is not None
    }
    return {
        "regime_table": reg_df,
        "pct_change_2020_vs_2017_2019": pct_drops_2020,
    }
