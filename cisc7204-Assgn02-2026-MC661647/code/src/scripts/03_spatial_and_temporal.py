"""Stage 03: Spatial inequality, LAQN sensor validation, typology, and temporal breaks."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import config, io, provenance, spatial, temporal  # noqa: E402


def main() -> int:
    df = io.load_panel()
    df_icb = io.load_icb()
    df_laqn = io.load_laqn()

    out_t = config.tables_dir()
    out_t.mkdir(parents=True, exist_ok=True)

    bsum = spatial.borough_longterm_summary(df)
    p_bsum = out_t / "borough_12yr_summary.csv"
    bsum.to_csv(p_bsum, index=False)

    io_comp = spatial.inner_outer_comparison(df)
    p_io = out_t / "inner_vs_outer_comparison.csv"
    io_comp.to_csv(p_io, index=False)

    imd_tert = spatial.deprivation_tertiles(df)
    p_imd = out_t / "deprivation_tertile_summary.csv"
    imd_tert.to_csv(p_imd, index=False)

    laqn_val = spatial.laqn_vs_defra_validation(df, df_laqn)
    p_laqn = out_t / "laqn_station_vs_defra_by_year.csv"
    laqn_val["by_year_table"].to_csv(p_laqn, index=False)

    typ = spatial.borough_typology(df)
    p_typ = out_t / "borough_typology_assignments.csv"
    typ["borough_assignments"].to_csv(p_typ, index=False)
    p_tsum = out_t / "borough_typology_summary.csv"
    typ["cluster_summary"].to_csv(p_tsum, index=False)

    who_df = temporal.who_compliance_by_year(df)
    p_who = out_t / "who_uk_compliance_by_year.csv"
    who_df.to_csv(p_who, index=False)

    brk = temporal.covid_structural_break(df, df_icb)
    p_brk = out_t / "covid_regime_comparison.csv"
    brk["regime_table"].to_csv(p_brk, index=False)

    provenance.write_metrics(
        "spatial_temporal",
        {
            "inner_vs_outer": io_comp,
            "deprivation_tertiles": imd_tert,
            "laqn_validation": {k: v for k, v in laqn_val.items() if k != "by_year_table"},
            "typology": {
                k: v for k, v in typ.items() if k not in {"borough_assignments", "cluster_summary"}
            },
            "typology_summary": typ["cluster_summary"],
            "covid_break": brk,
        },
        artifacts=[p_bsum, p_io, p_imd, p_laqn, p_typ, p_tsum, p_who, p_brk],
    )
    print(f"[03_spatial_and_temporal] Typology k={typ['chosen_k']}, ARI={typ['subsample_ari_mean']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
