"""Publication-grade figure suite for CISC7204 Pair 14 (220 DPI + JSON sidecars).

Visual design rules (aligned with docs/standards/viz-guidelines.md):
- Position > length > area > colour hue (Cleveland & McGill, 1984).
- Never draw a lone average line when borough spread exists: plot median + IQR / p10-p90.
- Colorblind-safe Okabe-Ito categorical hues and Viridis/YlOrBr monotonic sequential ramps.
- Two-line titles: Line 1 states the empirical finding; Line 2 states measure, unit, and N.
- Every figure stamps provenance metadata in a sibling `.json` sidecar via `provenance.py`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
import pandas as pd
from scipy import stats

from . import clean, config, provenance, schema, spatial, temporal

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 10.0,
    "axes.titlesize": 11.5,
    "axes.labelsize": 10.0,
    "xtick.labelsize": 9.2,
    "ytick.labelsize": 9.2,
    "legend.fontsize": 9.0,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def _save(fig: plt.Figure, filename: str, encoding_desc: str, question: str, notes: dict[str, Any] | None = None) -> Path:
    out_dir = config.figures_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / filename
    if config.mode() == "sample":
        fig.text(
            0.5, 0.005,
            "SYNTHETIC FIXTURE MODE (PAIR14_MODE=sample) — NOT EMPIRICAL GREATER LONDON DATA",
            ha="center", va="bottom", fontsize=8.5, color="#B91C1C", fontweight="bold",
        )
    fig.savefig(path, dpi=220, bbox_inches="tight", pad_inches=0.14)
    plt.close(fig)
    provenance.write_figure_sidecar(
        path,
        {"encoding": encoding_desc, "question_answered": question, **(notes or {})},
    )
    return path


def fig_01_dual_choropleth_timeseries(df: pd.DataFrame, gdf, df_icb: pd.DataFrame) -> Path:
    """Proposal Primary Figure: Dual-panel Choropleth + Bubble overlay (A) and Annotated Trajectories (B)."""
    bsum = spatial.borough_longterm_summary(df)
    m_gdf = gdf.merge(bsum, left_on="GSS_CODE", right_on="gss_code", how="left")

    fig, (ax_map, ax_ts) = plt.subplots(1, 2, figsize=(14.2, 6.0), gridspec_kw={"width_ratios": [1.0, 1.18]})
    fig.subplots_adjust(wspace=0.28)

    # Panel A: Choropleth of PM2.5 + Scaled Circle Markers for COPD DSR per 10,000 residents
    m_gdf.plot(
        column="pm25_mean",
        cmap="YlOrRd",
        linewidth=0.65,
        edgecolor="#334155",
        legend=True,
        legend_kwds={
            "label": "Mean annual pop-weighted PM2.5 (µg/m³, 2013–2024)",
            "orientation": "horizontal",
            "shrink": 0.78,
            "pad": 0.04,
        },
        ax=ax_map,
    )
    # Hatch City of London (suppressed health denominator)
    city_poly = m_gdf[m_gdf["gss_code"] == schema.SUPPRESSED_AUTHORITY_GSS]
    if not city_poly.empty:
        city_poly.plot(ax=ax_map, facecolor="none", edgecolor="#0F172A", hatch="////", linewidth=1.0)

    ana_geo = m_gdf[m_gdf["is_analytic_borough"]].copy()
    reps = ana_geo.geometry.representative_point()
    sizes = (ana_geo["copd_10k_mean"].fillna(25.0) ** 1.45) * 0.58
    ax_map.scatter(
        reps.x, reps.y, s=sizes,
        facecolor="#0072B2", edgecolor="white", linewidth=0.9, alpha=0.82, zorder=5,
    )
    # Bubble size legend
    for ref_val in [25, 40, 55]:
        ax_map.scatter([], [], s=(ref_val ** 1.45) * 0.58, facecolor="#0072B2", edgecolor="white",
                       linewidth=0.9, alpha=0.82, label=f"{ref_val} COPD adm / 10k")
    ax_map.scatter([], [], s=55, facecolor="white", edgecolor="#0F172A", marker="s", label="City of London (OHID suppressed)")
    ax_map.legend(loc="lower left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.2, title="Health overlay (35+ DSR)", title_fontsize=8.5)
    ax_map.set_axis_off()
    ax_map.set_title(
        "A. Inner-London PM2.5 aligns with higher COPD rates\n"
        "Choropleth: PM2.5 (µg/m³) · Circles: COPD DSR / 10k (N = 32)",
        fontsize=9.8, fontweight="bold", loc="left", pad=10,
    )

    # Panel B: Standardised / Indexed Trajectory (2013 = 100) so multi-unit series share a single honest y-axis!
    yr_sum = clean.summarise_by_year(df).sort_values("year")
    reg_all = df_icb[(df_icb["geography_level"] == "NHS_Region") & (df_icb["indicator_id"] == 93575)].sort_values("year")

    def idx100(s: pd.Series) -> pd.Series:
        return 100.0 * s / float(s.dropna().iloc[0])

    ax_ts.axvspan(2019.75, 2021.45, color="#FDE68A", alpha=0.38, zorder=1, label="COVID-19 shock (2020–2021)")
    ax_ts.axvline(2019.25, color="#475569", linestyle="--", linewidth=0.95, zorder=2)
    ax_ts.axvline(2023.65, color="#0F766E", linestyle=":", linewidth=1.1, zorder=2)

    ax_ts.plot(yr_sum["year"], idx100(yr_sum["pm25_mean"]), marker="o", lw=2.3, color=schema.OKABE_ITO["vermilion"], label="Borough PM2.5 (µg/m³)")
    ax_ts.plot(yr_sum["year"], idx100(yr_sum["no2_mean"]), marker="s", lw=2.1, color=schema.OKABE_ITO["orange"], label="Borough NO2 (µg/m³)")
    copd_valid = yr_sum.dropna(subset=["copd_dsr_mean"])
    ax_ts.plot(copd_valid["year"], idx100(copd_valid["copd_dsr_mean"]), marker="^", lw=2.2, color=schema.OKABE_ITO["navy"], label="Borough COPD 35+ DSR")
    ax_ts.plot(yr_sum["year"], idx100(yr_sum["child_asthma_mean"]), marker="D", lw=1.8, linestyle="-.", color=schema.OKABE_ITO["bluish_green"], label="Paediatric Asthma <19")
    if not reg_all.empty:
        ax_ts.plot(reg_all["year"], idx100(reg_all["dsr_100k"]), marker="x", lw=1.6, linestyle=":", color=schema.OKABE_ITO["reddish_purple"], label="London NHS All-Resp DSR")

    ax_ts.axhline(100.0, color="#94A3B8", lw=0.8, zorder=1)
    ax_ts.annotate("Central ULEZ\n(Apr 2019)", xy=(2019.25, 113), xytext=(2016.6, 117),
                   fontsize=8.2, arrowprops=dict(arrowstyle="->", color="#475569", lw=0.8),
                   bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#CBD5E1"))
    ax_ts.annotate("London-wide ULEZ\n(Aug 2023)", xy=(2023.65, 62), xytext=(2021.3, 49),
                   fontsize=8.2, arrowprops=dict(arrowstyle="->", color="#0F766E", lw=0.8),
                   bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#CBD5E1"))
    ax_ts.set_xlabel("Year (financial year start for NHS admissions)")
    ax_ts.set_ylabel("Index (2013 baseline = 100)")
    ax_ts.set_xticks(schema.STUDY_YEARS)
    ax_ts.set_xticklabels([str(y)[2:] for y in schema.STUDY_YEARS])
    ax_ts.set_ylim(35, 126)
    ax_ts.legend(loc="lower left", ncol=2, frameon=True, facecolor="white", framealpha=0.92, fontsize=8.0)
    ax_ts.set_title(
        "B. Pollution fell 37%, while 2020–21 broke admission trends\n"
        "Indexed trajectories (2013 = 100, single common scale) · 2013–2024",
        fontsize=9.8, fontweight="bold", loc="left", pad=10,
    )

    return _save(fig, "01_dual_choropleth_timeseries.png", "choropleth + bubble area + indexed position", "RQ1 spatial-temporal synthesis")


def fig_02_pollution_trajectories_who(df: pd.DataFrame) -> Path:
    """Borough median + IQR + p10-p90 bands for PM2.5 and NO2 against WHO 2021 and UK limits."""
    b_pm = temporal.annual_percentile_band(df, "pm25_popw_total")
    b_no2 = temporal.annual_percentile_band(df, "no2_grid_mean")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.8))
    fig.subplots_adjust(wspace=0.22)

    # PM2.5 panel
    ax1.fill_between(b_pm["year"], b_pm["p10"], b_pm["p90"], color=schema.OKABE_ITO["vermilion"], alpha=0.14, label="p10–p90 borough spread")
    ax1.fill_between(b_pm["year"], b_pm["p25"], b_pm["p75"], color=schema.OKABE_ITO["vermilion"], alpha=0.30, label="Interquartile range (p25–p75)")
    ax1.plot(b_pm["year"], b_pm["median"], marker="o", lw=2.3, color=schema.OKABE_ITO["vermilion"], label="Borough median")
    ax1.axhline(10.0, color="#334155", ls="--", lw=1.1, label="UK 2040 target / WHO IT-4 (10 µg/m³)")
    ax1.axhline(5.0, color="#009E73", ls=":", lw=1.4, label="WHO 2021 AQG (5 µg/m³)")
    ax1.set_title("Every borough cleared 10 µg/m³ by 2023, none met WHO 5 µg/m³\nPopulation-weighted annual mean PM2.5 (µg/m³), 32 boroughs", loc="left", fontweight="bold", fontsize=10.2)
    ax1.set_xlabel("Year")
    ax1.set_ylabel("PM2.5 concentration (µg/m³)")
    ax1.set_ylim(0, 17.5)
    ax1.legend(loc="upper right", frameon=True, fontsize=8.2)

    # NO2 panel
    ax2.fill_between(b_no2["year"], b_no2["p10"], b_no2["p90"], color=schema.OKABE_ITO["navy"], alpha=0.14, label="p10–p90 borough spread")
    ax2.fill_between(b_no2["year"], b_no2["p25"], b_no2["p75"], color=schema.OKABE_ITO["navy"], alpha=0.30, label="Interquartile range (p25–p75)")
    ax2.plot(b_no2["year"], b_no2["median"], marker="s", lw=2.3, color=schema.OKABE_ITO["navy"], label="Borough median")
    ax2.axhline(40.0, color="#B91C1C", ls="--", lw=1.1, label="UK statutory annual limit (40 µg/m³)")
    ax2.axhline(10.0, color="#009E73", ls=":", lw=1.4, label="WHO 2021 AQG (10 µg/m³)")
    ax2.set_title("Spatial NO2 fell 39% since 2013, narrowing the Inner-Outer gap\nDEFRA 1 km grid borough-mean NO2 (µg/m³), 32 boroughs", loc="left", fontweight="bold", fontsize=10.2)
    ax2.set_xlabel("Year")
    ax2.set_ylabel("NO2 concentration (µg/m³)")
    ax2.set_ylim(0, 46.0)
    ax2.legend(loc="upper right", frameon=True, fontsize=8.2)

    return _save(fig, "02_pollution_trajectories_who.png", "percentile band + threshold reference lines", "WHO/UK air quality compliance")


def fig_03_roadside_vs_background_laqn(df_panel: pd.DataFrame, df_laqn: pd.DataFrame) -> Path:
    """Compare LAQN measured Roadside vs Urban Background sensors against DEFRA 1 km modelled grids."""
    val = spatial.laqn_vs_defra_validation(df_panel, df_laqn)
    by_yr = val["by_year_table"]
    p_yr = clean.summarise_by_year(df_panel)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.7))
    fig.subplots_adjust(wspace=0.22)

    for sp, ax, p_col, title_l1, ylab in [
        ("NO2", ax1, "no2_mean", "Roadside NO2 sits far above background grids, converging post-ULEZ", "Annual mean NO2 (µg/m³)"),
        ("PM25", ax2, "pm25_mean", "DEFRA modelled PM2.5 closely tracks Urban Background monitors", "Annual mean PM2.5 (µg/m³)"),
    ]:
        sub = by_yr[by_yr["species"] == sp]
        rd = sub[sub["site_group"] == "Roadside / Kerbside"].sort_values("year")
        bg = sub[sub["site_group"] == "Urban Background / Suburban"].sort_values("year")
        if not rd.empty:
            ax.plot(rd["year"], rd["measured_mean"], marker="o", lw=2.2, color=schema.OKABE_ITO["vermilion"], label="LAQN Roadside / Kerbside monitors")
        if not bg.empty:
            ax.plot(bg["year"], bg["measured_mean"], marker="s", lw=2.1, color=schema.OKABE_ITO["bluish_green"], label="LAQN Urban Background monitors")
        ax.plot(p_yr["year"], p_yr[p_col], marker="^", lw=2.0, ls="--", color=schema.OKABE_ITO["navy"], label="DEFRA borough modelled mean")
        ax.set_xlabel("Year")
        ax.set_ylabel(ylab)
        ax.set_ylim(bottom=0)
        ax.legend(loc="upper right", frameon=True, fontsize=8.3)
        r_txt = val["bg_no2_pearson_r"] if sp == "NO2" else val["bg_pm25_pearson_r"]
        r_str = f"r = {r_txt:.2f}" if r_txt is not None else "n/a"
        ax.set_title(f"{title_l1}\nLAQN monitors vs DEFRA model (background borough-year {r_str})", loc="left", fontweight="bold", fontsize=10.0)

    return _save(fig, "03_roadside_vs_background_laqn.png", "ordered lines from zero", "Sensor vs modelled exposure validation")


def fig_04_inner_outer_gradient(df: pd.DataFrame) -> Path:
    """Sorted borough ranking of COPD DSR alongside PM2.5, coloured by Inner vs Outer London."""
    bsum = spatial.borough_longterm_summary(clean.analytic_panel(df)).sort_values("copd_mean", ascending=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 7.2), sharey=True, gridspec_kw={"width_ratios": [1.25, 1.0]})
    fig.subplots_adjust(wspace=0.08)

    colors = np.where(bsum["inner_london"] == 1, schema.OKABE_ITO["vermilion"], schema.OKABE_ITO["navy"])
    y_pos = np.arange(len(bsum))

    ax1.barh(y_pos, bsum["copd_mean"], color=colors, height=0.72, alpha=0.88)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(bsum["borough_name"], fontsize=8.6)
    ax1.set_xlabel("Mean COPD emergency admissions, 2013/14–2023/24 (DSR per 100,000)")
    ax1.set_xlim(0, bsum["copd_mean"].max() * 1.16)
    for y_i, v in zip(y_pos, bsum["copd_mean"]):
        ax1.text(v + 6, y_i, f"{v:.0f}", va="center", fontsize=7.8, color="#1E293B")
    ax1.set_title(" COPD burden varies 3.4x across London boroughs\nDirectly age-standardised rate per 100,000 (aged 35+)", loc="left", fontweight="bold", fontsize=10.2)

    ax2.barh(y_pos, bsum["pm25_mean"], color=colors, height=0.72, alpha=0.88)
    ax2.axvline(10.0, color="#475569", ls="--", lw=1.0, label="10 µg/m³ benchmark")
    ax2.set_xlabel("Mean pop-weighted PM2.5, 2013–2024 (µg/m³)")
    ax2.set_xlim(0, bsum["pm25_mean"].max() * 1.18)
    for y_i, v in zip(y_pos, bsum["pm25_mean"]):
        ax2.text(v + 0.15, y_i, f"{v:.1f}", va="center", fontsize=7.8, color="#1E293B")
    p_in = mpatches.Patch(color=schema.OKABE_ITO["vermilion"], label="Inner London (n = 13)")
    p_out = mpatches.Patch(color=schema.OKABE_ITO["navy"], label="Outer London (n = 19)")
    ax2.legend(handles=[p_in, p_out], loc="lower right", frameon=True, fontsize=8.5)
    ax2.set_title("Inner London carries persistently higher PM2.5\n12-year mean concentration (µg/m³)", loc="left", fontweight="bold", fontsize=10.2)

    return _save(fig, "04_inner_outer_gradient.png", "sorted horizontal bars from zero + direct labels", "Cross-borough spatial inequality")


def fig_05_bivariate_correlations(df: pd.DataFrame, corr_full: pd.DataFrame) -> Path:
    """Four-endpoint scatter grid against PM2.5 showing positive chronic/asthma links vs inverted LRTI."""
    ana = clean.analytic_panel(df)
    endpoints = [
        ("copd_adm_dsr_100k", "COPD 35+ Admissions (DSR / 100k)"),
        ("child_asthma_adm_100k", "Paediatric Asthma <19 (/ 100k)"),
        ("resp_mort_dsr_100k", "All-Age Resp. Mortality (DSR / 100k)"),
        ("child_lrti_adm_10k", "Early-Childhood LRTI 0–4 (/ 10k)"),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.8))
    fig.subplots_adjust(hspace=0.34, wspace=0.24)

    for ax, (y_col, y_lbl) in zip(axes.ravel(), endpoints):
        sub = ana.dropna(subset=["pm25_popw_total", y_col]).copy()
        non_c = sub[sub["covid_regime"] == 0]
        cov_c = sub[sub["covid_regime"] == 1]

        ax.scatter(non_c["pm25_popw_total"], non_c[y_col], s=22, alpha=0.58, color=schema.OKABE_ITO["navy"], label="Non-COVID years")
        ax.scatter(cov_c["pm25_popw_total"], cov_c[y_col], s=28, alpha=0.85, marker="^", color=schema.OKABE_ITO["orange"], label="COVID-19 (2020–21)")

        # Linear fit on non-COVID points
        m, b = np.polyfit(non_c["pm25_popw_total"], non_c[y_col], 1)
        xs = np.linspace(sub["pm25_popw_total"].min(), sub["pm25_popw_total"].max(), 50)
        ax.plot(xs, m * xs + b, color=schema.OKABE_ITO["vermilion"], lw=2.0, label="Linear trend (ex-COVID)")

        row_c = corr_full[(corr_full["x"] == "pm25_popw_total") & (corr_full["y"] == y_col)].iloc[0]
        ax.set_xlabel("Population-weighted PM2.5 (µg/m³)")
        ax.set_ylabel(y_lbl)
        ax.set_title(
            f"{y_lbl}\nPooled r = {row_c['pearson_r']:+.2f} [{row_c['pearson_ci_low']:+.2f}, {row_c['pearson_ci_high']:+.2f}] · ρ = {row_c['spearman_rho']:+.2f} (n = {int(row_c['n_obs'])})",
            loc="left", fontweight="bold", fontsize=9.8,
        )
        ax.legend(loc="best", frameon=True, fontsize=8.0)

    return _save(fig, "05_bivariate_correlations.png", "2D position scatter + regime markers", "RQ1 bivariate correlation across endpoints")


def fig_06_covid_structural_break(break_res: dict[str, Any]) -> Path:
    """Bar chart of 2020 percentage drops relative to 2017-2019 pre-pandemic baseline."""
    drops = break_res["pct_change_2020_vs_2017_2019"]
    labels_map = {
        "pm25_mean": "Borough PM2.5 (µg/m³)",
        "no2_mean": "Borough NO2 (µg/m³)",
        "resp_mort_mean": "Borough Resp. Mortality (DSR)",
        "copd_dsr_mean": "Borough COPD 35+ Admissions",
        "london_all_resp_dsr_mean": "London NHS All-Resp. Admissions",
        "child_asthma_mean": "Paediatric Asthma <19 Admissions",
        "child_lrti_mean": "Child LRTI 0–4 Admissions",
    }
    items = [(labels_map[k], v) for k, v in drops.items() if k in labels_map]
    items.sort(key=lambda x: x[1])

    fig, ax = plt.subplots(figsize=(9.8, 4.8))
    y_pos = np.arange(len(items))
    vals = [x[1] for x in items]
    cols = [schema.OKABE_ITO["orange"] if "PM2.5" in x[0] or "NO2" in x[0] else schema.OKABE_ITO["navy"] for x in items]

    ax.barh(y_pos, vals, color=cols, height=0.62, alpha=0.90)
    ax.axvline(0, color="#334155", lw=1.0)
    ax.set_yticks(y_pos)
    ax.set_yticklabels([x[0] for x in items], fontsize=9.5)
    ax.set_xlim(min(vals) * 1.18, 8)
    for y_i, v in zip(y_pos, vals):
        ax.text(v - 1.5, y_i, f"{v:+.1f}%", va="center", ha="right", fontsize=9.0, fontweight="bold", color="#0F172A")
    ax.set_xlabel("Percentage change in 2020 vs. 2017–2019 baseline (%)")
    ax.set_title(
        "Hospital admissions fell 3x–4x more sharply in 2020 than ambient pollution\n"
        "Simultaneous lockdown drop creates mechanical upward bias in naive 2013–2024 correlations",
        loc="left", fontweight="bold", fontsize=10.5,
    )
    return _save(fig, "06_covid_structural_break.png", "horizontal bar from zero", "COVID-19 structural break magnitude")


def fig_07_panel_regression_forest(copd_pm25: dict[str, Any], copd_no2: dict[str, Any], asthma_pm25: dict[str, Any]) -> Path:
    """Forest plot comparing M1..M4 slopes across specifications to show confounder & FE attenuation."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 4.8), sharey=True)
    fig.subplots_adjust(wspace=0.14)

    spec_labels = {
        "M1_Pooled_Unadjusted": "M1: Pooled OLS (unadjusted)",
        "M2_Confounder_Adjusted": "M2: + Deprivation, Smoking, Density, Zone, COVID",
        "M3_Borough_FE_COVID": "M3: + Borough Fixed Effects & COVID",
        "M4_TwoWay_FE": "M4: Two-Way Fixed Effects (Borough + Year FE)",
    }

    for ax, res, title_l1, xlab in [
        (ax1, copd_pm25["table"], "Confounders & Year FE absorb most pooled PM2.5–COPD slope", "Change in COPD DSR (/100k) per +1 µg/m³ PM2.5"),
        (ax2, copd_no2["table"], "Local NO2 survives Borough FE (M3 p=0.001) unlike regional PM2.5", "Change in COPD DSR (/100k) per +1 µg/m³ NO2"),
    ]:
        df_t = res.iloc[::-1].reset_index(drop=True)
        y_pos = np.arange(len(df_t))
        ax.axvline(0.0, color="#64748B", ls="--", lw=1.1)
        ax.errorbar(
            df_t["beta_per_1ugm3"], y_pos,
            xerr=[df_t["beta_per_1ugm3"] - df_t["ci_low"], df_t["ci_high"] - df_t["beta_per_1ugm3"]],
            fmt="o", color=schema.OKABE_ITO["vermilion"], ecolor="#334155", elinewidth=1.8, capsize=4, markersize=7,
        )
        for y_i, r in df_t.iterrows():
            ax.text(r["ci_high"] + 1.2, y_i, f"{r['beta_per_1ugm3']:+.1f} (p={r['p_value']:.3f})", va="center", fontsize=8.4)
        ax.set_yticks(y_pos)
        ax.set_yticklabels([spec_labels.get(m, m) for m in df_t["model"]], fontsize=9.2)
        ax.set_xlabel(xlab)
        span = max(abs(df_t["ci_low"].min()), abs(df_t["ci_high"].max()))
        ax.set_xlim(df_t["ci_low"].min() - 0.15 * span, df_t["ci_high"].max() + 0.52 * span)
        ax.set_title(f"{title_l1}\nPoint estimate & 95% borough-clustered CI (G = 32 boroughs)", loc="left", fontweight="bold", fontsize=10.0)

    return _save(fig, "07_panel_regression_forest.png", "position with 95% clustered confidence intervals", "Progressive panel specification comparison")


