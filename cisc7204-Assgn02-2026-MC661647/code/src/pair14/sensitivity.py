"""Sensitivity analyses across COVID-19 regimes, pollutant definitions, and NHS ICB geography."""

from __future__ import annotations

from typing import Any

import pandas as pd
import statsmodels.formula.api as smf

from . import clean, models


def covid_and_metric_sensitivity(df: pd.DataFrame) -> pd.DataFrame:
    """Re-estimate confounder-adjusted and borough-FE slopes across sample regimes and pollutant metrics."""
    ana = clean.analytic_panel(df)
    windows = [
        ("Full Panel (2013-2024)", ana),
        ("Ex-COVID Sensitivity (excl. 2020-2021)", ana[~ana["year"].isin([2020, 2021])].copy()),
        ("Pre-Pandemic Only (2013-2019)", ana[ana["year"] <= 2019].copy()),
    ]
    rows = []
    for outcome in ["copd_adm_dsr_100k", "child_asthma_adm_100k", "resp_mort_dsr_100k"]:
        for pol in ["pm25_popw_total", "pm25_popw_anth", "pm25_grid_mean", "no2_grid_mean"]:
            for win_label, frame in windows:
                sub = frame.dropna(
                    subset=[outcome, pol, "imd_2019_score", "smoking_prev_pct", "log_pop_density", "inner_london"]
                ).copy()
                has_covid = sub["covid_regime"].nunique() > 1
                cov_term = " + covid_regime" if has_covid else ""
                formula = f"{outcome} ~ {pol} + imd_2019_score + smoking_prev_pct + log_pop_density + inner_london{cov_term}"
                mod = smf.ols(formula, data=sub)
                models.assert_full_rank(mod.exog, f"sens_{outcome}_{pol}_{win_label}")
                fit = mod.fit(cov_type="cluster", cov_kwds={"groups": sub["gss_code"]})
                ci_l, ci_h = fit.conf_int().loc[pol]
                rows.append({
                    "outcome": outcome,
                    "pollutant": pol,
                    "window": win_label,
                    "n_obs": int(fit.nobs),
                    "beta": float(fit.params[pol]),
                    "se_clustered": float(fit.bse[pol]),
                    "ci_low": float(ci_l),
                    "ci_high": float(ci_h),
                    "p_value": float(fit.pvalues[pol]),
                    "r_squared": float(fit.rsquared),
                })
    return pd.DataFrame(rows)


def icb_all_ages_macro_check(df_panel: pd.DataFrame, df_icb: pd.DataFrame) -> dict[str, Any]:
    """Aggregate borough pollutants (population-weighted) to the 5 NHS ICBs and test IID=93575."""
    icb_resp = df_icb[
        (df_icb["geography_level"] == "ICB") & (df_icb["indicator_id"] == 93575)
    ].copy()
    # Map full ICB string ('NHS North Central London ... - QMJ') to 3-letter ICB code
    icb_resp["icb_code"] = icb_resp["area_name"].astype(str).str.extract(r"-\s*([A-Z0-9]{3})\s*$")[0]
    icb_resp["icb_code"] = icb_resp["icb_code"].fillna(icb_resp["area_code"])

    pol_icb = (
        df_panel.groupby(["icb_code", "year"], as_index=False)
        .apply(
            lambda g: pd.Series({
                "pm25_icb_popw": float((g["pm25_popw_total"] * g["population_gla"]).sum() / g["population_gla"].sum()),
                "no2_icb_popw": float((g["no2_grid_mean"] * g["population_gla"]).sum() / g["population_gla"].sum()),
                "imd_icb_popw": float((g["imd_2019_score"] * g["population_gla"]).sum() / g["population_gla"].sum()),
            }),
            include_groups=False,
        )
    )
    merged = icb_resp.merge(pol_icb, on=["icb_code", "year"], how="inner")
    merged["ex_covid"] = ~merged["year"].isin([2020, 2021])
    ex_c = merged[merged["ex_covid"]]
    return {
        "n_icb_years": int(len(merged)),
        "icbs": int(merged["icb_code"].nunique()),
        "pooled_r_pm25_all_resp": float(merged["pm25_icb_popw"].corr(merged["dsr_100k"])),
        "pooled_r_no2_all_resp": float(merged["no2_icb_popw"].corr(merged["dsr_100k"])),
        "excovid_r_pm25_all_resp": float(ex_c["pm25_icb_popw"].corr(ex_c["dsr_100k"])),
        "excovid_r_no2_all_resp": float(ex_c["no2_icb_popw"].corr(ex_c["dsr_100k"])),
        "icb_panel": merged,
    }
