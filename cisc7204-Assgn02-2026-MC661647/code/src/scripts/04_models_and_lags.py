"""Stage 04: Correlations, progressive panel regressions (M1-M5), lag models, and diagnostics."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import config, io, models, provenance  # noqa: E402


def main() -> int:
    df = io.load_panel()
    out_t = config.tables_dir()
    out_t.mkdir(parents=True, exist_ok=True)

    corr_full = models.correlation_matrix_table(df, exclude_covid=False)
    corr_exc = models.correlation_matrix_table(df, exclude_covid=True)
    corr_all = pd.concat([corr_full, corr_exc], ignore_index=True)
    p_corr = out_t / "bivariate_correlations.csv"
    corr_all.to_csv(p_corr, index=False)

    copd_pm25 = models.fit_progressive_panel_models(df, "copd_adm_dsr_100k", "pm25_popw_total")
    copd_no2 = models.fit_progressive_panel_models(df, "copd_adm_dsr_100k", "no2_grid_mean")
    asthma_pm25 = models.fit_progressive_panel_models(df, "child_asthma_adm_100k", "pm25_popw_total")
    asthma_no2 = models.fit_progressive_panel_models(df, "child_asthma_adm_100k", "no2_grid_mean")
    mort_pm25 = models.fit_progressive_panel_models(df, "resp_mort_dsr_100k", "pm25_popw_total")
    lrti_pm25 = models.fit_progressive_panel_models(df, "child_lrti_adm_10k", "pm25_popw_total")

    reg_table = pd.concat(
        [copd_pm25["table"], copd_no2["table"], asthma_pm25["table"], asthma_no2["table"], mort_pm25["table"], lrti_pm25["table"]],
        ignore_index=True,
    )
    p_reg = out_t / "progressive_panel_regressions.csv"
    reg_table.to_csv(p_reg, index=False)

    p_m2 = out_t / "copd_m2_full_coefficients.csv"
    copd_pm25["diagnostics"]["full_coef_table"].to_csv(p_m2, index=False)

    lag_df = models.fit_lag_models(df)
    p_lag = out_t / "distributed_lag_regressions.csv"
    lag_df.to_csv(p_lag, index=False)

    diag_clean = {
        k: v for k, v in copd_pm25["diagnostics"].items() if k not in {"fitted", "resid"}
    }
    provenance.write_metrics(
        "models",
        {
            "correlations_full": corr_full,
            "correlations_excovid": corr_exc,
            "panel_regressions": reg_table,
            "glm_rate_models": [
                copd_pm25["glm_rate_model"],
                copd_no2["glm_rate_model"],
                asthma_pm25["glm_rate_model"],
                mort_pm25["glm_rate_model"],
            ],
            "vif_copd_pm25": copd_pm25["vif"],
            "diagnostics_copd_m2": diag_clean,
            "lag_models": lag_df,
        },
        artifacts=[p_corr, p_reg, p_m2, p_lag],
    )
    print(f"[04_models_and_lags] Saved {len(reg_table)} panel specifications and {len(lag_df)} lag fits.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
