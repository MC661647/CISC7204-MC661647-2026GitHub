"""Canonical column schema, units, and Okabe-Ito colorblind-safe visual tokens.

All raw source column names are translated once during `clean.py`. Downstream
analysis, figures, notebooks, and dashboard modules speak exclusively the snake_case
column names registered here.
"""

from __future__ import annotations

STUDY_YEARS = list(range(2013, 2025))
COVID_YEARS = [2020, 2021]
SUPPRESSED_AUTHORITY_GSS = "E09000001"  # City of London (small resident denominator)

# Okabe-Ito (2008) colorblind-safe categorical palette
OKABE_ITO = {
    "navy": "#0072B2",
    "vermilion": "#D55E00",
    "bluish_green": "#009E73",
    "orange": "#E69F00",
    "sky_blue": "#56B4E9",
    "reddish_purple": "#CC79A7",
    "yellow": "#F0E442",
    "slate": "#334155",
    " charcoal": "#1E293B",
}

POLLUTANT_META = {
    "pm25_popw_total": {
        "label": "Population-weighted PM2.5 (total)",
        "short": "PM2.5 (pop-weighted)",
        "unit": "µg/m³",
        "who_2021": 5.0,
        "uk_target": 10.0,
        "color": OKABE_ITO["vermilion"],
    },
    "pm25_popw_anth": {
        "label": "Population-weighted PM2.5 (anthropogenic)",
        "short": "PM2.5 (anthropogenic)",
        "unit": "µg/m³",
        "who_2021": 5.0,
        "uk_target": 10.0,
        "color": OKABE_ITO["orange"],
    },
    "pm25_grid_mean": {
        "label": "Spatial 1 km grid mean PM2.5",
        "short": "PM2.5 (1 km grid)",
        "unit": "µg/m³",
        "who_2021": 5.0,
        "uk_target": 10.0,
        "color": OKABE_ITO["reddish_purple"],
    },
    "no2_grid_mean": {
        "label": "Spatial 1 km grid mean NO2",
        "short": "NO2 (1 km grid)",
        "unit": "µg/m³",
        "who_2021": 10.0,
        "uk_target": 40.0,
        "color": OKABE_ITO["navy"],
    },
    "pm10_grid_mean": {
        "label": "Spatial 1 km grid mean PM10",
        "short": "PM10 (1 km grid)",
        "unit": "µg/m³",
        "who_2021": 15.0,
        "uk_target": 40.0,
        "color": OKABE_ITO["sky_blue"],
    },
}

OUTCOME_META = {
    "copd_adm_dsr_100k": {
        "iid": 92302,
        "label": "COPD emergency admissions (35+ yrs, DSR)",
        "short": "COPD admissions (35+)",
        "unit": "per 100,000",
        "count_col": "copd_adm_count",
        "denom_col": "pop_35plus",
        "years": (2013, 2023),
        "color": OKABE_ITO["vermilion"],
    },
    "child_asthma_adm_100k": {
        "iid": 90810,
        "label": "Childhood asthma admissions (<19 yrs)",
        "short": "Paediatric asthma (<19)",
        "unit": "per 100,000",
        "count_col": "child_asthma_adm_count",
        "denom_col": "pop_0_18",
        "years": (2013, 2024),
        "color": OKABE_ITO["navy"],
    },
    "child_lrti_adm_10k": {
        "iid": 94195,
        "label": "Early-childhood LRTI admissions (0-4 yrs)",
        "short": "Child LRTI (0-4 yrs)",
        "unit": "per 10,000",
        "count_col": "child_lrti_adm_count",
        "denom_col": "pop_0_4",
        "years": (2013, 2024),
        "color": OKABE_ITO["bluish_green"],
    },
    "resp_mort_dsr_100k": {
        "iid": 93963,
        "label": "All-age respiratory mortality (DSR)",
        "short": "Respiratory mortality",
        "unit": "per 100,000",
        "count_col": "resp_mort_count",
        "denom_col": "pop_all_ohid",
        "years": (2013, 2024),
        "color": OKABE_ITO["reddish_purple"],
    },
}

REQUIRED_PANEL_COLUMNS = [
    "gss_code",
    "year",
    "borough_name",
    "zone",
    "inner_london",
    "icb_code",
    "land_area_km2",
    "pm25_popw_total",
    "pm25_popw_nonanth",
    "pm25_popw_anth",
    "no2_grid_mean",
    "pm10_grid_mean",
    "pm25_grid_mean",
    "population_gla",
    "pop_density_km2",
    "log_pop_density",
    "imd_2019_score",
    "smoking_prev_pct",
    "copd_adm_dsr_100k",
    "child_asthma_adm_100k",
    "child_lrti_adm_10k",
    "resp_mort_dsr_100k",
    "is_analytic_borough",
    "covid_regime",
    "period_regime",
]
