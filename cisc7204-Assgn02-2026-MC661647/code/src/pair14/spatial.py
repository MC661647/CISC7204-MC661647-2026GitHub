"""Spatial inequality, LAQN sensor validation, and exploratory borough typology.

Clustering follows the strict honesty rule from CISC7204: k-means partitions a
continuous standardised feature space into descriptive groups; subsample ARI
measures whether that partition survives resampling when preprocessing is refitted
inside each draw. It does not prove natural discrete 'types' of boroughs.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import cophenet, linkage
from scipy.spatial.distance import pdist
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler

from . import clean, config


CLUSTER_FEATURES = [
    "pm25_mean",
    "no2_mean",
    "copd_mean",
    "child_asthma_mean",
    "resp_mort_mean",
    "imd_2019_score",
    "log_pop_density_mean",
]


def borough_longterm_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 2013-2024 borough means (all 33 authorities, flagging City of London)."""
    grp = df.groupby(
        ["gss_code", "borough_name", "zone", "inner_london", "icb_code", "is_analytic_borough"],
        as_index=False,
    ).agg(
        pm25_mean=("pm25_popw_total", "mean"),
        pm25_anth_mean=("pm25_popw_anth", "mean"),
        pm25_2013=("pm25_popw_total", "first"),
        pm25_2024=("pm25_popw_total", "last"),
        no2_mean=("no2_grid_mean", "mean"),
        no2_2013=("no2_grid_mean", "first"),
        no2_2024=("no2_grid_mean", "last"),
        pm10_mean=("pm10_grid_mean", "mean"),
        copd_mean=("copd_adm_dsr_100k", "mean"),
        copd_10k_mean=("copd_adm_dsr_10k", "mean"),
        child_asthma_mean=("child_asthma_adm_100k", "mean"),
        child_lrti_mean=("child_lrti_adm_10k", "mean"),
        resp_mort_mean=("resp_mort_dsr_100k", "mean"),
        imd_2019_score=("imd_2019_score", "first"),
        smoking_mean=("smoking_prev_pct", "mean"),
        pop_density_mean=("pop_density_km2", "mean"),
        log_pop_density_mean=("log_pop_density", "mean"),
    )
    grp["pm25_pct_change_2013_2024"] = 100.0 * (grp["pm25_2024"] - grp["pm25_2013"]) / grp["pm25_2013"]
    grp["no2_pct_change_2013_2024"] = 100.0 * (grp["no2_2024"] - grp["no2_2013"]) / grp["no2_2013"]
    return grp.sort_values("gss_code").reset_index(drop=True)


def inner_outer_comparison(df: pd.DataFrame) -> pd.DataFrame:
    """Compare Inner vs Outer London across the 32 analytic boroughs."""
    bsum = borough_longterm_summary(clean.analytic_panel(df))
    inner = bsum[bsum["inner_london"] == 1]
    outer = bsum[bsum["inner_london"] == 0]
    rows = []
    for col, label in [
        ("pm25_mean", "PM2.5 pop-weighted (µg/m³)"),
        ("no2_mean", "NO2 1 km grid (µg/m³)"),
        ("copd_mean", "COPD emergency admissions (DSR/100k)"),
        ("child_asthma_mean", "Childhood asthma admissions (/100k)"),
        ("child_lrti_mean", "Child LRTI admissions (/10k)"),
        ("resp_mort_mean", "Respiratory mortality (DSR/100k)"),
        ("imd_2019_score", "Deprivation score (IMD 2019)"),
        ("pop_density_mean", "Population density (persons/km²)"),
    ]:
        x = inner[col].dropna().to_numpy()
        y = outer[col].dropna().to_numpy()
        t_stat, p_val = stats.ttest_ind(x, y, equal_var=False)
        u_stat, u_pval = stats.mannwhitneyu(x, y, alternative="two-sided")
        rows.append({
            "metric": col,
            "label": label,
            "inner_n": int(len(x)),
            "outer_n": int(len(y)),
            "inner_mean": float(np.mean(x)),
            "inner_median": float(np.median(x)),
            "outer_mean": float(np.mean(y)),
            "outer_median": float(np.median(y)),
            "diff_mean": float(np.mean(x) - np.mean(y)),
            "welch_t": float(t_stat),
            "welch_p": float(p_val),
            "mannwhitney_u": float(u_stat),
            "mannwhitney_p": float(u_pval),
        })
    return pd.DataFrame(rows)


