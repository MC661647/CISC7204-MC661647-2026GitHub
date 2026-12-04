"""Comprehensive pytest suite protecting data contracts, regression rank, provenance, and dashboard callbacks."""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest

import captions
import data_access
from pair14 import clean, config, io, models, provenance, schema, sensitivity, spatial, temporal


# 1. Schema, Normalization & Suppression Contracts
def test_westminster_and_prefix_normalization():
    assert clean.norm_borough_name("City of Westminster") == "westminster"
    assert clean.norm_borough_name("Royal Borough of Kensington & Chelsea") == "kensington and chelsea"
    assert clean.norm_borough_name("Kingston-upon-Thames") == "kingston upon thames"


def test_panel_validation_passes_and_preserves_city_suppression(panel):
    audit = clean.validate_panel(panel, "test_fixture")
    assert audit["total_rows"] == 396
    assert audit["authorities_total"] == 33
    assert audit["analytic_boroughs"] == 32
    assert audit["analytic_rows"] == 384
    assert audit["duplicate_rate"] == 0.0
    city = panel[panel["gss_code"] == "E09000001"]
    assert city["copd_adm_dsr_100k"].isna().all()
    assert city["pm25_popw_total"].notna().all()


def test_validate_rejects_duplicate_borough_year(panel):
    dup = pd.concat([panel, panel.iloc[:1]], ignore_index=True)
    with pytest.raises(ValueError, match="Duplicate"):
        clean.validate_panel(dup, "corrupt_dup")


def test_validate_rejects_zero_imputed_city_of_london(panel):
    bad = panel.copy()
    bad.loc[bad["gss_code"] == "E09000001", "copd_adm_dsr_100k"] = 0.0
    with pytest.raises(ValueError, match="City of London"):
        clean.validate_panel(bad, "zero_imputed_city")


def test_sample_mode_paths_never_touch_real_outputs(monkeypatch):
    monkeypatch.setenv("PAIR14_MODE", "sample")
    assert "sample" in config.tables_dir().parts
    assert "sample" in config.metrics_dir().parts
    assert "sample" in config.figures_dir().parts
    monkeypatch.setenv("PAIR14_MODE", "full")
    assert "sample" not in config.tables_dir().parts


# 2. Spatial, Typology & Temporal Contracts
def test_inner_outer_borough_counts_sum_to_32(panel):
    comp = spatial.inner_outer_comparison(panel)
    assert len(comp) == 8
    assert (comp["inner_n"] == 13).all()
    assert (comp["outer_n"] == 19).all()


def test_typology_refits_scaler_inside_subsamples(panel):
    typ = spatial.borough_typology(panel, seed=99)
    assert 2 <= typ["chosen_k"] <= 6
    assert -1.0 <= typ["subsample_ari_mean"] <= 1.0
    assert "StandardScaler refitted inside each 80% borough draw" in typ["subsample_protocol"]
    assert typ["cluster_summary"]["boroughs"].sum() == 32


def test_who_compliance_bounds(panel):
    who = temporal.who_compliance_by_year(panel)
    assert len(who) == 12
    assert who["pct_pm25_exceed_who5"].between(0.0, 100.0).all()


def test_covid_break_computes_2020_drop(panel, icb):
    brk = temporal.covid_structural_break(panel, icb)
    assert len(brk["regime_table"]) == 4
    assert brk["pct_change_2020_vs_2017_2019"]["copd_dsr_mean"] < 0


# 3. Statistical Modeling, Full Rank & Lag Contracts
def test_borough_cluster_bootstrap_brackets_point_estimate(panel):
    res = models.bootstrap_corr_borough_cluster(panel, "pm25_popw_total", "copd_adm_dsr_100k", reps=80, seed=11)
    assert res["n_boroughs"] == 32
    assert res["pearson_ci_low"] <= res["pearson_r"] <= res["pearson_ci_high"]


def test_rank_deficient_matrix_raises_immediately():
    x = np.array([[1.0, 2.0, 3.0], [1.0, 4.0, 5.0], [1.0, 6.0, 7.0], [1.0, 8.0, 9.0]])
    # col2 = col0 + col1 -> rank 2 < 3!
    x[:, 2] = x[:, 0] + x[:, 1]
    with pytest.raises(ValueError, match="Rank-deficient"):
        models.assert_full_rank(x, "collinear_test")


def test_progressive_panel_and_glm_models_succeed(panel):
    res = models.fit_progressive_panel_models(panel, "copd_adm_dsr_100k", "pm25_popw_total")
    assert len(res["table"]) == 4
    assert res["glm_rate_model"]["irr_per_1ugm3"] > 0
    assert (res["vif"]["vif"] > 0).all()


