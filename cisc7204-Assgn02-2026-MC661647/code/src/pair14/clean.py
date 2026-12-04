"""Data validation, population filtering, and provenance cross-checks.

Two population rules govern every downstream number:
1. Full geographic frame (`33 authorities x 12 years = 396 rows`): includes the
   32 London Boroughs plus the City of London (`E09000001`). Used for spatial
   pollutant summaries and Choropleth background rendering.
2. Analytic health-regression panel (`32 boroughs x 12 years = 384 rows`):
   excludes `E09000001` because OHID Fingertips suppresses hospital admission
   and mortality rates in the City of London due to small resident population
   denominators (~8k-11k). Suppressed cells are NEVER imputed as zero.
"""

from __future__ import annotations

import re
from typing import Any

import numpy as np
import pandas as pd

from . import schema


def norm_borough_name(name: str) -> str:
    """Normalize authority strings (e.g. DEFRA 2013-2015 'City of Westminster' -> 'westminster')."""
    s = str(name).strip().lower()
    s = s.replace("&", "and").replace("-", " ")
    s = re.sub(r"^(london borough of|royal borough of|city of)\s+", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def analytic_panel(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy restricted to the 32 analytic London Boroughs (excluding E09000001)."""
    out = df.loc[df["gss_code"] != schema.SUPPRESSED_AUTHORITY_GSS].copy()
    return out.reset_index(drop=True)


def non_covid_panel(df: pd.DataFrame) -> pd.DataFrame:
    """Return analytic boroughs with COVID-19 shock years (2020-2021) excluded."""
    ana = analytic_panel(df)
    return ana.loc[~ana["year"].isin(schema.COVID_YEARS)].copy().reset_index(drop=True)


def validate_panel(df: pd.DataFrame, label: str = "panel") -> dict[str, Any]:
    """Enforce hard structural, missingness, and cross-source reconciliation contracts."""
    missing_cols = [c for c in schema.REQUIRED_PANEL_COLUMNS if c not in df.columns]
    if missing_cols:
        raise ValueError(f"[{label}] Missing required columns: {missing_cols}")

    dup_count = int(df.duplicated(subset=["gss_code", "year"]).sum())
    dup_rate = dup_count / max(1, len(df))
    if dup_count > 0:
        raise ValueError(f"[{label}] Duplicate (gss_code, year) rows detected: {dup_count}")

    n_auth = int(df["gss_code"].nunique())
    years = sorted(df["year"].unique().tolist())
    if n_auth != 33 or years != schema.STUDY_YEARS or len(df) != 396:
        raise ValueError(
            f"[{label}] Expected balanced 33x12=396 frame; got {n_auth} authorities, "
            f"years={years[0]}..{years[-1]}, rows={len(df)}"
        )

    # Pollutants and demographics must have 0% missingness across all 396 cells.
    for col in ["pm25_popw_total", "pm25_popw_anth", "no2_grid_mean", "pm10_grid_mean", "pop_density_km2", "imd_2019_score"]:
        na_cnt = int(df[col].isna().sum())
        if na_cnt > 0:
            raise ValueError(f"[{label}] Unexpected missing values in {col}: {na_cnt}")

    # City of London suppression audit: clinical rates must remain NaN (never zero-imputed).
    city = df.loc[df["gss_code"] == schema.SUPPRESSED_AUTHORITY_GSS]
    for col in ["copd_adm_dsr_100k", "child_asthma_adm_100k", "child_lrti_adm_10k", "resp_mort_dsr_100k"]:
        if city[col].notna().any():
            raise ValueError(
                f"[{label}] City of London ({schema.SUPPRESSED_AUTHORITY_GSS}) has non-null {col}; "
                "check suppression rules."
            )

    ana = analytic_panel(df)
    # Cross-check DEFRA LA pop-weighted PM2.5 against OHID PHOF IID=93867 (2018-2024)
    both_pm = df.dropna(subset=["pm25_popw_total", "pm25_ohid_phof"])
    max_pm_diff = float((both_pm["pm25_popw_total"] - both_pm["pm25_ohid_phof"]).abs().max()) if len(both_pm) else 0.0
    if max_pm_diff > 0.15:
        raise ValueError(f"[{label}] DEFRA vs OHID PHOF PM2.5 discrepancy too large: max diff={max_pm_diff:.4f}")

    return {
        "label": label,
        "total_rows": int(len(df)),
        "authorities_total": n_auth,
        "analytic_boroughs": int(ana["gss_code"].nunique()),
        "analytic_rows": int(len(ana)),
        "year_min": int(min(years)),
        "year_max": int(max(years)),
        "duplicate_rate": float(dup_rate),
        "city_of_london_suppressed_rows": int(len(city)),
        "copd_analytic_non_null": int(ana["copd_adm_dsr_100k"].notna().sum()),
        "copd_analytic_expected_2013_2023": 32 * 11,
        "child_asthma_analytic_non_null": int(ana["child_asthma_adm_100k"].notna().sum()),
        "child_asthma_suppressed_cells": int(ana["child_asthma_adm_100k"].isna().sum()),
        "child_lrti_analytic_non_null": int(ana["child_lrti_adm_10k"].notna().sum()),
        "resp_mort_analytic_non_null": int(ana["resp_mort_dsr_100k"].notna().sum()),
        "defra_vs_ohid_pm25_max_abs_diff": round(max_pm_diff, 5),
    }


def summarise_by_year(df: pd.DataFrame) -> pd.DataFrame:
    """Annual summary table across the 32 analytic boroughs."""
    ana = analytic_panel(df)
    grp = ana.groupby("year", as_index=False).agg(
        n_boroughs=("gss_code", "nunique"),
        pm25_mean=("pm25_popw_total", "mean"),
        pm25_median=("pm25_popw_total", "median"),
        pm25_iqr=("pm25_popw_total", lambda s: float(s.quantile(0.75) - s.quantile(0.25))),
        no2_mean=("no2_grid_mean", "mean"),
        no2_median=("no2_grid_mean", "median"),
        pm10_mean=("pm10_grid_mean", "mean"),
        copd_dsr_mean=("copd_adm_dsr_100k", "mean"),
        copd_dsr_median=("copd_adm_dsr_100k", "median"),
        child_asthma_mean=("child_asthma_adm_100k", "mean"),
        child_lrti_mean=("child_lrti_adm_10k", "mean"),
        resp_mort_mean=("resp_mort_dsr_100k", "mean"),
        pct_exceed_who_pm25=("pm25_popw_total", lambda s: float(100.0 * (s > 5.0).mean())),
        pct_exceed_uk10_pm25=("pm25_popw_total", lambda s: float(100.0 * (s > 10.0).mean())),
    )
    return grp