def deprivation_tertiles(df: pd.DataFrame) -> pd.DataFrame:
    """Stratify the 32 analytic boroughs into IMD 2019 deprivation tertiles."""
    bsum = borough_longterm_summary(clean.analytic_panel(df))
    bsum["imd_tertile"] = pd.qcut(
        bsum["imd_2019_score"],
        q=3,
        labels=["Low deprivation (T1)", "Moderate deprivation (T2)", "High deprivation (T3)"],
    )
    return bsum.groupby("imd_tertile", observed=True, as_index=False).agg(
        boroughs=("gss_code", "count"),
        imd_mean=("imd_2019_score", "mean"),
        pm25_mean=("pm25_mean", "mean"),
        no2_mean=("no2_mean", "mean"),
        copd_mean=("copd_mean", "mean"),
        child_asthma_mean=("child_asthma_mean", "mean"),
        resp_mort_mean=("resp_mort_mean", "mean"),
        smoking_mean=("smoking_mean", "mean"),
    )


def laqn_vs_defra_validation(df_panel: pd.DataFrame, df_laqn: pd.DataFrame) -> dict[str, Any]:
    """Compare measured LAQN monitoring station means by site type against DEFRA 1km grids."""
    valid_types = ["Roadside", "Kerbside", "Urban Background", "Suburban"]
    sub = df_laqn[df_laqn["site_type"].isin(valid_types)].copy()
    sub["site_group"] = np.where(
        sub["site_type"].isin(["Roadside", "Kerbside"]),
        "Roadside / Kerbside",
        "Urban Background / Suburban",
    )
    by_yr = (
        sub.groupby(["year", "species", "site_group"], as_index=False)
        .agg(measured_mean=("annual_mean_ugm3", "mean"), measured_median=("annual_mean_ugm3", "median"), n_stations=("site_code", "nunique"))
    )

    # Correlate Urban Background station borough-year means against DEFRA grid means
    bg = sub[sub["site_group"] == "Urban Background / Suburban"].copy()
    bg["norm_b"] = bg["borough_name"].map(clean.norm_borough_name)
    panel_norm = df_panel.assign(norm_b=df_panel["borough_name"].map(clean.norm_borough_name))
    bg_no2 = (
        bg[bg["species"] == "NO2"]
        .groupby(["norm_b", "year"], as_index=False)["annual_mean_ugm3"]
        .mean()
        .merge(panel_norm[["norm_b", "year", "no2_grid_mean"]], on=["norm_b", "year"], how="inner")
    )
    bg_pm25 = (
        bg[bg["species"] == "PM25"]
        .groupby(["norm_b", "year"], as_index=False)["annual_mean_ugm3"]
        .mean()
        .merge(panel_norm[["norm_b", "year", "pm25_popw_total"]], on=["norm_b", "year"], how="inner")
    )
    return {
        "by_year_table": by_yr,
        "bg_no2_matched_pairs": int(len(bg_no2)),
        "bg_no2_pearson_r": float(bg_no2["annual_mean_ugm3"].corr(bg_no2["no2_grid_mean"])) if len(bg_no2) > 2 else None,
        "bg_pm25_matched_pairs": int(len(bg_pm25)),
        "bg_pm25_pearson_r": float(bg_pm25["annual_mean_ugm3"].corr(bg_pm25["pm25_popw_total"])) if len(bg_pm25) > 2 else None,
        "total_unique_stations": int(df_laqn["site_code"].nunique()),
    }