def test_lag_models_preserve_panel_boundaries(panel):
    lags = models.fit_lag_models(panel)
    # Lag 1 drops 1 year per borough (32 rows), Lag 2 drops 2 years per borough (64 rows)
    c0 = lags[(lags["outcome"] == "resp_mort_dsr_100k") & (lags["pollutant"] == "pm25_popw_total")]
    n_by_lag = dict(zip(c0["lag_spec"], c0["n_obs"]))
    assert n_by_lag["Lag 0 (same year t)"] - n_by_lag["Lag 1 (prior year t-1)"] == 32
    assert n_by_lag["Lag 1 (prior year t-1)"] - n_by_lag["Lag 2 (two years prior t-2)"] == 32


def test_sensitivity_grid_and_icb_macro(panel, icb):
    sens = sensitivity.covid_and_metric_sensitivity(panel)
    assert len(sens) == 36
    icb_res = sensitivity.icb_all_ages_macro_check(panel, icb)
    assert icb_res["icbs"] == 5
    assert icb_res["n_icb_years"] == 60


# 4. Strict JSON Provenance & Tamper Detection
def test_strict_json_converts_nan_and_inf_to_null():
    raw = {"ok": 1.5, "nan_val": float("nan"), "inf_val": float("inf")}
    cleaned = provenance.json_safe(raw)
    dumped = json.dumps(cleaned, allow_nan=False)
    parsed = json.loads(dumped)
    assert parsed["nan_val"] is None and parsed["inf_val"] is None


def test_provenance_detects_tampered_artifact(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "project.yaml").write_text("seed: 1\n", encoding="utf-8")
    (tmp_path / "config" / "defra_la_crosswalk.csv").write_text("gss_code\nE09000001\n", encoding="utf-8")
    (tmp_path / "data" / "sample").mkdir(parents=True)
    (tmp_path / "data" / "sample" / "london_air_health_sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")
    art = tmp_path / "table.csv"
    art.write_text("x\n1\n", encoding="utf-8")
    m_path = provenance.write_metrics("unit_check", {"v": 1}, artifacts=[art])
    rec = json.loads(m_path.read_text(encoding="utf-8"))
    provenance.check(rec)
    art.write_text("x\n999\n", encoding="utf-8")
    with pytest.raises(ValueError, match="modified result"):
        provenance.check(rec)


# 5. Dashboard Pure Callbacks & Empty-Slice Safety
def test_dashboard_callbacks_and_empty_frame_safety(panel):
    geo = io.load_borough_geojson()
    sliced = data_access.filter_panel(panel, years=(2015, 2022), zone="Inner London", exclude_covid=True)
    assert (sliced["zone"] == "Inner London").all()
    assert not sliced["year"].isin([2020, 2021]).any()

    kpis = captions.kpi_summary(sliced, "pm25_popw_total", "copd_adm_dsr_100k")
    assert "Median" in kpis["pollutant_kpi"] and "mean" in kpis["pollutant_kpi"]

    f1 = data_access.build_choropleth_figure(sliced, geo, "pm25_popw_total", selected_gss="E09000007")
    f2 = data_access.build_trajectory_figure(sliced, "pm25_popw_total", "copd_adm_dsr_100k", selected_gss="E09000007")
    f3 = data_access.build_scatter_figure(sliced, "pm25_popw_total", "copd_adm_dsr_100k")
    assert len(f1.data) >= 1 and len(f2.data) >= 1 and len(f3.data) >= 1

    # Empty slice must never raise or print raw NaN
    empty = sliced.iloc[0:0]
    ekpi = captions.kpi_summary(empty)
    assert "No records match" in ekpi["headline"]
    assert "nan" not in ekpi["pollutant_kpi"].lower()


# 6. Empirical Full-Panel Pinning Tests (run when processed full panel is present)
def test_empirical_full_panel_pins_headline_numbers(monkeypatch):
    full_csv = ROOT_REAL / "data" / "processed" / "london_air_health.csv"
    if not full_csv.exists():
        pytest.skip("Real processed panel not present")
    monkeypatch.setenv("PAIR14_MODE", "full")
    real_df = io.load_panel()
    audit = clean.validate_panel(real_df, "empirical_pin")
    assert audit["defra_vs_ohid_pm25_max_abs_diff"] < 0.001
    yr_s = clean.summarise_by_year(real_df).set_index("year")
    assert yr_s.loc[2013, "pm25_mean"] == pytest.approx(14.11, abs=0.05)
    assert yr_s.loc[2024, "pm25_mean"] == pytest.approx(8.91, abs=0.05)
    assert yr_s.loc[2013, "copd_dsr_mean"] == pytest.approx(445.64, abs=0.5)
    assert yr_s.loc[2020, "copd_dsr_mean"] == pytest.approx(213.93, abs=0.5)


ROOT_REAL = Path(__file__).resolve().parents[1]
