"""Overview page: database scale, author classification summary, trends, top countries, and provenance footer."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from constants import TREND_META, TREND_ORDER, format_country_label
from db_queries import load_country_distribution
from ui_theme import apply_plotly_theme, fmt_int, get_theme_context

DB_PATH: str = st.session_state["_db_path"]
OVERVIEW = st.session_state["_overview"]
_, IS_DARK, T, ACTIVE_TREND_COLORS = get_theme_context()

trend_counts = OVERVIEW["trend_counts"]

# Classification Summary (single, non-repetitive overview of database scale)
with st.container(border=True):
    st.markdown("##### Klasyfikacja autorów w bazie")
    if OVERVIEW["total_classified"] > OVERVIEW["ai_researchers"]:
        f_c0, f_c1, f_c2, f_c3 = st.columns(4)
        pct_ai = OVERVIEW["ai_researchers"] / OVERVIEW["total_classified"] * 100.0
        pct_non_ai = OVERVIEW["pruned_non_ai"] / OVERVIEW["total_classified"] * 100.0
        pct_low = OVERVIEW["pruned_low_cit"] / OVERVIEW["total_classified"] * 100.0

        f_c0.metric(
            "Łącznie sklasyfikowanych",
            fmt_int(OVERVIEW["total_classified"]),
            "wszyscy przeanalizowani autorzy",
            delta_color="off",
        )
        f_c1.metric(
            "Badacze AI w bazie",
            fmt_int(OVERVIEW["ai_researchers"]),
            f"{pct_ai:.1f}% (≥ 50 cyt., ≥ 3 prace, ≥ 1 AI)",
            delta_color="off",
        )
        f_c2.metric(
            "Odrzuceni — poza obszarem AI",
            fmt_int(OVERVIEW["pruned_non_ai"]),
            f"{pct_non_ai:.1f}% (inne dziedziny)",
            delta_color="off",
        )
        f_c3.metric(
            "Odrzuceni — poniżej progu wpływu",
            fmt_int(OVERVIEW["pruned_low_cit"]),
            f"{pct_low:.1f}% (< 50 cyt. lub < 3 prace)",
            delta_color="off",
        )

        funnel_df = pd.DataFrame(
            [
                {"Kategoria": "Zakwalifikowani badacze AI", "Liczba": OVERVIEW["ai_researchers"], "Kolor": T["accent"]},
                {"Kategoria": "Poza obszarem AI", "Liczba": OVERVIEW["pruned_non_ai"], "Kolor": T["bar_muted"]},
                {"Kategoria": "Poniżej progu (<50 cyt. / <3 prace)", "Liczba": OVERVIEW["pruned_low_cit"], "Kolor": T["bar_light"]},
            ]
        )
        fig_funnel = go.Figure()
        for _, row_f in funnel_df.iterrows():
            fig_funnel.add_trace(
                go.Bar(
                    y=["Klasyfikacja"],
                    x=[row_f["Liczba"]],
                    name=row_f["Kategoria"],
                    orientation="h",
                    marker_color=row_f["Kolor"],
                    hovertemplate=f"<b>{row_f['Kategoria']}</b><br>Autorów: %{{x:,}}<extra></extra>",
                )
            )
        fig_funnel.update_layout(
            barmode="stack",
            height=78,
            margin=dict(l=0, r=0, t=4, b=28),
            xaxis=dict(visible=False),
            yaxis=dict(visible=False),
            legend=dict(orientation="h", yanchor="top", y=-0.1, xanchor="left", x=0, font=dict(size=11, color=T["text_secondary"])),
        )
        apply_plotly_theme(fig_funnel, T)
        st.plotly_chart(fig_funnel, width="stretch", config={"displayModeBar": False})
    else:
        st.metric(
            "Badacze AI w bazie",
            fmt_int(OVERVIEW["ai_researchers"]),
            "≥ 50 cytowań, ≥ 3 prace, ≥ 1 publikacja AI",
            delta_color="off",
        )

# Two-Column Visual Highlights: Trends + Top 10 Countries
col_left, col_right = st.columns([5.5, 6.5])

with col_left:
    with st.container(border=True):
        st.markdown(f"##### :material/bar_chart: Rozkład trendów cytowań ({OVERVIEW['recent_year']} vs {OVERVIEW['prior_year']})")
        trend_rows = []
        for key in TREND_ORDER:
            cnt = trend_counts.get(key, 0)
            if cnt > 0:
                meta = TREND_META[key]
                pct = cnt / OVERVIEW["ai_researchers"] * 100.0 if OVERVIEW["ai_researchers"] else 0.0
                trend_rows.append(
                    {
                        "Trend": f"{meta['short_label']}  ({meta['threshold']})",
                        "key": key,
                        "Liczba": cnt,
                        "Udział": pct,
                        "Etykieta": f"{fmt_int(cnt)} ({pct:.1f}%)",
                        "Kolor": ACTIVE_TREND_COLORS[key],
                    }
                )
        df_trends = pd.DataFrame(trend_rows)
        if not df_trends.empty:
            fig_tr = go.Figure(
                go.Bar(
                    x=df_trends["Liczba"],
                    y=df_trends["Trend"],
                    orientation="h",
                    marker_color=df_trends["Kolor"],
                    text=df_trends["Etykieta"],
                    textposition="outside",
                    textfont=dict(color=T["text"]),
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>Badaczy: %{x:,}<extra></extra>",
                )
            )
            fig_tr.update_layout(
                height=315,
                margin=dict(l=10, r=95, t=10, b=10),
                yaxis=dict(autorange="reversed", title="", tickfont=dict(color=T["text"])),
                xaxis=dict(visible=False),
            )
            apply_plotly_theme(fig_tr, T)
            st.plotly_chart(fig_tr, width="stretch", config={"displayModeBar": False})
        st.caption("Definicje wszystkich kategorii trendów znajdziesz w zakładce **Metodologia i kryteria AI**.")

with col_right:
    with st.container(border=True):
        st.markdown("##### :material/public: Top 10 krajów według liczby badaczy AI")
        df_countries = load_country_distribution(DB_PATH)
        if not df_countries.empty:
            top10 = df_countries.head(10).copy()
            top10["Kraj"] = top10["country"].apply(format_country_label)
            top10["Kolor"] = top10["country"].apply(lambda c: T["highlight_pl"] if c == "PL" else T["accent"])
            top10["Etykieta"] = top10["count"].apply(fmt_int)

            fig_c10 = go.Figure(
                go.Bar(
                    x=top10["count"],
                    y=top10["Kraj"],
                    orientation="h",
                    marker_color=top10["Kolor"],
                    text=top10["Etykieta"],
                    textposition="outside",
                    textfont=dict(color=T["text"]),
                    cliponaxis=False,
                    hovertemplate="<b>%{y}</b><br>Badaczy AI: %{x:,}<extra></extra>",
                )
            )
            fig_c10.update_layout(
                height=315,
                margin=dict(l=10, r=65, t=10, b=10),
                yaxis=dict(autorange="reversed", title="", tickfont=dict(color=T["text"])),
                xaxis=dict(visible=False),
            )
            apply_plotly_theme(fig_c10, T)
            st.plotly_chart(fig_c10, width="stretch", config={"displayModeBar": False})

            pl_matches = df_countries.index[df_countries["country"] == "PL"].tolist()
            if pl_matches:
                pl_rank = pl_matches[0] + 1
                pl_row = df_countries.loc[pl_matches[0]]
                st.caption(
                    f"**Polska** zajmuje obecnie **#{pl_rank}. miejsce na świecie** "
                    f"({fmt_int(pl_row['count'])} badaczy AI, średni h-index: {pl_row['avg_h_index']:.1f})."
                )

# Dedicated Welcome Footer: Data Provenance, Freshness & Short Google Scholar Note
st.markdown(
    f"""
    <div class="footer-card">
        <div class="footer-title">O bazie danych, jej pochodzeniu i różnicach względem Google Scholar</div>
        <p style="margin: 0 0 0.55rem 0;">
            <b>Czym jest ta baza?</b> Snapshot grafu badaczy sztucznej inteligencji utworzony na podstawie otwartych danych
            <a href="https://openalex.org" target="_blank"><b>OpenAlex</b></a> (udostępnianych na licencji <b>CC0 1.0 — domena publiczna</b>).
            Obejmuje autorów o min. 50 cytowaniach i 3 publikacjach, z co najmniej 1 pracą sklasyfikowaną w obszarze AI, wizji komputerowej lub pokrewnych dziedzin.
        </p>
        <p style="margin: 0;">
            <b>Dlaczego dane mogą różnić się od Google Scholar?</b>
            OpenAlex opiera się na ustrukturyzowanych źródłach naukowych (Crossref, arXiv, PubMed, ORCID, ROR) oraz automatycznej dezambiguacji autorów.
            Google Scholar indeksuje dodatkowo tzw. szarą literaturę (prezentacje, raporty, prace dyplomowe) i opiera się na profilach ręcznie zarządzanych przez badaczy;
            dlatego liczby cytowań i <i>h-index</i> w OpenAlex są zazwyczaj nieco niższe.
        </p>
        <hr class="footer-divider" />
        <div class="footer-meta-line">
            <span><b>Źródło:</b> OpenAlex API (CC0 1.0)</span>
            <span><b>Aktualność zrzutu bazy:</b> {OVERVIEW['snapshot_date_str']} (ostatni rekord: {OVERVIEW['snapshot_datetime_str']} UTC)</span>
            <span><b>Okno trendów cytowań:</b> pełny rok {OVERVIEW['recent_year']} względem {OVERVIEW['prior_year']}</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)
