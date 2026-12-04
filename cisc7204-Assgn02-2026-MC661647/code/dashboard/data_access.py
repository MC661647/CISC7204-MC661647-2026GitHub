"""Pure data-slicing and Plotly figure helpers for the Pair 14 Dash Explorer."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from pair14 import clean, io, schema  # noqa: E402


def filter_panel(
    df: pd.DataFrame,
    years: tuple[int, int] | list[int] = (2013, 2024),
    zone: str = "ALL",
    exclude_covid: bool = False,
) -> pd.DataFrame:
    y0, y1 = int(years[0]), int(years[1])
    out = df[df["year"].between(y0, y1)].copy()
    if zone in {"Inner London", "Outer London"}:
        out = out[out["zone"] == zone].copy()
    if exclude_covid:
        out = out[~out["year"].isin(schema.COVID_YEARS)].copy()
    return out.reset_index(drop=True)


def build_choropleth_figure(
    df_slice: pd.DataFrame,
    geojson: dict[str, Any],
    pollutant: str = "pm25_popw_total",
    selected_gss: str | None = None,
) -> go.Figure:
    p_meta = schema.POLLUTANT_META[pollutant]
    agg = df_slice.groupby(["gss_code", "borough_name", "zone", "is_analytic_borough"], as_index=False).agg(
        pol_val=(pollutant, "mean"),
        copd_val=("copd_adm_dsr_100k", "mean"),
    )
    if agg.empty:
        fig = go.Figure()
        fig.update_layout(title="No borough records match current filter", height=420)
        return fig

    choro_fn = getattr(px, "choropleth_map", getattr(px, "choropleth_mapbox", None))
    style_kw = {"map_style": "carto-positron"} if hasattr(px, "choropleth_map") else {"mapbox_style": "carto-positron"}
    fig = choro_fn(
        agg,
        geojson=geojson,
        locations="gss_code",
        featureidkey="properties.GSS_CODE",
        color="pol_val",
        color_continuous_scale="YlOrRd",
        hover_name="borough_name",
        hover_data={"zone": True, "pol_val": ":.2f", "copd_val": ":.1f", "gss_code": True},
        center={"lat": 51.507, "lon": -0.105},
        zoom=8.8,
        opacity=0.82,
        labels={"pol_val": f"{p_meta['short']} ({p_meta['unit']})", "copd_val": "COPD DSR/100k"},
        **style_kw,
    )
    if selected_gss and selected_gss in set(agg["gss_code"]):
        sel_df = agg[agg["gss_code"] == selected_gss]
        fig.add_trace(
            choro_fn(
                sel_df,
                geojson=geojson,
                locations="gss_code",
                featureidkey="properties.GSS_CODE",
                color_discrete_sequence=["rgba(0,0,0,0)"],
                **style_kw,
            ).data[0]
        )
        fig.data[-1].marker.line.width = 3.5
        fig.data[-1].marker.line.color = "#0072B2"
        fig.data[-1].showlegend = False

    fig.update_layout(
        margin={"l": 8, "r": 8, "t": 38, "b": 8},
        height=430,
        title=f"Spatial exposure: {p_meta['label']} ({p_meta['unit']})",
    )
    return fig


def build_trajectory_figure(
    df_slice: pd.DataFrame,
    pollutant: str = "pm25_popw_total",
    outcome: str = "copd_adm_dsr_100k",
    selected_gss: str | None = None,
) -> go.Figure:
    ana = clean.analytic_panel(df_slice)
    if selected_gss and selected_gss != schema.SUPPRESSED_AUTHORITY_GSS:
        ana = ana[ana["gss_code"] == selected_gss].copy()
    p_meta = schema.POLLUTANT_META[pollutant]
    o_meta = schema.OUTCOME_META[outcome]

    yr = ana.groupby("year", as_index=False).agg(pol=(pollutant, "mean"), out=(outcome, "mean")).sort_values("year")
    fig = go.Figure()
    if yr.empty:
        fig.update_layout(title="No analytic borough rows in selection", height=420)
        return fig

    p0 = float(yr["pol"].dropna().iloc[0]) if yr["pol"].notna().any() else 1.0
    o_valid = yr.dropna(subset=["out"])
    o0 = float(o_valid["out"].iloc[0]) if not o_valid.empty else 1.0

    fig.add_trace(go.Scatter(
        x=yr["year"], y=100.0 * yr["pol"] / p0, mode="lines+markers",
        name=f"{p_meta['short']} (index)", line=dict(color=schema.OKABE_ITO["vermilion"], width=3),
    ))
    if not o_valid.empty:
        fig.add_trace(go.Scatter(
            x=o_valid["year"], y=100.0 * o_valid["out"] / o0, mode="lines+markers",
            name=f"{o_meta['short']} (index)", line=dict(color=schema.OKABE_ITO["navy"], width=3),
        ))
    fig.add_vrect(x0=2019.7, x1=2021.4, fillcolor="#FDE68A", opacity=0.32, line_width=0, annotation_text="COVID-19")
    scope_lbl = selected_gss if (selected_gss and selected_gss != schema.SUPPRESSED_AUTHORITY_GSS) else "Analytic Borough Mean"
    fig.update_layout(
        title=f"Indexed trajectory (first year = 100) · Scope: {scope_lbl}",
        xaxis_title="Year",
        yaxis_title="Index (Baseline = 100)",
        height=430,
        margin={"l": 40, "r": 20, "t": 42, "b": 40},
        template="plotly_white",
        legend=dict(orientation="h", y=-0.18),
    )
    return fig


def build_scatter_figure(
    df_slice: pd.DataFrame,
    pollutant: str = "pm25_popw_total",
    outcome: str = "copd_adm_dsr_100k",
) -> go.Figure:
    ana = clean.analytic_panel(df_slice).dropna(subset=[pollutant, outcome]).copy()
    p_meta = schema.POLLUTANT_META[pollutant]
    o_meta = schema.OUTCOME_META[outcome]
    if ana.empty:
        fig = go.Figure()
        fig.update_layout(title="No non-null borough-year pairs in selection", height=390)
        return fig

    fig = px.scatter(
        ana,
        x=pollutant,
        y=outcome,
        color="zone",
        symbol="period_regime",
        hover_name="borough_name",
        hover_data=["year", "imd_2019_score", "smoking_prev_pct"],
        color_discrete_map={"Inner London": schema.OKABE_ITO["vermilion"], "Outer London": schema.OKABE_ITO["navy"]},
        labels={pollutant: f"{p_meta['short']} ({p_meta['unit']})", outcome: f"{o_meta['short']} ({o_meta['unit']})"},
    )
    if len(ana) >= 3 and ana[pollutant].std() > 0:
        m, b = np.polyfit(ana[pollutant], ana[outcome], 1)
        xs = np.linspace(ana[pollutant].min(), ana[pollutant].max(), 40)
        fig.add_trace(go.Scatter(x=xs, y=m * xs + b, mode="lines", name="OLS trend", line=dict(color="#1E293B", dash="dash")))
    r_val = float(ana[pollutant].corr(ana[outcome])) if len(ana) >= 3 else np.nan
    r_txt = f"r = {r_val:+.2f}" if np.isfinite(r_val) else "r = n/a"
    fig.update_layout(
        title=f"Borough-year association ({r_txt}, n = {len(ana)}): {o_meta['short']} vs {p_meta['short']}",
        height=395,
        margin={"l": 40, "r": 20, "t": 42, "b": 40},
        template="plotly_white",
    )
    return fig
