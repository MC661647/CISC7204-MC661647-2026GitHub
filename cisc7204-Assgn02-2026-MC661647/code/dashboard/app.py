"""Interactive Plotly Dash application for CISC7204 Pair 14.

Run locally with:
    python dashboard/app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from dash import Dash, Input, Output, dcc, html

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "src"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import captions  # noqa: E402
import data_access  # noqa: E402
from pair14 import config, io, schema  # noqa: E402

PANEL = io.load_panel()
GEOJSON = io.load_borough_geojson()
MODELS_JSON_PATH = config.metrics_dir() / "models.json"
MODELS_META = json.loads(MODELS_JSON_PATH.read_text(encoding="utf-8")) if MODELS_JSON_PATH.exists() else {}

app = Dash(__name__, title="London Air Quality & Respiratory Health · Pair 14")

CARD_STYLE = {
    "background": "#F8FAFC",
    "border": "1px solid #E2E8F0",
    "borderRadius": "8px",
    "padding": "14px 16px",
    "flex": "1",
    "minWidth": "190px",
}

app.layout = html.Div(
    style={"maxWidth": "1320px", "margin": "0 auto", "padding": "24px 28px", "fontFamily": "Inter, system-ui, sans-serif", "color": "#0F172A"},
    children=[
        html.Div([
            html.P("CISC7204 · Data Science and Data Visualisation · Class K — Pair 14 (Katherine Ao Kit I & Tom Ho Man Hou)",
                   style={"fontSize": "12px", "textTransform": "uppercase", "letterSpacing": "0.06em", "color": "#475569", "margin": "0 0 6px 0"}),
            html.H1("Greater London Air Pollution & Respiratory Hospital Admissions (2013–2024)",
                    style={"fontSize": "26px", "margin": "0 0 6px 0"}),
            html.P(id="headline-banner", style={"fontSize": "14.5px", "color": "#334155", "margin": "0 0 16px 0"}),
        ]),
        # Controls bar
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(auto-fit, minmax(220px, 1fr))", "gap": "16px",
                   "background": "#F1F5F9", "padding": "16px", "borderRadius": "8px", "marginBottom": "18px"},
            children=[
                html.Div([
                    html.Label("Pollutant Exposure", style={"fontWeight": "600", "fontSize": "13px"}),
                    dcc.Dropdown(
                        id="pollutant-select",
                        options=[{"label": v["label"], "value": k} for k, v in schema.POLLUTANT_META.items()],
                        value="pm25_popw_total",
                        clearable=False,
                    ),
                ]),
                html.Div([
                    html.Label("Respiratory Health Endpoint (OHID)", style={"fontWeight": "600", "fontSize": "13px"}),
                    dcc.Dropdown(
                        id="outcome-select",
                        options=[{"label": v["label"], "value": k} for k, v in schema.OUTCOME_META.items()],
                        value="copd_adm_dsr_100k",
                        clearable=False,
                    ),
                ]),
                html.Div([
                    html.Label("London Zone & COVID-19 Filter", style={"fontWeight": "600", "fontSize": "13px"}),
                    dcc.Dropdown(
                        id="zone-select",
                        options=[
                            {"label": "All Greater London (32 analytic + City)", "value": "ALL"},
                            {"label": "Inner London only (n = 13)", "value": "Inner London"},
                            {"label": "Outer London only (n = 19)", "value": "Outer London"},
                        ],
                        value="ALL",
                        clearable=False,
                    ),
                    dcc.Checklist(
                        id="excovid-check",
                        options=[{"label": " Exclude COVID-19 shock (2020–2021)", "value": "EX"}],
                        value=[],
                        style={"marginTop": "8px", "fontSize": "13px"},
                    ),
                ]),
                html.Div([
                    html.Label("Borough Highlight (optional)", style={"fontWeight": "600", "fontSize": "13px"}),
                    dcc.Dropdown(
                        id="borough-select",
                        options=[
                            {"label": f"{r['borough_name']} ({r['gss_code']})", "value": r["gss_code"]}
                            for _, r in PANEL[["gss_code", "borough_name"]].drop_duplicates().sort_values("borough_name").iterrows()
                        ],
                        value=None,
                        placeholder="All boroughs (click or search)...",
                        clearable=True,
                    ),
                ]),
            ],
        ),
        html.Div(
            style={"marginBottom": "20px", "padding": "0 8px"},
            children=[
                html.Label("Study Year Window (2013–2024)", style={"fontWeight": "600", "fontSize": "13px"}),
                dcc.RangeSlider(
                    id="year-slider",
                    min=2013, max=2024, step=1, value=[2013, 2024],
                    marks={y: str(y) for y in range(2013, 2025)},
                ),
            ],
        ),
        # KPI Row (always pairs Median beside Mean!)
        html.Div(
            style={"display": "flex", "flexWrap": "wrap", "gap": "14px", "marginBottom": "18px"},
            children=[
                html.Div(style=CARD_STYLE, children=[html.Div("Pollutant (Median / Mean)", style={"fontSize": "12px", "color": "#64748B"}), html.Div(id="kpi-pol", style={"fontSize": "18px", "fontWeight": "700", "marginTop": "4px"})]),
                html.Div(style=CARD_STYLE, children=[html.Div("Health Endpoint (Median / Mean)", style={"fontSize": "12px", "color": "#64748B"}), html.Div(id="kpi-out", style={"fontSize": "18px", "fontWeight": "700", "marginTop": "4px"})]),
                html.Div(style=CARD_STYLE, children=[html.Div("Observed Borough-Year Correlation", style={"fontSize": "12px", "color": "#64748B"}), html.Div(id="kpi-corr", style={"fontSize": "18px", "fontWeight": "700", "marginTop": "4px"})]),
                html.Div(style=CARD_STYLE, children=[html.Div("WHO 2021 Guideline Exceedance", style={"fontSize": "12px", "color": "#64748B"}), html.Div(id="kpi-who", style={"fontSize": "18px", "fontWeight": "700", "marginTop": "4px"})]),
            ],
        ),
        # Linked Interactive Charts
        html.Div(
            style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "18px", "marginBottom": "18px"},
            children=[
                dcc.Graph(id="map-graph"),
                dcc.Graph(id="ts-graph"),
            ],
        ),
        dcc.Graph(id="scatter-graph"),
        html.Div(
            id="method-note",
            style={"background": "#FEF3C7", "borderLeft": "4px solid #D97706", "padding": "12px 16px",
                   "borderRadius": "6px", "fontSize": "13px", "marginTop": "16px", "lineHeight": "1.5"},
        ),
    ],
)


@app.callback(
    Output("headline-banner", "children"),
    Output("kpi-pol", "children"),
    Output("kpi-out", "children"),
    Output("kpi-corr", "children"),
    Output("kpi-who", "children"),
    Output("map-graph", "figure"),
    Output("ts-graph", "figure"),
    Output("scatter-graph", "figure"),
    Output("method-note", "children"),
    Input("year-slider", "value"),
    Input("pollutant-select", "value"),
    Input("outcome-select", "value"),
    Input("zone-select", "value"),
    Input("excovid-check", "value"),
    Input("borough-select", "value"),
)
def update_dashboard(years, pollutant, outcome, zone, excovid_vals, selected_gss):
    ex_covid = "EX" in (excovid_vals or [])
    sliced = data_access.filter_panel(PANEL, years=years, zone=zone, exclude_covid=ex_covid)
    kpis = captions.kpi_summary(sliced, pollutant=pollutant, outcome=outcome)
    fig_map = data_access.build_choropleth_figure(sliced, GEOJSON, pollutant=pollutant, selected_gss=selected_gss)
    fig_ts = data_access.build_trajectory_figure(sliced, pollutant=pollutant, outcome=outcome, selected_gss=selected_gss)
    fig_sc = data_access.build_scatter_figure(sliced, pollutant=pollutant, outcome=outcome)
    note = captions.method_guardrail_note(ex_covid, selected_gss=selected_gss)
    return (
        kpis["headline"],
        kpis["pollutant_kpi"],
        kpis["outcome_kpi"],
        kpis["corr_kpi"],
        kpis["who_kpi"],
        fig_map,
        fig_ts,
        fig_sc,
        note,
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8050, debug=False)
