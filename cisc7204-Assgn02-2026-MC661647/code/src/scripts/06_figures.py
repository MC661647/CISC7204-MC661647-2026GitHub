"""Stage 06: Generate all 12 numbered figures and JSON provenance sidecars."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import io, models, sensitivity, spatial, temporal, viz  # noqa: E402


def main() -> int:
    df = io.load_panel()
    df_icb = io.load_icb()
    df_laqn = io.load_laqn()
    gdf = io.load_borough_gdf()

    corr_full = models.correlation_matrix_table(df, exclude_covid=False)
    brk = temporal.covid_structural_break(df, df_icb)
    copd_pm25 = models.fit_progressive_panel_models(df, "copd_adm_dsr_100k", "pm25_popw_total")
    copd_no2 = models.fit_progressive_panel_models(df, "copd_adm_dsr_100k", "no2_grid_mean")
    asthma_pm25 = models.fit_progressive_panel_models(df, "child_asthma_adm_100k", "pm25_popw_total")
    lag_df = models.fit_lag_models(df)
    sens_df = sensitivity.covid_and_metric_sensitivity(df)
    typ = spatial.borough_typology(df)
    icb_res = sensitivity.icb_all_ages_macro_check(df, df_icb)

    written = [
        viz.fig_01_dual_choropleth_timeseries(df, gdf, df_icb),
        viz.fig_02_pollution_trajectories_who(df),
        viz.fig_03_roadside_vs_background_laqn(df, df_laqn),
        viz.fig_04_inner_outer_gradient(df),
        viz.fig_05_bivariate_correlations(df, corr_full),
        viz.fig_06_covid_structural_break(brk),
        viz.fig_07_panel_regression_forest(copd_pm25, copd_no2, asthma_pm25),
        viz.fig_08_lag_distributed_response(lag_df),
        viz.fig_09_sensitivity_covid_exclusion(sens_df),
        viz.fig_10_borough_typology_pca(typ),
        viz.fig_11_model_diagnostics(copd_pm25),
        viz.fig_12_dashboard_overview(df, gdf, icb_res),
    ]
    print(f"[06_figures] Generated {len(written)} figures + provenance sidecars in {written[0].parent}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