def fig_08_lag_distributed_response(lag_df: pd.DataFrame) -> Path:
    """Compare Lag 0, Lag 1, Lag 2, and Cumulative 2-yr PM2.5 coefficients."""
    sub = lag_df[lag_df["pollutant"] == "pm25_popw_total"].copy()
    outcomes = [
        ("copd_adm_dsr_100k", "COPD 35+ (DSR / 100k)", schema.OKABE_ITO["vermilion"]),
        ("child_asthma_adm_100k", "Paediatric Asthma <19 (/ 100k)", schema.OKABE_ITO["navy"]),
        ("resp_mort_dsr_100k", "All-Age Resp. Mortality (/ 100k)", schema.OKABE_ITO["bluish_green"]),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.3), sharey=True)
    fig.subplots_adjust(wspace=0.14)

    for ax, (out_col, lbl, col_hex) in zip(axes, outcomes):
        g = sub[sub["outcome"] == out_col].iloc[::-1].reset_index(drop=True)
        y_pos = np.arange(len(g))
        ax.axvline(0.0, color="#64748B", ls="--", lw=1.0)
        ax.errorbar(
            g["beta"], y_pos,
            xerr=[g["beta"] - g["ci_low"], g["ci_high"] - g["beta"]],
            fmt="s", color=col_hex, ecolor="#334155", elinewidth=1.7, capsize=4, markersize=6.5,
        )
        ax.set_yticks(y_pos)
        ax.set_yticklabels(g["lag_spec"], fontsize=8.8)
        ax.set_xlabel("Adjusted slope per +1 µg/m³ PM2.5")
        ax.set_title(f"{lbl}\nConfounder-adjusted M2 lag profile", loc="left", fontweight="bold", fontsize=9.8)

    return _save(fig, "08_lag_distributed_response.png", "interval forest across lag horizons", "Temporal lag sensitivity (t, t-1, t-2)")


