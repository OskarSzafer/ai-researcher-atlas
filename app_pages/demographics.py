"""Demographics page: world choropleth map, country rankings, top institutions, and impact scatter."""

from typing import Dict, Optional, Tuple

import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from constants import (
    REGIONS,
    TREND_META,
    TREND_ORDER,
    format_country_label,
    get_country_name,
    to_iso3,
)
from db_queries import (
    load_country_distribution,
    load_impact_sample,
    load_top_institutions,
)
from ui_theme import apply_plotly_theme, fmt_int, get_theme_context, render_mini_footer

DB_PATH: str = st.session_state["_db_path"]
OVERVIEW = st.session_state["_overview"]
_, IS_DARK, T, ACTIVE_TREND_COLORS = get_theme_context()

df_countries = load_country_distribution(DB_PATH)

col_map, col_rank = st.columns([7, 5])
with col_map:
    with st.container(border=True):
        st.markdown("##### :material/public: Globalne rozmieszczenie badaczy AI")
        if not df_countries.empty:
            df_map = df_countries.copy()
            df_map["iso_a3"] = df_map["country"].apply(to_iso3)
            df_map["country_name"] = df_map["country"].apply(get_country_name)
            df_map_valid = df_map.dropna(subset=["iso_a3"]).copy()
            df_map_valid["log_count"] = np.log10(df_map_valid["count"].clip(lower=1))

            fig_map = px.choropleth(
                df_map_valid,
                locations="iso_a3",
                locationmode="ISO-3",
                color="log_count",
                hover_name="country_name",
                hover_data={
                    "count": ":,",
                    "log_count": False,
                    "total_citations": ":,",
                    "avg_h_index": ":.1f",
                    "iso_a3": False,
                },
                color_continuous_scale="Blues",
                labels={
                    "count": "Badacze AI",
                    "total_citations": "Suma cytowań",
                    "avg_h_index": "Śr. h-index",
                },
            )
            fig_map.update_layout(
                margin=dict(l=0, r=0, t=8, b=0),
                height=390,
                coloraxis_colorbar=dict(
                    title=dict(text="Badacze<br>(skala log.)", font=dict(size=11, color=T["text"])),
                    tickvals=[0, 1, 2, 3, 4, 5, 5.4],
                    ticktext=["1", "10", "100", "1k", "10k", "100k", "250k+"],
                    tickfont=dict(color=T["text"]),
                    thickness=14,
                    len=0.72,
                ),
                geo=dict(
                    bgcolor="rgba(0,0,0,0)",
                    showframe=False,
                    showcoastlines=True,
                    coastlinecolor=T["map_coast"],
                    landcolor=T["map_land"],
                    projection_type="natural earth",
                ),
            )
            apply_plotly_theme(fig_map, T)
            st.plotly_chart(fig_map, width="stretch")

with col_rank:
    with st.container(border=True):
        st.markdown("##### :material/leaderboard: Top 15 krajów")
        if not df_countries.empty:
            top15 = df_countries.head(15).copy()
            top15["display_name"] = top15["country"].apply(format_country_label)
            top15["color"] = top15["country"].apply(lambda c: T["highlight_pl"] if c == "PL" else T["accent"])
            fig_bars = go.Figure(
                go.Bar(
                    x=top15["count"],
                    y=top15["display_name"],
                    orientation="h",
                    marker_color=top15["color"],
                    text=top15["count"].apply(fmt_int),
                    textposition="outside",
                    textfont=dict(color=T["text"]),
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>Badacze AI: %{x:,}<extra></extra>",
                )
            )
            fig_bars.update_layout(
                yaxis=dict(autorange="reversed", title="", tickfont=dict(color=T["text"])),
                xaxis=dict(visible=False),
                height=390,
                margin=dict(l=10, r=65, t=8, b=8),
            )
            apply_plotly_theme(fig_bars, T)
            st.plotly_chart(fig_bars, width="stretch")

if not df_countries.empty:
    with st.expander("Pełny ranking wszystkich krajów (kliknij nagłówek kolumny, aby posortować)", icon=":material/table_rows:"):
        disp_all = df_countries.copy()
        disp_all["Pozycja"] = range(1, len(disp_all) + 1)
        disp_all["Kraj"] = disp_all["country"].apply(format_country_label)
        st.dataframe(
            disp_all[["Pozycja", "Kraj", "country", "count", "total_citations", "avg_citations", "avg_h_index"]].rename(
                columns={
                    "country": "Kod ISO",
                    "count": "Badacze AI",
                    "total_citations": "Łączne cytowania",
                    "avg_citations": "Śr. cytowania",
                    "avg_h_index": "Śr. h-index",
                }
            ),
            width="stretch",
            hide_index=True,
        )

st.markdown("---")

