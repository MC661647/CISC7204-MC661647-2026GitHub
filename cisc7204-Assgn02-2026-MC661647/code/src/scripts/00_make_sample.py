"""Generate synthetic sample fixtures for offline smoke testing."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import synth  # noqa: E402


def main() -> int:
    paths = synth.write_sample_files(seed=42)
    print(f"[00_make_sample] Wrote synthetic fixtures: {list(paths.keys())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
