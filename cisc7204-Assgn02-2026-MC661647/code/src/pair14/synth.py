"""Synthetic fixture generator for offline smoke tests (`PAIR14_MODE=sample`).

Why this exists: automated tests and `make smoke` should verify every cleaning,
modelling, figure, and dashboard contract in seconds without touching the 393 MB
raw data store. All synthetic outputs carry explicit fixture flags and write only
under `data/sample/`, `outputs/*/sample/`, and `figures/sample/`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, schema


def make_sample_datasets(seed: int = 42) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    cw = pd.read_csv(config.crosswalk_file())
    rows = []
    for idx, b in cw.iterrows():
        gss = b["gss_code"]
        inner = int(b["inner_london"])
        imd = float(12.0 + 11.0 * inner + rng.normal(0, 4.5))
        base_smoke = float(12.5 + 2.5 * inner + rng.normal(0, 1.8))
        base_dens = float(8500 * inner + 4200 * (1 - inner) + rng.uniform(500, 3500))
        growth_b = float(rng.uniform(0.002, 0.018))
        for yr in schema.STUDY_YEARS:
            t = yr - 2013
            covid = int(yr in schema.COVID_YEARS)
            pm25_tot = max(6.2, 13.8 + 1.1 * inner - 0.44 * t - 1.5 * covid + rng.normal(0, 0.35))
            pm25_non = max(0.35, 1.9 - 0.12 * t)
            pm25_ant = max(4.5, pm25_tot - pm25_non)
            no2 = max(12.0, 27.0 + 6.5 * inner - 0.95 * t - 3.2 * covid + rng.normal(0, 0.8))
            pm10 = max(10.0, pm25_tot * 1.48 + rng.normal(0, 0.4))
            dens = base_dens * (1.0 + growth_b * t + rng.normal(0, 0.01))
            pop = dens * float(b["land_area_km2"])
            is_ana = gss != schema.SUPPRESSED_AUTHORITY_GSS

            if not is_ana:
                copd = np.nan
                asthma = np.nan
                lrti = np.nan
                mort = np.nan
                u75 = np.nan
                copd_c = np.nan
                asthma_c = np.nan
                lrti_c = np.nan
                mort_c = np.nan
            else:
                copd = (
                    np.nan
                    if yr == 2024
                    else max(90.0, 210.0 + 8.5 * imd + 11.0 * pm25_tot - 145.0 * covid + rng.normal(0, 22.0))
                )
                asthma = max(40.0, 95.0 + 2.4 * imd + 5.5 * pm25_tot - 75.0 * covid + rng.normal(0, 16.0))
                lrti = max(12.0, 85.0 + 5.2 * t - 95.0 * int(yr == 2020) + rng.normal(0, 12.0))
                mort = max(45.0, 72.0 + 1.8 * imd + 2.8 * pm25_tot - 18.0 * covid + rng.normal(0, 8.0))
                u75 = mort * 0.28
                copd_c = np.nan if yr == 2024 else round(copd * (pop * 0.52) / 1e5)
                asthma_c = round(asthma * (pop * 0.22) / 1e5)
                lrti_c = round(lrti * (pop * 0.065) / 1e4)
                mort_c = round(mort * pop / 1e5)

            rows.append({
                "gss_code": gss,
                "year": yr,
                "borough_name": b["borough_name"],
                "zone": b["zone"],
                "inner_london": inner,
                "icb_code": b["icb_code"],
                "land_area_km2": float(b["land_area_km2"]),
                "defra_uwe_code_2013_2020": str(b["defra_uwe_code_2013_2020"]),
                "pm25_popw_total": round(pm25_tot, 4),
                "pm25_popw_nonanth": round(pm25_non, 4),
                "pm25_popw_anth": round(pm25_ant, 4),
                "no2_grid_mean": round(no2, 4),
                "no2_grid_max": round(no2 * 1.28, 4),
                "pm10_grid_mean": round(pm10, 4),
                "pm25_grid_mean": round(pm25_tot * 0.985, 4),
                "n_grid_cells": max(3, int(round(float(b["land_area_km2"])))),
                "population_gla": round(pop),
                "pop_density_km2": round(dens, 2),
                "log_pop_density": float(np.log(dens)),
                "imd_2019_score": round(imd, 3),
                "imd_2025_score": round(imd * 1.01, 3),
                "copd_adm_dsr_100k": copd,
                "copd_adm_count": copd_c,
                "pop_35plus": round(pop * 0.52),
                "child_asthma_adm_100k": asthma,
                "child_asthma_adm_count": asthma_c,
                "pop_0_18": round(pop * 0.22),
                "child_lrti_adm_10k": lrti,
                "child_lrti_adm_count": lrti_c,
                "pop_0_4": round(pop * 0.065),
                "resp_mort_dsr_100k": mort,
                "resp_mort_count": mort_c,
                "pop_all_ohid": round(pop),
                "resp_u75_mort_dsr_100k": u75,
                "copd_qof_prev_pct": round(1.15 + 0.02 * imd, 2),
                "smoking_prev_pct": round(max(5.0, base_smoke - 0.35 * t + rng.normal(0, 0.6)), 2),
                "fuel_poverty_pct": round(9.5 + 0.25 * imd, 2) if yr >= 2019 else np.nan,
                "pm25_ohid_phof": round(pm25_tot, 4) if yr >= 2018 else np.nan,
                "pm25_attrib_mort_pct": round(pm25_tot * 0.62, 2) if yr >= 2018 else np.nan,
                "is_analytic_borough": is_ana,
                "covid_regime": covid,
                "period_regime": (
                    "Pre-COVID (2013-2019)"
                    if yr <= 2019
                    else ("COVID-19 Shock (2020-2021)" if covid else "Post-COVID ULEZ Era (2022-2024)")
                ),
                "copd_adm_dsr_10k": np.nan if pd.isna(copd) else copd / 10.0,
                "child_asthma_adm_10k": np.nan if pd.isna(asthma) else asthma / 10.0,
            })
    df_panel = pd.DataFrame(rows)

    # Synthetic ICB & NHS Region summary
    icb_rows = []
    for yr in schema.STUDY_YEARS:
        covid = int(yr in schema.COVID_YEARS)
        for code, nm, lvl in [
            ("E40000003", "London NHS Region", "NHS_Region"),
            ("QMJ", "NHS North Central London Integrated Care Board - QMJ", "ICB"),
            ("QMF", "NHS North East London Integrated Care Board - QMF", "ICB"),
            ("QRV", "NHS North West London Integrated Care Board - QRV", "ICB"),
            ("QKK", "NHS South East London Integrated Care Board - QKK", "ICB"),
            ("QWE", "NHS South West London Integrated Care Board - QWE", "ICB"),
        ]:
            val = 1280.0 - 580.0 * covid + rng.normal(0, 45.0)
            icb_rows.append({
                "geography_level": lvl,
                "area_code": code,
                "area_name": nm,
                "indicator_id": 93575,
                "indicator_name": "Emergency hospital admissions for respiratory disease",
                "age": "All ages",
                "time_period": f"{yr}/{str(yr+1)[-2:]}",
                "year": yr,
                "dsr_100k": round(val, 2),
                "admissions_count": 85000.0 if lvl == "NHS_Region" else 17000.0,
                "population": 8900000.0 if lvl == "NHS_Region" else 1780000.0,
                "ci_low": round(val - 18.0, 2),
                "ci_high": round(val + 18.0, 2),
            })
    df_icb = pd.DataFrame(icb_rows)

    # Synthetic LAQN station summary
    laqn_rows = []
    for yr in schema.STUDY_YEARS:
        t = yr - 2013
        for st_type, base_no2, base_pm25 in [("Roadside", 44.0, 14.5), ("Urban Background", 27.0, 12.2), ("Suburban", 21.0, 11.4)]:
            for idx_s in range(4):
                laqn_rows.append({
                    "year": yr,
                    "site_code": f"S_{st_type[:2].upper()}_{idx_s}",
                    "site_name": f"Westminster - Synthetic {st_type} {idx_s}",
                    "site_type": st_type,
                    "borough_name": "Westminster" if idx_s % 2 == 0 else "Barnet",
                    "latitude": 51.51 + rng.normal(0, 0.05),
                    "longitude": -0.12 + rng.normal(0, 0.08),
                    "species": "NO2",
                    "annual_mean_ugm3": round(max(10.0, base_no2 - 1.3 * t + rng.normal(0, 1.5)), 2),
                })
                laqn_rows.append({
                    "year": yr,
                    "site_code": f"S_{st_type[:2].upper()}_{idx_s}",
                    "site_name": f"Westminster - Synthetic {st_type} {idx_s}",
                    "site_type": st_type,
                    "borough_name": "Westminster" if idx_s % 2 == 0 else "Barnet",
                    "latitude": 51.51 + rng.normal(0, 0.05),
                    "longitude": -0.12 + rng.normal(0, 0.08),
                    "species": "PM25",
                    "annual_mean_ugm3": round(max(6.0, base_pm25 - 0.42 * t + rng.normal(0, 0.5)), 2),
                })
    df_laqn = pd.DataFrame(laqn_rows)
    return df_panel, df_icb, df_laqn


def write_sample_files(seed: int = 42) -> dict[str, str]:
    out = config.ROOT / "data" / "sample"
    out.mkdir(parents=True, exist_ok=True)
    df_p, df_i, df_l = make_sample_datasets(seed=seed)
    p1 = out / "london_air_health_sample.csv"
    p2 = out / "london_icb_respiratory_sample.csv"
    p3 = out / "laqn_station_annual_sample.csv"
    df_p.to_csv(p1, index=False)
    df_i.to_csv(p2, index=False)
    df_l.to_csv(p3, index=False)
    return {"panel": str(p1), "icb": str(p2), "laqn": str(p3)}
