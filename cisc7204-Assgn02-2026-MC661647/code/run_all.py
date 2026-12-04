"""Run the CISC7204 Pair 14 analysis pipeline without requiring GNU make.

    python run_all.py --stage smoke      # synthetic fixture, <10s, zero network
    python run_all.py --stage data       # verify/download raw data & build master panel
    python run_all.py --stage pipeline   # run every empirical analysis & figure stage
    python run_all.py --stage dashboard  # launch interactive Plotly Dash app
    python run_all.py --list
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STAGES: dict[str, tuple[str, str | None]] = {
    "sample": ("00_make_sample", "sample"),
    "data": ("01_acquire_and_build", "full"),
    "validate": ("02_validate", None),
    "spatial-temporal": ("03_spatial_and_temporal", None),
    "models": ("04_models_and_lags", None),
    "sensitivity": ("05_sensitivity", None),
    "figures": ("06_figures", None),
}

PIPELINE = ["validate", "spatial-temporal", "models", "sensitivity", "figures"]


def run_script(script_stem: str, forced_mode: str | None) -> None:
    env = dict(os.environ)
    if forced_mode:
        env["PAIR14_MODE"] = forced_mode
    cmd = [sys.executable, str(ROOT / "src" / "scripts" / f"{script_stem}.py")]
    print(f"\n$ {' '.join(cmd)} [PAIR14_MODE={env.get('PAIR14_MODE', 'full')}]", flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--stage", default="pipeline", choices=[*STAGES, "pipeline", "smoke", "dashboard"])
    parser.add_argument("--list", action="store_true")
    args = parser.parse_args()

    if args.list:
        for k in STAGES:
            print(f"  {k:18s} {'(synthetic fixture)' if k == 'sample' else ''}")
        print("  pipeline           validate + spatial-temporal + models + sensitivity + figures")
        print("  smoke              sample + pipeline in isolated PAIR14_MODE=sample")
        print("  dashboard          launch dashboard/app.py")
        return 0

    t0 = time.time()
    if args.stage == "smoke":
        run_script("00_make_sample", "sample")
        for st in PIPELINE:
            run_script(STAGES[st][0], "sample")
    elif args.stage == "dashboard":
        subprocess.run([sys.executable, str(ROOT / "dashboard" / "app.py")], cwd=ROOT, check=True)
    elif args.stage == "pipeline":
        mode_now = os.environ.get("PAIR14_MODE", "full")
        for st in PIPELINE:
            run_script(STAGES[st][0], mode_now)
    else:
        script_stem, f_mode = STAGES[args.stage]
        run_script(script_stem, f_mode)

    print(f"\n[run_all] Completed stage={args.stage!r} in {time.time() - t0:.1f}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
