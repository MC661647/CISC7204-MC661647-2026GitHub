"""Correlation inference, panel fixed-effects / GLM regression, lag models, and diagnostics.

Statistical contracts enforced here:
1. Borough-clustered inference: Repeated annual observations within the same London
   borough are serially correlated. Every parametric panel standard error clusters by
   `gss_code` (`G = 32` clusters), and correlation confidence intervals resample whole
   borough histories rather than independent borough-years.
2. Full-rank design check: Every regression design matrix is verified via
   `np.linalg.matrix_rank(X) == X.shape[1]` so dummy-variable traps fail immediately.
3. Observational / ecological modesty: Coefficients describe conditional borough-level
   associations, never individual-level causal risk ratios.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.diagnostic import het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.stattools import durbin_watson

from . import clean, config, schema


def bootstrap_corr_borough_cluster(
    df: pd.DataFrame, x_col: str, y_col: str, reps: int | None = None, seed: int | None = None
) -> dict[str, Any]:
    """Compute Pearson r and Spearman rho with 95% borough-cluster bootstrap intervals."""
    reps = int(reps if reps is not None else config.get("bootstrap.reps", 500))
    seed = int(seed if seed is not None else config.get("project.seed", config.SEED))
    valid = clean.analytic_panel(df)[["gss_code", "year", x_col, y_col]].dropna().copy()
    x = valid[x_col].to_numpy(dtype=float)
    y = valid[y_col].to_numpy(dtype=float)
    r_val, r_p = stats.pearsonr(x, y)
    rho_val, rho_p = stats.spearmanr(x, y)

    boroughs = valid["gss_code"].unique()
    grouped = {b: grp[[x_col, y_col]].to_numpy(dtype=float) for b, grp in valid.groupby("gss_code")}
    rng = np.random.default_rng(seed)
    boot_r, boot_rho = [], []
    for _ in range(reps):
        drawn = rng.choice(boroughs, size=len(boroughs), replace=True)
        arr = np.vstack([grouped[b] for b in drawn])
        if np.std(arr[:, 0]) > 0 and np.std(arr[:, 1]) > 0:
            boot_r.append(float(np.corrcoef(arr[:, 0], arr[:, 1])[0, 1]))
            boot_rho.append(float(stats.spearmanr(arr[:, 0], arr[:, 1]).statistic))

    return {
        "x": x_col,
        "y": y_col,
        "n_obs": int(len(valid)),
        "n_boroughs": int(len(boroughs)),
        "pearson_r": float(r_val),
        "pearson_p": float(r_p),
        "pearson_ci_low": float(np.percentile(boot_r, 2.5)),
        "pearson_ci_high": float(np.percentile(boot_r, 97.5)),
        "spearman_rho": float(rho_val),
        "spearman_p": float(rho_p),
        "spearman_ci_low": float(np.percentile(boot_rho, 2.5)),
        "spearman_ci_high": float(np.percentile(boot_rho, 97.5)),
    }


def correlation_matrix_table(df: pd.DataFrame, exclude_covid: bool = False) -> pd.DataFrame:
    """Build full pairwise pollutant-by-outcome correlation table."""
    frame = clean.non_covid_panel(df) if exclude_covid else clean.analytic_panel(df)
    rows = []
    for y_col in schema.OUTCOME_META:
        for x_col in ["pm25_popw_total", "pm25_popw_anth", "no2_grid_mean", "pm10_grid_mean"]:
            res = bootstrap_corr_borough_cluster(frame, x_col, y_col)
            res["sample"] = "Ex-COVID (excl. 2020-2021)" if exclude_covid else "Full Panel (2013-2024)"
            rows.append(res)
    return pd.DataFrame(rows)


def assert_full_rank(matrix: pd.DataFrame | np.ndarray, label: str = "design") -> None:
    arr = np.asarray(matrix, dtype=float)
    if not np.isfinite(arr).all():
        raise ValueError(f"[{label}] Non-finite values in design matrix.")
    rk = int(np.linalg.matrix_rank(arr))
    if rk != arr.shape[1]:
        raise ValueError(f"[{label}] Rank-deficient design matrix: rank={rk} < cols={arr.shape[1]}")


def compute_vif(df: pd.DataFrame, cols: list[str]) -> pd.DataFrame:
    sub = clean.analytic_panel(df)[cols].dropna().copy()
    x = sm.add_constant(sub)
    assert_full_rank(x, "vif_matrix")
    rows = []
    for i, c in enumerate(x.columns):
        if c == "const":
            continue
        rows.append({"variable": c, "vif": float(variance_inflation_factor(x.to_numpy(dtype=float), i))})
    return pd.DataFrame(rows)


def fit_progressive_panel_models(
    df: pd.DataFrame,
    outcome: str = "copd_adm_dsr_100k",
    pollutant: str = "pm25_popw_total",
) -> dict[str, Any]:
    """Fit M1..M5 progressive panel specifications with borough-clustered standard errors."""
    ana = clean.analytic_panel(df)
    needed = [
        "gss_code", "year", outcome, pollutant,
        "imd_2019_score", "smoking_prev_pct", "log_pop_density", "inner_london", "covid_regime",
    ]
    meta = schema.OUTCOME_META[outcome]
    extra_glm = [meta["count_col"], meta["denom_col"]]
    sub = ana.dropna(subset=needed).copy()

    specs = [
        ("M1_Pooled_Unadjusted", f"{outcome} ~ {pollutant}"),
        (
            "M2_Confounder_Adjusted",
            f"{outcome} ~ {pollutant} + imd_2019_score + smoking_prev_pct + log_pop_density + inner_london + covid_regime",
        ),
        (
            "M3_Borough_FE_COVID",
            f"{outcome} ~ {pollutant} + smoking_prev_pct + log_pop_density + covid_regime + C(gss_code)",
        ),
        (
            "M4_TwoWay_FE",
            f"{outcome} ~ {pollutant} + smoking_prev_pct + log_pop_density + C(gss_code) + C(year)",
        ),
    ]

    results_rows = []
    m2_diagnostics = {}
    for spec_name, formula in specs:
        mod = smf.ols(formula, data=sub)
        assert_full_rank(mod.exog, spec_name)
        fit = mod.fit(cov_type="cluster", cov_kwds={"groups": sub["gss_code"]})
        beta = float(fit.params[pollutant])
        se = float(fit.bse[pollutant])
        ci_l, ci_h = fit.conf_int().loc[pollutant]
        results_rows.append({
            "model": spec_name,
            "outcome": outcome,
            "pollutant": pollutant,
            "n_obs": int(fit.nobs),
            "n_clusters": int(sub["gss_code"].nunique()),
            "beta_per_1ugm3": beta,
            "se_clustered": se,
            "ci_low": float(ci_l),
            "ci_high": float(ci_h),
            "p_value": float(fit.pvalues[pollutant]),
            "r_squared": float(fit.rsquared),
            "adj_r_squared": float(fit.rsquared_adj),
        })
        if spec_name == "M2_Confounder_Adjusted":
            resid = fit.resid.to_numpy(dtype=float)
            sw_stat, sw_p = stats.shapiro(resid)
            bp_lm, bp_p, _, _ = het_breuschpagan(resid, mod.exog)
            dw = float(durbin_watson(resid))
            m2_diagnostics = {
                "shapiro_w": float(sw_stat),
                "shapiro_p": float(sw_p),
                "breusch_pagan_lm": float(bp_lm),
                "breusch_pagan_p": float(bp_p),
                "durbin_watson": dw,
                "full_coef_table": pd.DataFrame({
                    "term": fit.params.index,
                    "coef": fit.params.values,
                    "se_clustered": fit.bse.values,
                    "p_value": fit.pvalues.values,
                }),
                "fitted": fit.fittedvalues.to_numpy(dtype=float),
                "resid": resid,
            }

    # M5: Poisson GLM with log-population offset & borough-clustered SEs (Quasi-Poisson robust)
    glm_sub = ana.dropna(subset=needed + extra_glm).copy()
    glm_sub = glm_sub[glm_sub[meta["denom_col"]] > 0].copy()
    glm_formula = f"{meta['count_col']} ~ {pollutant} + imd_2019_score + smoking_prev_pct + log_pop_density + inner_london + covid_regime"
    glm_mod = smf.glm(
        glm_formula,
        data=glm_sub,
        family=sm.families.Poisson(),
        offset=np.log(glm_sub[meta["denom_col"]].to_numpy(dtype=float)),
    )
    assert_full_rank(glm_mod.exog, "M5_Poisson_GLM_Clustered")
    glm_fit = glm_mod.fit(cov_type="cluster", cov_kwds={"groups": glm_sub["gss_code"]})
    g_beta = float(glm_fit.params[pollutant])
    g_se = float(glm_fit.bse[pollutant])
    g_cil, g_cih = glm_fit.conf_int().loc[pollutant]
    glm_summary = {
        "model": "M5_Poisson_GLM_Clustered",
        "outcome": outcome,
        "pollutant": pollutant,
        "n_obs": int(glm_fit.nobs),
        "log_rate_beta": g_beta,
        "se_clustered": g_se,
        "irr_per_1ugm3": float(np.exp(g_beta)),
        "irr_ci_low": float(np.exp(g_cil)),
        "irr_ci_high": float(np.exp(g_cih)),
        "p_value": float(glm_fit.pvalues[pollutant]),
    }

    vif_df = compute_vif(
        sub, [pollutant, "imd_2019_score", "smoking_prev_pct", "log_pop_density", "inner_london", "covid_regime"]
    )

    return {
        "table": pd.DataFrame(results_rows),
        "glm_rate_model": glm_summary,
        "vif": vif_df,
        "diagnostics": m2_diagnostics,
    }


def fit_lag_models(df: pd.DataFrame) -> pd.DataFrame:
    """Test contemporaneous (Lag 0), 1-year lagged (Lag 1), 2-year lagged (Lag 2), and 2-yr cumulative exposure."""
    ana = clean.analytic_panel(df).sort_values(["gss_code", "year"]).copy()
    rows = []
    for pol in ["pm25_popw_total", "no2_grid_mean"]:
        ana[f"{pol}_lag1"] = ana.groupby("gss_code")[pol].shift(1)
        ana[f"{pol}_lag2"] = ana.groupby("gss_code")[pol].shift(2)
        ana[f"{pol}_cum01"] = 0.5 * (ana[pol] + ana[f"{pol}_lag1"])

        for outcome in ["copd_adm_dsr_100k", "child_asthma_adm_100k", "resp_mort_dsr_100k"]:
            for lag_tag, col_x in [
                ("Lag 0 (same year t)", pol),
                ("Lag 1 (prior year t-1)", f"{pol}_lag1"),
                ("Lag 2 (two years prior t-2)", f"{pol}_lag2"),
                ("Cumulative 2-yr mean (t, t-1)", f"{pol}_cum01"),
            ]:
                sub = ana.dropna(
                    subset=[outcome, col_x, "imd_2019_score", "smoking_prev_pct", "log_pop_density", "inner_london", "covid_regime"]
                ).copy()
                formula = f"{outcome} ~ {col_x} + imd_2019_score + smoking_prev_pct + log_pop_density + inner_london + covid_regime"
                mod = smf.ols(formula, data=sub)
                assert_full_rank(mod.exog, f"lag_{outcome}_{col_x}")
                fit = mod.fit(cov_type="cluster", cov_kwds={"groups": sub["gss_code"]})
                ci_l, ci_h = fit.conf_int().loc[col_x]
                rows.append({
                    "outcome": outcome,
                    "pollutant": pol,
                    "lag_spec": lag_tag,
                    "n_obs": int(fit.nobs),
                    "beta": float(fit.params[col_x]),
                    "se_clustered": float(fit.bse[col_x]),
                    "ci_low": float(ci_l),
                    "ci_high": float(ci_h),
                    "p_value": float(fit.pvalues[col_x]),
                    "r_squared": float(fit.rsquared),
                })
    return pd.DataFrame(rows)