# Top Institutions Section
st.markdown("#### :material/account_balance: Wiodące instytucje badawcze AI")
scope_opts: Dict[str, Optional[Tuple[str, ...]]] = {
    "Polska (PL)": ("PL",),
    "Cały świat": None,
    "Europa (wszystkie kraje)": tuple(REGIONS["Europa (wszystkie kraje)"] or []),
    "Unia Europejska (UE-27)": tuple(REGIONS["Unia Europejska (UE-27)"] or []),
    "Niemcy (DE)": ("DE",),
    "Wielka Brytania (GB)": ("GB",),
    "Francja (FR)": ("FR",),
    "Szwajcaria (CH)": ("CH",),
    "Stany Zjednoczone (US)": ("US",),
    "Chiny (CN)": ("CN",),
}

inst_c1, _ = st.columns([4, 8])
with inst_c1:
    selected_scope = st.selectbox("Zakres geograficzny instytucji i analizy wpływu:", options=list(scope_opts.keys()), index=0)
scope_codes = scope_opts[selected_scope]

df_inst = load_top_institutions(DB_PATH, country_codes=scope_codes, limit=20)
if not df_inst.empty:
    ic_l, ic_r = st.columns([6.5, 5.5])
    with ic_l:
        fig_inst = go.Figure(
            go.Bar(
                x=df_inst.head(15)["researchers_count"],
                y=df_inst.head(15)["institution"],
                orientation="h",
                marker_color=T["accent"],
                text=df_inst.head(15)["researchers_count"].apply(fmt_int),
                textposition="outside",
                textfont=dict(color=T["text"]),
                cliponaxis=False,
                hovertemplate="<b>%{y}</b><br>Badacze AI: %{x:,}<extra></extra>",
            )
        )
        fig_inst.update_layout(
            title=f"Top 15 instytucji — {selected_scope}",
            yaxis=dict(autorange="reversed", title="", tickfont=dict(color=T["text"])),
            xaxis=dict(visible=False),
            height=420,
            margin=dict(l=10, r=55, t=38, b=10),
        )
        apply_plotly_theme(fig_inst, T)
        st.plotly_chart(fig_inst, width="stretch")

    with ic_r:
        inst_disp = df_inst.copy()
        inst_disp["Kraj"] = inst_disp["country"].apply(format_country_label)
        st.dataframe(
            inst_disp[["institution", "Kraj", "researchers_count", "total_citations", "avg_h_index", "growing_count"]].rename(
                columns={
                    "institution": "Instytucja",
                    "researchers_count": "Badacze AI",
                    "total_citations": "Suma cytowań",
                    "avg_h_index": "Śr. h-index",
                    "growing_count": "Rosnący",
                }
            ),
            width="stretch",
            hide_index=True,
            height=420,
        )

st.markdown("---")

# Impact Scatter Plot for Selected Scope
st.markdown(f"#### :material/scatter_plot: Wpływ naukowy czołowych badaczy — {selected_scope}")
df_impact = load_impact_sample(DB_PATH, country_codes=scope_codes, limit=300)
if not df_impact.empty:
    log_y = st.checkbox("Skala logarytmiczna dla cytowań", value=True)
    df_impact_plot = df_impact.copy()
    df_impact_plot["trend_label"] = df_impact_plot["citation_trend"].apply(
        lambda t: TREND_META.get((t or "stable").lower(), TREND_META["stable"])["display_name"]
    )
    trend_display_order = [TREND_META[k]["display_name"] for k in TREND_ORDER]
    trend_display_colors = {TREND_META[k]["display_name"]: ACTIVE_TREND_COLORS[k] for k in TREND_ORDER}

    fig_scat = px.scatter(
        df_impact_plot,
        x="h_index",
        y="total_citations",
        color="trend_label",
        size="works_count",
        hover_name="name",
        hover_data={
            "institution": True,
            "country": True,
            "citation_growth_pct": ":+.1f",
            "works_count": True,
        },
        log_y=log_y,
        category_orders={"trend_label": trend_display_order},
        color_discrete_map=trend_display_colors,
        labels={
            "h_index": "h-index",
            "total_citations": "Łączne cytowania",
            "trend_label": "Trend cytowań",
            "works_count": "Liczba publikacji",
            "institution": "Instytucja",
            "country": "Kraj",
            "citation_growth_pct": "Wzrost r/r (%)",
        },
        title=f"h-index vs łączne cytowania (Top {len(df_impact_plot)} badaczy; rozmiar punktu = liczba publikacji)",
    )
    fig_scat.update_layout(
        height=430,
        margin=dict(l=15, r=15, t=42, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
        xaxis=dict(gridcolor=T["grid"]),
        yaxis=dict(gridcolor=T["grid"]),
    )
    apply_plotly_theme(fig_scat, T)
    st.plotly_chart(fig_scat, width="stretch")

render_mini_footer(OVERVIEW)
