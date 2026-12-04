"""Content-hash provenance, strict JSON serialization, and figure sidecars.

Every metric file and saved figure records the SHA-256 digest of the active panel
and configuration so stale outputs or fixture-vs-real mix-ups fail loudly.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from . import config


def file_digest(path: Path) -> str:
    if not path.exists():
        return "missing"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def signature() -> dict[str, Any]:
    return {
        "mode": config.mode(),
        "panel_file": str(config.panel_file().relative_to(config.ROOT)),
        "panel_sha256": file_digest(config.panel_file()),
        "config_sha256": file_digest(config.ROOT / "config" / "project.yaml"),
        "crosswalk_sha256": file_digest(config.crosswalk_file()),
    }


def json_safe(obj: Any) -> Any:
    """Convert numpy/pandas objects to strict RFC-8259 JSON (NaN/Inf -> None)."""
    if isinstance(obj, dict):
        return {str(k): json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [json_safe(v) for v in obj]
    if isinstance(obj, pd.DataFrame):
        return json_safe(obj.to_dict(orient="records"))
    if isinstance(obj, pd.Series):
        return json_safe(obj.to_dict())
    if isinstance(obj, (np.integer, int)):
        return int(obj)
    if isinstance(obj, (np.floating, float)):
        val = float(obj)
        return None if (math.isnan(val) or math.isinf(val)) else val
    if isinstance(obj, (np.bool_, bool)):
        return bool(obj)
    if obj is None or (isinstance(obj, float) and math.isnan(obj)):
        return None
    try:
        if pd.isna(obj):
            return None
    except Exception:
        pass
    return obj


def write_metrics(name: str, payload: dict[str, Any], artifacts: list[Path] | None = None) -> Path:
    out_dir = config.metrics_dir()
    out_dir.mkdir(parents=True, exist_ok=True)
    enriched = dict(payload)
    enriched["run_signature"] = signature()
    enriched["generated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if artifacts:
        enriched["artifact_sha256"] = {
            str(p.relative_to(config.ROOT)): file_digest(p) for p in artifacts if p.exists()
        }
    clean_payload = json_safe(enriched)
    target = out_dir / f"{name}.json"
    # allow_nan=False enforces strict JSON with zero unquoted NaN/Infinity tokens.
    target.write_text(json.dumps(clean_payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return target


def write_figure_sidecar(fig_path: Path, metadata: dict[str, Any]) -> Path:
    sidecar = fig_path.with_suffix(".json")
    payload = {
        "figure": fig_path.name,
        "figure_sha256": file_digest(fig_path),
        "run_signature": signature(),
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **metadata,
    }
    sidecar.write_text(json.dumps(json_safe(payload), indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return sidecar


def check(record: dict[str, Any]) -> None:
    sig = record.get("run_signature", {})
    cur = signature()
    for k, v in sig.items():
        if k in cur and cur[k] != v:
            raise ValueError(f"Stale provenance on {k}: recorded {v!r} != current {cur[k]!r}")
    for rel_path, expected_hash in record.get("artifact_sha256", {}).items():
        actual = file_digest(config.ROOT / rel_path)
        if actual != expected_hash:
            raise ValueError(f"Detected modified result on {rel_path}: {actual} != {expected_hash}")
