"""Stage 02: Validate schema, City of London suppression, and annual summaries."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import clean, config, io, provenance  # noqa: E402


def main() -> int:
    df = io.load_panel()
    audit = clean.validate_panel(df, label=f"panel_{config.mode()}")
    yr_table = clean.summarise_by_year(df)
    out_t = config.tables_dir()
    out_t.mkdir(parents=True, exist_ok=True)
    t_path = out_t / "annual_panel_summary.csv"
    yr_table.to_csv(t_path, index=False)
    provenance.write_metrics("validation", audit, artifacts=[t_path])
    print(f"[02_validate] Verified {audit['total_rows']} rows ({audit['analytic_boroughs']} analytic boroughs).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