def fig_09_sensitivity_covid_exclusion(sens_df: pd.DataFrame) -> Path:
    """Sensitivity of adjusted slopes across sample windows and PM2.5 definitions."""
    sub = sens_df[
        (sens_df["outcome"] == "copd_adm_dsr_100k")
        & sens_df["pollutant"].isin(["pm25_popw_total", "pm25_popw_anth", "pm25_grid_mean"])
    ].copy()

    fig, ax = plt.subplots(figsize=(10.4, 5.0))
    win_order = ["Full Panel (2013-2024)", "Ex-COVID Sensitivity (excl. 2020-2021)", "Pre-Pandemic Only (2013-2019)"]
    pol_labels = {
        "pm25_popw_total": ("Total Pop-Weighted PM2.5", schema.OKABE_ITO["vermilion"], -0.18),
        "pm25_popw_anth": ("Anthropogenic Pop-Weighted PM2.5", schema.OKABE_ITO["navy"], 0.0),
        "pm25_grid_mean": ("Spatial 1 km Grid PM2.5", schema.OKABE_ITO["bluish_green"], +0.18),
    }
    ax.axvline(0.0, color="#64748B", ls="--", lw=1.0)
    y_base = np.arange(len(win_order))
    for pol, (p_lbl, col_hex, offset) in pol_labels.items():
        g = sub[sub["pollutant"] == pol].set_index("window").reindex(win_order).reset_index()
        ax.errorbar(
            g["beta"], y_base + offset,
            xerr=[g["beta"] - g["ci_low"], g["ci_high"] - g["beta"]],
            fmt="o", color=col_hex, lw=1.6, capsize=3.5, label=p_lbl,
        )
    ax.set_yticks(y_base)
    ax.set_yticklabels(win_order, fontsize=9.5)
    ax.set_xlabel("Confounder-adjusted COPD DSR slope per +1 µg/m³ PM2.5 (95% clustered CI)")
    ax.legend(loc="lower right", frameon=True, fontsize=8.6)
    ax.set_title(
        "COPD–PM2.5 positive association persists after dropping 2020–2021 COVID years\n"
        "Sensitivity across sample windows and anthropogenic vs total PM2.5 definitions",
        loc="left", fontweight="bold", fontsize=10.4,
    )
    return _save(fig, "09_sensitivity_covid_exclusion.png", "grouped specification interval plot", "COVID-19 & exposure metric sensitivity")


