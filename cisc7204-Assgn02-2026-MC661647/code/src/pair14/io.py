"""Typed dataset and GeoJSON loaders for Pair 14."""

from __future__ import annotations

import json
from typing import Any

import geopandas as gpd
import pandas as pd

from . import config


def load_panel() -> pd.DataFrame:
    path = config.panel_file()
    if not path.exists():
        raise FileNotFoundError(
            f"Panel file {path} not found for mode={config.mode()!r}. "
            "Run `python run_all.py --stage smoke` or `--stage data` first."
        )
    df = pd.read_csv(path)
    df["is_analytic_borough"] = df["is_analytic_borough"].astype(bool)
    df["inner_london"] = df["inner_london"].astype(int)
    df["covid_regime"] = df["covid_regime"].astype(int)
    df["year"] = df["year"].astype(int)
    return df


def load_icb() -> pd.DataFrame:
    path = config.icb_file()
    if not path.exists():
        raise FileNotFoundError(f"ICB file {path} not found.")
    df = pd.read_csv(path)
    df["year"] = df["year"].astype(int)
    df["indicator_id"] = df["indicator_id"].astype(int)
    return df


def load_laqn() -> pd.DataFrame:
    path = config.laqn_file()
    if not path.exists():
        raise FileNotFoundError(f"LAQN station file {path} not found.")
    df = pd.read_csv(path)
    df["year"] = df["year"].astype(int)
    return df


def load_borough_gdf() -> gpd.GeoDataFrame:
    return gpd.read_file(config.geojson_file())


def load_borough_geojson() -> dict[str, Any]:
    return json.loads(config.geojson_file().read_text(encoding="utf-8"))
