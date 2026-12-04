"""Stage 01: Download UK open datasets (when missing) and build processed master panel.

Reproducible from scratch: verifies SHA-256 digests in `data/checksums.sha256`
when raw files are present, or downloads them from official UK-AIR DEFRA, OHID
Fingertips, Imperial College ERG LondonAir, and London Datastore URLs.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely import points

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from pair14 import clean, config  # noqa: E402

UA = "Mozilla/5.0 (compatible; Google-Agent; +https://developers.google.com/crawling/docs/crawlers-fetchers/google-agent)"

BOROUGH_TO_ICB = {
    "Barnet": "QMJ", "Camden": "QMJ", "Enfield": "QMJ", "Haringey": "QMJ", "Islington": "QMJ",
    "Barking and Dagenham": "QMF", "City of London": "QMF", "Hackney": "QMF",
    "Havering": "QMF", "Newham": "QMF", "Redbridge": "QMF", "Tower Hamlets": "QMF", "Waltham Forest": "QMF",
    "Brent": "QRV", "Ealing": "QRV", "Hammersmith and Fulham": "QRV", "Harrow": "QRV",
    "Hillingdon": "QRV", "Hounslow": "QRV", "Kensington and Chelsea": "QRV", "Westminster": "QRV",
    "Bexley": "QKK", "Bromley": "QKK", "Greenwich": "QKK", "Lambeth": "QKK", "Lewisham": "QKK", "Southwark": "QKK",
    "Croydon": "QWE", "Kingston upon Thames": "QWE", "Merton": "QWE",
    "Richmond upon Thames": "QWE", "Sutton": "QWE", "Wandsworth": "QWE",
}


def verify_or_download_raw() -> int:
    manifest_path = config.data_dir() / "raw_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError("Missing data/raw_manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    verified = 0
    for item in manifest:
        fpath = config.data_dir() / item["file"]
        if not fpath.exists() and item.get("url"):
            fpath.parent.mkdir(parents=True, exist_ok=True)
            req = urllib.request.Request(item["url"], headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as resp:
                fpath.write_bytes(resp.read())
        actual = hashlib.sha256(fpath.read_bytes()).hexdigest()
        if actual != item["sha256"]:
            raise ValueError(f"Checksum mismatch on {item['file']}: expected {item['sha256']}, got {actual}")
        verified += 1
    return verified


def rebuild_processed() -> None:
    raw_dir = config.raw_dir()
    proc_dir = config.ROOT / "data" / "processed"
    proc_dir.mkdir(parents=True, exist_ok=True)

    gis_zip = raw_dir / "london_datastore" / "statistical-gis-boundaries-london.zip"
    extract_dir = raw_dir / "london_datastore" / "gis_extracted"
    if not extract_dir.exists():
        with zipfile.ZipFile(gis_zip, "r") as zf:
            for m in zf.namelist():
                if "ESRI/London_Borough_Excluding_MHW" in m:
                    zf.extract(m, extract_dir)
    shp_path = next(extract_dir.rglob("London_Borough_Excluding_MHW.shp"))
    gdf = gpd.read_file(shp_path).sort_values("GSS_CODE").reset_index(drop=True)
    gdf["inner_london"] = gdf["ONS_INNER"].eq("T").astype(int)
    gdf["zone"] = np.where(gdf["inner_london"] == 1, "Inner London", "Outer London")
    gdf["icb_code"] = gdf["NAME"].map(BOROUGH_TO_ICB)
    gdf["land_area_km2"] = (gdf["HECTARES"] - gdf["NONLD_AREA"]) / 100.0

    gdf_wgs = gdf[["GSS_CODE", "NAME", "zone", "inner_london", "icb_code", "land_area_km2", "geometry"]].copy()
    gdf_wgs["geometry"] = gdf_wgs["geometry"].simplify(tolerance=35.0, preserve_topology=True)
    gdf_wgs.to_crs(epsg=4326).to_file(proc_dir / "london_boroughs_wgs84.geojson", driver="GeoJSON")

    norm_to_gss = {clean.norm_borough_name(nm): gss for nm, gss in zip(gdf["NAME"], gdf["GSS_CODE"])}
    norm_to_gss["london"] = "E09000001"
    norm_to_gss["city of london"] = "E09000001"

    pm25_rows, uwe_map = [], {}
    for yr in range(2013, 2025):
        p = raw_dir / "defra_pm25_la" / f"popwmpm25_{yr}_la.csv"
        lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        hdr = next(i for i, ln in enumerate(lines) if "Local Authority" in ln)
        df_y = pd.read_csv(p, skiprows=hdr)
        df_y.columns = [c.strip() for c in df_y.columns]
        c_code, c_tot, c_non, c_anth, c_name = df_y.columns[:5]
        for _, r in df_y.iterrows():
            nm = str(r[c_name]).strip()
            cd = str(r[c_code]).strip()
            gss = cd if cd.startswith("E09") else norm_to_gss.get(clean.norm_borough_name(nm))
            if gss and gss.startswith("E09"):
                if not cd.startswith("E09"):
                    uwe_map[gss] = cd
                pm25_rows.append({
                    "gss_code": gss, "year": yr,
                    "pm25_popw_total": float(r[c_tot]),
                    "pm25_popw_nonanth": float(r[c_non]),
                    "pm25_popw_anth": float(r[c_anth]),
                })
    df_pm25_la = pd.DataFrame(pm25_rows)

    crosswalk = gdf[["GSS_CODE", "NAME", "zone", "inner_london", "icb_code", "land_area_km2"]].rename(
        columns={"GSS_CODE": "gss_code", "NAME": "borough_name"}
    )
    crosswalk["defra_uwe_code_2013_2020"] = crosswalk["gss_code"].map(uwe_map)
    crosswalk.to_csv(config.crosswalk_file(), index=False)

    minx, miny, maxx, maxy = gdf.total_bounds
    sample_grid = pd.read_csv(raw_dir / "defra_grids" / "no2_2023_grid.csv", skiprows=5)
    sample_grid.columns = ["gridcode", "x", "y", "val"]
    sub_pts = sample_grid[
        (sample_grid["x"] >= minx - 1000) & (sample_grid["x"] <= maxx + 1000)
        & (sample_grid["y"] >= miny - 1000) & (sample_grid["y"] <= maxy + 1000)
    ][["x", "y"]].drop_duplicates().copy()
    pts_gdf = gpd.GeoDataFrame(sub_pts, geometry=points(sub_pts["x"].to_numpy(), sub_pts["y"].to_numpy()), crs=gdf.crs)
    joined_pts = gpd.sjoin(pts_gdf, gdf[["GSS_CODE", "geometry"]], how="inner", predicate="within")[["x", "y", "GSS_CODE"]]

    grid_records = []
    for yr in range(2013, 2025):
        yr_merged = joined_pts.copy()
        for pol in ["no2", "pm10", "pm25"]:
            gf = pd.read_csv(raw_dir / "defra_grids" / f"{pol}_{yr}_grid.csv", skiprows=5, na_values=["MISSING"])
            gf.columns = ["gridcode", "x", "y", pol]
            gf[pol] = pd.to_numeric(gf[pol], errors="coerce")
            yr_merged = yr_merged.merge(gf[["x", "y", pol]], on=["x", "y"], how="left")
        agg = yr_merged.groupby("GSS_CODE").agg(
            no2_grid_mean=("no2", "mean"), no2_grid_max=("no2", "max"),
            pm10_grid_mean=("pm10", "mean"), pm25_grid_mean=("pm25", "mean"),
            n_grid_cells=("no2", "count"),
        ).reset_index().rename(columns={"GSS_CODE": "gss_code"})
        agg["year"] = yr
        grid_records.append(agg)
    df_grids = pd.concat(grid_records, ignore_index=True)

    ohid = pd.read_csv(raw_dir / "ohid_fingertips" / "ohid_borough_indicators_at502.csv", low_memory=False)
    ohid_lon = ohid[ohid["Area Code"].astype(str).str.startswith("E09")].copy()
    ohid_lon["year_start"] = ohid_lon["Time period"].astype(str).str.extract(r"^(\d{4})")[0].astype(float)

    def extract_series(iid: int, sex: str, age: str, col_name: str, count_col: str | None = None, denom_col: str | None = None) -> pd.DataFrame:
        sub = ohid_lon[
            (ohid_lon["Indicator ID"] == iid) & (ohid_lon["Sex"] == sex) & (ohid_lon["Age"] == age)
            & (ohid_lon["Time period"].astype(str).str.match(r"^\d{4}(/\d{2})?$"))
        ].copy()
        sub = sub.sort_values(["Area Code", "year_start"]).drop_duplicates(["Area Code", "year_start"], keep="last")
        cols, keep = {"Area Code": "gss_code", "Value": col_name}, ["Area Code", "year_start", "Value"]
        if count_col:
            cols["Count"] = count_col
            keep.append("Count")
        if denom_col:
            cols["Denominator"] = denom_col
            keep.append("Denominator")
        out = sub[keep].rename(columns=cols)
        out["year"] = out["year_start"].astype(int)
        return out.drop(columns=["year_start"])

    series_list = [
        extract_series(92302, "Persons", "35+ yrs", "copd_adm_dsr_100k", "copd_adm_count", "pop_35plus"),
        extract_series(90810, "Persons", "0-18 yrs", "child_asthma_adm_100k", "child_asthma_adm_count", "pop_0_18"),
        extract_series(94195, "Persons", "0-4 yrs", "child_lrti_adm_10k", "child_lrti_adm_count", "pop_0_4"),
        extract_series(93963, "Persons", "All ages", "resp_mort_dsr_100k", "resp_mort_count", "pop_all_ohid"),
        extract_series(40701, "Persons", "<75 yrs", "resp_u75_mort_dsr_100k"),
        extract_series(253, "Persons", "All ages", "copd_qof_prev_pct"),
        extract_series(92443, "Persons", "18+ yrs", "smoking_prev_pct"),
        extract_series(93759, "Not applicable", "Not applicable", "fuel_poverty_pct"),
        extract_series(93867, "Not applicable", "Not applicable", "pm25_ohid_phof"),
        extract_series(93861, "Persons", "30+ yrs", "pm25_attrib_mort_pct"),
    ]
    imd19 = ohid_lon[(ohid_lon["Indicator ID"] == 93553) & (ohid_lon["Sex"] == "Persons")][["Area Code", "Value"]].drop_duplicates("Area Code").rename(columns={"Area Code": "gss_code", "Value": "imd_2019_score"})
    imd25 = ohid_lon[(ohid_lon["Indicator ID"] == 94240) & (ohid_lon["Sex"] == "Persons")][["Area Code", "Value"]].drop_duplicates("Area Code").rename(columns={"Area Code": "gss_code", "Value": "imd_2025_score"})

    dens = pd.read_csv(raw_dir / "london_datastore" / "housing-density-borough.csv")
    dens_sub = dens[dens["Code"].astype(str).str.startswith("E09") & dens["Year"].between(2013, 2024)].copy()
    dens_sub["src_rank"] = np.where(dens_sub["Source"].astype(str).str.contains("ONS", case=False, na=False), 0, 1)
    dens_sub = dens_sub.sort_values(["Code", "Year", "src_rank"]).drop_duplicates(["Code", "Year"], keep="first")
    dens_clean = dens_sub[["Code", "Year", "Population", "Population_per_square_kilometre"]].rename(
        columns={"Code": "gss_code", "Year": "year", "Population": "population_gla", "Population_per_square_kilometre": "pop_density_km2"}
    )

    base = pd.MultiIndex.from_product([crosswalk["gss_code"].tolist(), range(2013, 2025)], names=["gss_code", "year"]).to_frame().reset_index(drop=True)
    panel = (
        base.merge(crosswalk, on="gss_code", how="left")
        .merge(df_pm25_la, on=["gss_code", "year"], how="left")
        .merge(df_grids, on=["gss_code", "year"], how="left")
        .merge(dens_clean, on=["gss_code", "year"], how="left")
        .merge(imd19, on="gss_code", how="left")
        .merge(imd25, on="gss_code", how="left")
    )
    for s_df in series_list:
        panel = panel.merge(s_df, on=["gss_code", "year"], how="left")

    panel["is_analytic_borough"] = panel["gss_code"] != "E09000001"
    panel["covid_regime"] = panel["year"].isin([2020, 2021]).astype(int)
    panel["period_regime"] = np.select(
        [panel["year"] <= 2019, panel["year"].isin([2020, 2021]), panel["year"] >= 2022],
        ["Pre-COVID (2013-2019)", "COVID-19 Shock (2020-2021)", "Post-COVID ULEZ Era (2022-2024)"],
        default="Other",
    )
    panel["log_pop_density"] = np.log(panel["pop_density_km2"])
    panel["copd_adm_dsr_10k"] = panel["copd_adm_dsr_100k"] / 10.0
    panel["child_asthma_adm_10k"] = panel["child_asthma_adm_100k"] / 10.0
    panel = panel.sort_values(["gss_code", "year"]).reset_index(drop=True)
    panel.to_csv(proc_dir / "london_air_health.csv", index=False)
    panel.to_parquet(proc_dir / "london_air_health.parquet", index=False)


def main() -> int:
    n_v = verify_or_download_raw()
    print(f"[01_acquire_and_build] Verified {n_v} raw SHA-256 checksums.")
    if not (config.ROOT / "data" / "processed" / "london_air_health.csv").exists():
        rebuild_processed()
    print("[01_acquire_and_build] Processed panel ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
