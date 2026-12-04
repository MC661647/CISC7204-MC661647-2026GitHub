"""Configuration and mode-isolated path resolution for Pair 14.

Why mode isolation matters: `make smoke` and `pytest` exercise every stage on a
deterministic synthetic fixture (`PAIR14_MODE=sample`). Writing fixture outputs to
isolated `outputs/*/sample` and `figures/sample` directories guarantees that synthetic
numbers can never overwrite or masquerade as empirical Greater London findings.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[2]
MODE_ENV = "PAIR14_MODE"
SEED = 20261129


def mode() -> str:
    """Return 'sample' when running offline fixture tests, else 'full'."""
    val = os.environ.get(MODE_ENV, "full").strip().lower()
    if val not in {"full", "sample"}:
        raise ValueError(f"Unsupported {MODE_ENV}={val!r}; expected 'full' or 'sample'.")
    return val


def load_yaml() -> dict[str, Any]:
    cfg_path = ROOT / "config" / "project.yaml"
    return yaml.safe_load(cfg_path.read_text(encoding="utf-8"))


def get(dotted_key: str, default: Any = None) -> Any:
    node: Any = load_yaml()
    for part in dotted_key.split("."):
        if not isinstance(node, dict) or part not in node:
            return default
        node = node[part]
    return node


def data_dir() -> Path:
    return ROOT / "data"


def raw_dir() -> Path:
    return ROOT / "data" / "raw"


def processed_dir() -> Path:
    return ROOT / "data" / ("sample" if mode() == "sample" else "processed")


def panel_file() -> Path:
    suffix = "_sample" if mode() == "sample" else ""
    return processed_dir() / f"london_air_health{suffix}.csv"


def icb_file() -> Path:
    suffix = "_sample" if mode() == "sample" else ""
    return processed_dir() / f"london_icb_respiratory{suffix}.csv"


def laqn_file() -> Path:
    suffix = "_sample" if mode() == "sample" else ""
    return processed_dir() / f"laqn_station_annual{suffix}.csv"


def geojson_file() -> Path:
    return ROOT / "data" / "processed" / "london_boroughs_wgs84.geojson"


def crosswalk_file() -> Path:
    return ROOT / "config" / "defra_la_crosswalk.csv"


def tables_dir() -> Path:
    base = ROOT / "outputs" / "tables"
    return base / "sample" if mode() == "sample" else base


def metrics_dir() -> Path:
    base = ROOT / "outputs" / "metrics"
    return base / "sample" if mode() == "sample" else base


def figures_dir() -> Path:
    base = ROOT / "figures"
    return base / "sample" if mode() == "sample" else base


def summarise() -> str:
    return (
        f"CISC7204 Pair 14 | mode={mode()} | panel={panel_file().relative_to(ROOT)} "
        f"| figures={figures_dir().relative_to(ROOT)}"
    )