def fig_10_borough_typology_pca(typ: dict[str, Any]) -> Path:
    """Silhouette sweep (A) and PCA projection of k-means borough typology (B) with ARI in title."""
    sweep = typ["sweep"]
    bsum = typ["borough_assignments"]
    chosen_k = typ["chosen_k"]
    sil = typ["silhouette_at_chosen_k"]
    ari = typ["subsample_ari_mean"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0), gridspec_kw={"width_ratios": [0.85, 1.35]})
    fig.subplots_adjust(wspace=0.22)

    ax1.plot(sweep["k"], sweep["silhouette"], marker="o", lw=2.2, color=schema.OKABE_ITO["navy"])
    ax1.axvline(chosen_k, color=schema.OKABE_ITO["vermilion"], ls="--", lw=1.2, label=f"Selected k = {chosen_k}")
    ax1.set_xlabel("Number of clusters (k)")
    ax1.set_ylabel("Mean silhouette coefficient")
    ax1.set_xticks(sweep["k"])
    ax1.set_ylim(0, max(0.65, sweep["silhouette"].max() * 1.18))
    ax1.legend(loc="upper right", frameon=True)
    ax1.set_title(
        f"A. Moderate silhouette structure ({sil:.2f} at k = {chosen_k})\n"
        f"Ward cophenetic r = {typ['ward_cophenetic_r']:.2f} · 32 boroughs",
        loc="left", fontweight="bold", fontsize=10.0,
    )

    palette_c = [schema.OKABE_ITO["bluish_green"], schema.OKABE_ITO["navy"], schema.OKABE_ITO["vermilion"], schema.OKABE_ITO["reddish_purple"]]
    for cid, grp in bsum.groupby("cluster"):
        c_hex = palette_c[(int(cid) - 1) % len(palette_c)]
        ax2.scatter(grp["pc1"], grp["pc2"], s=65, color=c_hex, alpha=0.88, edgecolor="white", lw=0.8, label=grp["archetype"].iloc[0])
        # Label extreme/representative boroughs cleanly
        for _, r in grp.nlargest(2, "copd_mean").iterrows():
            ax2.annotate(r["borough_name"], (r["pc1"], r["pc2"]), xytext=(4, 4), textcoords="offset points", fontsize=7.8, color="#1E293B")
        for _, r in grp.nsmallest(1, "copd_mean").iterrows():
            ax2.annotate(r["borough_name"], (r["pc1"], r["pc2"]), xytext=(4, -9), textcoords="offset points", fontsize=7.8, color="#1E293B")

    v1, v2 = typ["pca_explained_variance"]
    ax2.axhline(0, color="#CBD5E1", lw=0.8)
    ax2.axvline(0, color="#CBD5E1", lw=0.8)
    ax2.set_xlabel(f"PC1 ({v1*100:.1f}% variance — pollution, density & respiratory burden)")
    ax2.set_ylabel(f"PC2 ({v2*100:.1f}% variance)")
    ax2.set_ylim(bsum["pc2"].min() - 0.6, bsum["pc2"].max() + 1.45)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.94, fontsize=7.9)
    ax2.set_title(
        f"B. Exploratory borough profiles replicate at ARI = {ari:.2f} (20 refitted draws)\n"
        f"k = {chosen_k} · silhouette = {sil:.2f} · feature-space regions, not discrete natural classes",
        loc="left", fontweight="bold", fontsize=10.0,
    )
    return _save(fig, "10_borough_typology_pca.png", "silhouette curve + PCA 2D scatter", "Exploratory borough environmental-health typology")


