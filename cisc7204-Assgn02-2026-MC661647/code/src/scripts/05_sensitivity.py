"""Stage 05: COVID-19 exclusion, anthropogenic vs total PM2.5, and 5-ICB macro sensitivity."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import config, io, provenance, sensitivity  # noqa: E402


def main() -> int:
    df = io.load_panel()
    df_icb = io.load_icb()
    out_t = config.tables_dir()
    out_t.mkdir(parents=True, exist_ok=True)

    sens_df = sensitivity.covid_and_metric_sensitivity(df)
    p_sens = out_t / "sensitivity_specifications.csv"
    sens_df.to_csv(p_sens, index=False)

    icb_res = sensitivity.icb_all_ages_macro_check(df, df_icb)
    p_icb = out_t / "icb_all_ages_macro_panel.csv"
    icb_res["icb_panel"].to_csv(p_icb, index=False)

    provenance.write_metrics(
        "sensitivity",
        {
            "specification_grid": sens_df,
            "icb_macro_check": {k: v for k, v in icb_res.items() if k != "icb_panel"},
        },
        artifacts=[p_sens, p_icb],
    )
    print(f"[05_sensitivity] Evaluated {len(sens_df)} sensitivity specifications + 5-ICB macro check.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