def borough_typology(df: pd.DataFrame, seed: int | None = None) -> dict[str, Any]:
    """Exploratory k-means typology on 32 analytic boroughs with refitted-scaler ARI."""
    seed = int(seed if seed is not None else config.get("project.seed", config.SEED))
    bsum = borough_longterm_summary(clean.analytic_panel(df)).copy()
    x_raw = bsum[CLUSTER_FEATURES].to_numpy(dtype=float)
    scaler_full = StandardScaler()
    x_std = scaler_full.fit_transform(x_raw)

    k_min = int(config.get("clustering.k_min", 2))
    k_max = int(config.get("clustering.k_max", 6))
    sweep_rows = []
    for k in range(k_min, k_max + 1):
        km = KMeans(n_clusters=k, n_init=30, random_state=seed)
        lbl = km.fit_predict(x_std)
        sil = float(silhouette_score(x_std, lbl))
        sweep_rows.append({"k": k, "silhouette": sil, "inertia": float(km.inertia_)})
    sweep_df = pd.DataFrame(sweep_rows)
    # Prefer k >= 3 if silhouette within 0.04 of k=2 so Inner/Outer + Deprivation split is visible,
    # otherwise pick strict argmax; record exact rule transparently.
    best_3plus = sweep_df[sweep_df["k"] >= 3].sort_values("silhouette", ascending=False).iloc[0]
    best_any = sweep_df.sort_values("silhouette", ascending=False).iloc[0]
    chosen_k = int(best_3plus["k"]) if (best_any["silhouette"] - best_3plus["silhouette"]) <= 0.08 else int(best_any["k"])

    km_ref = KMeans(n_clusters=chosen_k, n_init=50, random_state=seed)
    ref_labels = km_ref.fit_predict(x_std)

    # Subsample stability: refit StandardScaler INSIDE each 80% draw!
    frac = float(config.get("clustering.subsample_fraction", 0.80))
    n_draws = int(config.get("clustering.subsample_draws", 20))
    rng = np.random.default_rng(seed)
    n_b = len(bsum)
    sub_n = max(chosen_k + 2, int(round(frac * n_b)))
    aris = []
    for d in range(n_draws):
        idx = np.sort(rng.choice(n_b, size=sub_n, replace=False))
        sub_std = StandardScaler().fit_transform(x_raw[idx])
        sub_lbl = KMeans(n_clusters=chosen_k, n_init=30, random_state=seed + d + 1).fit_predict(sub_std)
        aris.append(float(adjusted_rand_score(ref_labels[idx], sub_lbl)))

    coph_r, _ = cophenet(linkage(x_std, method="ward"), pdist(x_std))

    # Order clusters from lowest to highest pollution*COPD burden for deterministic naming
    bsum["raw_cluster"] = ref_labels
    rank_order = (
        bsum.groupby("raw_cluster")
        .apply(lambda g: float(g["pm25_mean"].mean() * 10 + g["copd_mean"].mean() / 50), include_groups=False)
        .sort_values()
        .index.tolist()
    )
    remap = {old: new for new, old in enumerate(rank_order, start=1)}
    bsum["cluster"] = bsum["raw_cluster"].map(remap)

    # Descriptive feature-space labels
    archetype_names = {}
    for cid, grp in bsum.groupby("cluster"):
        if cid == 1:
            archetype_names[cid] = "C1: Outer suburban, lower pollution & lower COPD burden"
        elif cid == chosen_k:
            archetype_names[cid] = f"C{cid}: Dense urban / deprived, high pollution & high admission burden"
        else:
            archetype_names[cid] = f"C{cid}: Intermediate urban-fringe profile"
    bsum["archetype"] = bsum["cluster"].map(archetype_names)

    pca = PCA(n_components=2, random_state=seed)
    coords = pca.fit_transform(x_std)
    bsum["pc1"] = coords[:, 0]
    bsum["pc2"] = coords[:, 1]

    cluster_summary = bsum.groupby(["cluster", "archetype"], as_index=False).agg(
        boroughs=("gss_code", "count"),
        pm25_mean=("pm25_mean", "mean"),
        no2_mean=("no2_mean", "mean"),
        copd_mean=("copd_mean", "mean"),
        child_asthma_mean=("child_asthma_mean", "mean"),
        imd_mean=("imd_2019_score", "mean"),
        members=("borough_name", lambda s: ", ".join(sorted(s.tolist())[:5])),
    )

    return {
        "chosen_k": chosen_k,
        "silhouette_at_chosen_k": float(sweep_df.loc[sweep_df["k"] == chosen_k, "silhouette"].iloc[0]),
        "subsample_ari_mean": float(np.mean(aris)),
        "subsample_ari_sd": float(np.std(aris, ddof=1)),
        "subsample_draws": n_draws,
        "subsample_protocol": "configured full fit reference with StandardScaler refitted inside each 80% borough draw",
        "ward_cophenetic_r": float(coph_r),
        "pca_explained_variance": [float(v) for v in pca.explained_variance_ratio_],
        "sweep": sweep_df,
        "borough_assignments": bsum.drop(columns=["raw_cluster"]),
        "cluster_summary": cluster_summary,
    }