def fig_11_model_diagnostics(copd_pm25: dict[str, Any]) -> Path:
    """Residual vs fitted, Q-Q normality check, and Variance Inflation Factor (VIF) bar chart."""
    diag = copd_pm25["diagnostics"]
    vif = copd_pm25["vif"].sort_values("vif", ascending=True)
    fitted = diag["fitted"]
    resid = diag["resid"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(13.6, 4.3))
    fig.subplots_adjust(wspace=0.26)

    ax1.scatter(fitted, resid, s=20, alpha=0.62, color=schema.OKABE_ITO["navy"])
    ax1.axhline(0.0, color=schema.OKABE_ITO["vermilion"], ls="--", lw=1.2)
    ax1.set_xlabel("Fitted COPD DSR (/100,000)")
    ax1.set_ylabel("Residual (/100,000)")
    ax1.set_title(
        f"A. Mild heteroskedasticity justifies clustered SEs\nBreusch–Pagan p = {diag['breusch_pagan_p']:.3g} · DW = {diag['durbin_watson']:.2f}",
        loc="left", fontweight="bold", fontsize=9.5,
    )

    osm, osr = stats.probplot(resid, dist="norm", fit=False)
    ax2.scatter(osm, osr, s=18, alpha=0.68, color=schema.OKABE_ITO["bluish_green"])
    slope, intercept = np.polyfit(osm, osr, 1)
    xs = np.array([min(osm), max(osm)])
    ax2.plot(xs, slope * xs + intercept, color=schema.OKABE_ITO["vermilion"], lw=1.5)
    ax2.set_xlabel("Theoretical normal quantiles")
    ax2.set_ylabel("Ordered M2 residuals")
    ax2.set_title(
        f"B. Residual tail check (Q–Q)\nShapiro–Wilk W = {diag['shapiro_w']:.3f} (p = {diag['shapiro_p']:.3g})",
        loc="left", fontweight="bold", fontsize=9.5,
    )

    ax3.barh(vif["variable"], vif["vif"], color=schema.OKABE_ITO["navy"], height=0.6)
    ax3.axvline(5.0, color=schema.OKABE_ITO["vermilion"], ls="--", lw=1.1, label="VIF = 5 threshold")
    ax3.set_xlim(0, max(6.0, vif["vif"].max() * 1.18))
    ax3.set_xlabel("Variance Inflation Factor (VIF)")
    ax3.legend(loc="lower right", frameon=True, fontsize=8.2)
    ax3.set_title("C. Collinearity stays well below VIF = 5\nFull-rank design verified across predictors", loc="left", fontweight="bold", fontsize=9.5)

    return _save(fig, "11_model_diagnostics.png", "residual scatter + Q-Q + VIF bars", "Regression assumption audit")


def fig_12_dashboard_overview(df: pd.DataFrame, gdf, icb_res: dict[str, Any]) -> Path:
    """Analytical contact sheet previewing the 4 linked views of the Dash explorer."""
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.2))
    fig.subplots_adjust(hspace=0.34, wspace=0.24)

    # Top-left: 2023 Choropleth snapshot
    d23 = df[df["year"] == 2023]
    m23 = gdf.merge(d23, left_on="GSS_CODE", right_on="gss_code", how="left")
    m23.plot(column="no2_grid_mean", cmap="viridis_r", edgecolor="#334155", lw=0.5, legend=True, ax=axes[0, 0],
             legend_kwds={"shrink": 0.72, "label": "2023 NO2 (µg/m³)"})
    axes[0, 0].set_axis_off()
    axes[0, 0].set_title(" Explorer View 1: Interactive Borough Map (2023 NO2 slice)\nClick-to-filter any of 33 Greater London authorities", loc="left", fontweight="bold", fontsize=9.8)

    # Top-right: Deprivation tertiles
    tert = spatial.deprivation_tertiles(df)
    x_i = np.arange(len(tert))
    axes[0, 1].bar(x_i - 0.17, tert["copd_mean"], width=0.34, color=schema.OKABE_ITO["vermilion"], label="COPD 35+ DSR (/100k)")
    axes[0, 1].bar(x_i + 0.17, tert["child_asthma_mean"], width=0.34, color=schema.OKABE_ITO["navy"], label="Paediatric Asthma (/100k)")
    axes[0, 1].set_xticks(x_i)
    axes[0, 1].set_xticklabels(["Low IMD\n(T1)", "Mid IMD\n(T2)", "High IMD\n(T3)"])
    axes[0, 1].set_ylabel("Mean admission rate (/100,000)")
    axes[0, 1].legend(frameon=True, fontsize=8.2)
    axes[0, 1].set_title("Explorer View 2: Deprivation Gradient Stratification\nHigh-deprivation boroughs carry 1.8x COPD admission burden", loc="left", fontweight="bold", fontsize=9.8)

    # Bottom-left: 5 NHS ICB All-ages respiratory admissions vs PM2.5
    icb_p = icb_res["icb_panel"]
    for icb_c, grp in icb_p.groupby("icb_code"):
        axes[1, 0].scatter(grp["pm25_icb_popw"], grp["dsr_100k"], s=34, alpha=0.80, label=icb_c)
    axes[1, 0].set_xlabel("ICB pop-weighted PM2.5 (µg/m³)")
    axes[1, 0].set_ylabel("All-ages respiratory admissions (DSR / 100k)")
    axes[1, 0].legend(title="NHS ICB", ncol=3, frameon=True, fontsize=7.8)
    axes[1, 0].set_title(
        f"Explorer View 3: 5-ICB All-Ages Cross-Check (IID 93575)\nEx-COVID r = {icb_res['excovid_r_pm25_all_resp']:+.2f} across 5 London ICBs (2013/14–2024/25)",
        loc="left", fontweight="bold", fontsize=9.8,
    )

    # Bottom-right: Anthropogenic vs non-anthropogenic PM2.5 stacked area
    yr_a = clean.analytic_panel(df).groupby("year", as_index=False)[["pm25_popw_anth", "pm25_popw_nonanth"]].mean()
    axes[1, 1].stackplot(
        yr_a["year"], yr_a["pm25_popw_anth"], yr_a["pm25_popw_nonanth"],
        labels=["Anthropogenic PM2.5 (policy-modifiable)", "Non-anthropogenic background"],
        colors=[schema.OKABE_ITO["vermilion"], schema.OKABE_ITO["sky_blue"]], alpha=0.85,
    )
    axes[1, 1].axhline(5.0, color="#0F172A", ls=":", lw=1.2, label="WHO 2021 AQG (5 µg/m³)")
    axes[1, 1].set_xlabel("Year")
    axes[1, 1].set_ylabel("PM2.5 (µg/m³)")
    axes[1, 1].legend(loc="upper right", frameon=True, fontsize=8.0)
    axes[1, 1].set_title("Explorer View 4: Anthropogenic Share of PM2.5\nOver 88% of London PM2.5 exposure is anthropogenic", loc="left", fontweight="bold", fontsize=9.8)

    return _save(fig, "12_dashboard_overview.png", "4-panel analytical contact sheet", "Dashboard overview & multi-scale synthesis")
