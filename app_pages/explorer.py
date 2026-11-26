"""Researcher Explorer page: dynamic add/remove filter cards, presets, multi-metric sorting, and profile inspector."""

import html
import json
import math
import time
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from constants import (
    REGIONS,
    SEED_NAMES,
    SORT_OPTIONS,
    TREND_META,
    TREND_ORDER,
    format_country_label,
    get_country_name,
)
from db_queries import (
    load_author_profile,
    load_country_distribution,
    load_researchers_page,
)
from ui_theme import (
    apply_plotly_theme,
    fmt_int,
    get_theme_context,
    render_mini_footer,
    render_trend_pill_html,
)

DB_PATH: str = st.session_state["_db_path"]
OVERVIEW = st.session_state["_overview"]
_, IS_DARK, T, _ = get_theme_context()

# ==============================================================================
# Dynamic Filter Category Definitions
# ==============================================================================
FILTER_DEFINITIONS: Dict[str, Dict[str, str]] = {
    "search_query": {
        "label": "Wyszukiwanie (nazwisko, instytucja lub ID)",
        "description": "Wyszukaj badacza po nazwisku, afiliacji lub identyfikatorze OpenAlex.",
    },
    "citations_range": {
        "label": "Cytowania (Min i Maks)",
        "description": "Filtruj po minimalnej i maksymalnej łącznej liczbie cytowań.",
    },
    "country_region": {
        "label": "Kraj / Region (Polska, Europa itd.)",
        "description": "Filtruj po makroregionie lub konkretnym kraju.",
    },
    "h_index_range": {
        "label": "h-index (Min i Maks)",
        "description": "Filtruj po przedziale wskaźnika h-index.",
    },
    "institution": {
        "label": "Instytucja (słowo kluczowe)",
        "description": "Wyszukaj po nazwie uczelni, instytutu lub firmy.",
    },
    "trend": {
        "label": "Trend cytowań (Surging, Growing...)",
        "description": "Filtruj po kategorii dynamiki cytowań rok do roku.",
    },
    "growth_pct": {
        "label": "Wzrost cytowań r/r (%)",
        "description": "Filtruj po dokładnym procencie wzrostu/spadku cytowań.",
    },
    "works_count": {
        "label": "Liczba publikacji (Min i Maks)",
        "description": "Filtruj po łącznej liczbie prac badacza.",
    },
    "ai_ratio": {
        "label": "Specjalizacja AI (% prac w AI)",
        "description": "Filtruj po odsetku publikacji badacza z obszaru AI.",
    },
    "topic_keyword": {
        "label": "Tematyka / poddziedzina AI",
        "description": "Wyszukaj w nazwach tematów badawczych OpenAlex.",
    },
    "seed_distance": {
        "label": "Dystans do pioniera AI (przeskoki)",
        "description": "Współautorzy w zasięgu N przeskoków od wybranego pioniera AI.",
    },
    "orcid_only": {
        "label": "Tylko zweryfikowany ORCID",
        "description": "Wyłącznie badacze z przypisanym identyfikatorem ORCID.",
    },
}

FILTER_ICONS: Dict[str, str] = {
    "search_query": ":material/search:",
    "citations_range": ":material/trending_up:",
    "country_region": ":material/public:",
    "h_index_range": ":material/target:",
    "institution": ":material/account_balance:",
    "trend": ":material/bar_chart:",
    "growth_pct": ":material/rocket_launch:",
    "works_count": ":material/menu_book:",
    "ai_ratio": ":material/psychology:",
    "topic_keyword": ":material/label:",
    "seed_distance": ":material/explore:",
    "orcid_only": ":material/verified:",
}

DEFAULT_ACTIVE_FILTERS = ["citations_range", "country_region"]

STATE_DEFAULTS: Dict[str, Any] = {
    "exp_search": "",
    "exp_active_filters": list(DEFAULT_ACTIVE_FILTERS),
    "exp_region": "Cały świat (wszystkie kraje)",
    "exp_country": "Wszystkie w regionie",
    "exp_trends": [],
    "exp_min_cit": 0,
    "exp_max_cit": 0,
    "exp_min_h": 0,
    "exp_max_h": 0,
    "exp_min_works": 0,
    "exp_max_works": 0,
    "exp_inst": "",
    "exp_topic": "",
    "exp_ai_pct": 0,
    "exp_min_growth": 0.0,
    "exp_max_growth": 0.0,
    "exp_seed_id": "lecun",
    "exp_max_hops": 2,
    "exp_orcid": False,
    "exp_sort_by": "total_citations",
    "exp_sort_dir": "DESC",
    "exp_page_size": 50,
    "exp_page": 1,
}
for _k, _v in STATE_DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = list(_v) if isinstance(_v, list) else _v


def reset_all_filters() -> None:
    for key_name, default_val in STATE_DEFAULTS.items():
        st.session_state[key_name] = list(default_val) if isinstance(default_val, list) else default_val


def on_clear_all_filters() -> None:
    reset_all_filters()
    st.session_state["exp_page"] = 1


def on_add_filter() -> None:
    chosen = st.session_state.get("exp_add_filter_dropdown")
    if chosen:
        for k, fdef in FILTER_DEFINITIONS.items():
            if fdef["label"] == chosen:
                if k not in st.session_state["exp_active_filters"]:
                    st.session_state["exp_active_filters"].append(k)
                break
        st.session_state["exp_page"] = 1
        st.session_state["exp_add_filter_dropdown"] = None


def on_remove_filter(fkey_to_rm: str) -> None:
    if fkey_to_rm in st.session_state.get("exp_active_filters", []):
        st.session_state["exp_active_filters"].remove(fkey_to_rm)
    filter_keys_to_reset = {
        "search_query": [("exp_search", "")],
        "citations_range": [("exp_min_cit", 0), ("exp_max_cit", 0)],
        "country_region": [("exp_region", "Cały świat (wszystkie kraje)"), ("exp_country", "Wszystkie w regionie")],
        "h_index_range": [("exp_min_h", 0), ("exp_max_h", 0)],
        "institution": [("exp_inst", "")],
        "trend": [("exp_trends", [])],
        "growth_pct": [("exp_min_growth", 0.0), ("exp_max_growth", 0.0)],
        "works_count": [("exp_min_works", 0), ("exp_max_works", 0)],
        "ai_ratio": [("exp_ai_pct", 0)],
        "topic_keyword": [("exp_topic", "")],
        "seed_distance": [("exp_seed_id", "lecun"), ("exp_max_hops", 2)],
        "orcid_only": [("exp_orcid", False)],
    }
    for skey, sval in filter_keys_to_reset.get(fkey_to_rm, []):
        st.session_state[skey] = list(sval) if isinstance(sval, list) else sval
    st.session_state["exp_page"] = 1


def on_region_change() -> None:
    st.session_state["exp_country"] = "Wszystkie w regionie"


def on_change_page(delta: int, max_p: int) -> None:
    p = int(st.session_state.get("exp_page", 1))
    st.session_state["exp_page"] = max(1, min(max_p, p + delta))


# ==============================================================================
# Filter Manager: Dropdown menu do dodawania filtrów & reset
# ==============================================================================
active_filters: List[str] = list(st.session_state["exp_active_filters"])
available_to_add = [k for k in FILTER_DEFINITIONS.keys() if k not in active_filters]

add_c1, add_c2, add_c3 = st.columns([5, 2.2, 4.8], vertical_alignment="center")
with add_c1:
    if available_to_add:
        available_labels = [FILTER_DEFINITIONS[k]["label"] for k in available_to_add]
        st.selectbox(
            "Dodaj filtr:",
            options=available_labels,
            index=None,
            placeholder="Dodaj filtr z listy...",
            key="exp_add_filter_dropdown",
            label_visibility="collapsed",
            on_change=on_add_filter,
        )
    else:
        st.caption("Wszystkie dostępne kategorie filtrów są obecnie aktywne.")

with add_c2:
    st.button(
        "Resetuj filtry",
        icon=":material/restart_alt:",
        width="stretch",
        on_click=on_clear_all_filters,
        help="Zresetuj wszystkie filtry do wartości domyślnych",
    )

with add_c3:
    st.caption(f"Aktywne filtry: **{len(active_filters)}** z {len(FILTER_DEFINITIONS)}")

applied_filters: Dict[str, Any] = {}
chips: List[str] = []

df_countries_all = load_country_distribution(DB_PATH)
available_db_countries = set(df_countries_all["country"].dropna().tolist()) if not df_countries_all.empty else set()

# Render active filter cards in clean 2-column rows
for i in range(0, len(active_filters), 2):
    row_keys = active_filters[i : i + 2]
    cols = st.columns(len(row_keys))

    for col, fkey in zip(cols, row_keys):
        fdef = FILTER_DEFINITIONS.get(fkey, {"label": fkey, "description": ""})
        icon_str = FILTER_ICONS.get(fkey, "")
        with col:
            with st.container(border=True):
                hdr_c1, hdr_c2 = st.columns([10, 1.5], vertical_alignment="center")
                hdr_c1.markdown(f"**{icon_str} {fdef['label']}**" if icon_str else f"**{fdef['label']}**")
                hdr_c2.button(
                    "",
                    icon=":material/close:",
                    key=f"exp_rm_{fkey}",
                    help=f"Usuń filtr: {fdef['label']}",
                    width="stretch",
                    on_click=on_remove_filter,
                    args=(fkey,),
                )

                if fkey == "search_query":
                    s_val = st.text_input(
                        "Wpisz nazwisko, instytucję lub OpenAlex ID",
                        placeholder="np. Geoffrey Hinton, Politechnika Warszawska, DeepMind, A5001226970...",
                        key="exp_search",
                    )
                    if s_val.strip():
                        applied_filters["search_query"] = s_val.strip()
                        chips.append(f'Szukaj: "{s_val.strip()}"')

                elif fkey == "citations_range":
                    cc1, cc2 = st.columns(2)
                    min_c = cc1.number_input("Min. cytowania", min_value=0, step=500, key="exp_min_cit")
                    max_c = cc2.number_input("Maks. cytowania (0 = brak limitu)", min_value=0, step=1000, key="exp_max_cit")
                    if min_c > 0:
                        applied_filters["min_citations"] = min_c
                    if max_c > 0:
                        applied_filters["max_citations"] = max_c
                    if min_c > 0 and max_c > 0:
                        chips.append(f"Cytowania: {fmt_int(min_c)} – {fmt_int(max_c)}")
                    elif min_c > 0:
                        chips.append(f"Cytowania ≥ {fmt_int(min_c)}")
                    elif max_c > 0:
                        chips.append(f"Cytowania ≤ {fmt_int(max_c)}")

                elif fkey == "country_region":
                    rc1, rc2 = st.columns(2)
                    sel_region = rc1.selectbox(
                        "Region",
                        options=list(REGIONS.keys()),
                        key="exp_region",
                        on_change=on_region_change,
                    )
                    region_codes = REGIONS[sel_region]
                    if region_codes is not None:
                        countries_in_region = [c for c in region_codes if c in available_db_countries]
                    else:
                        countries_in_region = sorted(list(available_db_countries))

                    country_options = ["Wszystkie w regionie"] + [
                        format_country_label(c)
                        for c in sorted(countries_in_region, key=lambda c: get_country_name(c))
                    ]
                    if st.session_state["exp_country"] not in country_options:
                        st.session_state["exp_country"] = "Wszystkie w regionie"

                    sel_country = rc2.selectbox(
                        "Kraj",
                        options=country_options,
                        key="exp_country",
                    )
                    if sel_country != "Wszystkie w regionie":
                        c_code = sel_country.split("(")[-1].rstrip(")")
                        applied_filters["country"] = c_code
                        chips.append(f"Kraj: {sel_country}")
                    elif region_codes is not None:
                        applied_filters["country"] = region_codes
                        chips.append(f"Region: {sel_region}")

                elif fkey == "h_index_range":
                    hc1, hc2 = st.columns(2)
                    min_h = hc1.number_input("Min. h-index", min_value=0, step=5, key="exp_min_h")
                    max_h = hc2.number_input("Maks. h-index (0 = brak limitu)", min_value=0, step=5, key="exp_max_h")
                    if min_h > 0:
                        applied_filters["min_h_index"] = min_h
                    if max_h > 0:
                        applied_filters["max_h_index"] = max_h
                    if min_h > 0 and max_h > 0:
                        chips.append(f"h-index: {min_h} – {max_h}")
                    elif min_h > 0:
                        chips.append(f"h-index ≥ {min_h}")
                    elif max_h > 0:
                        chips.append(f"h-index ≤ {max_h}")

                elif fkey == "institution":
                    inst_kw = st.text_input(
                        "Nazwa instytucji zawiera",
                        placeholder="np. Warsaw, Stanford, ETH, DeepMind...",
                        key="exp_inst",
                    )
                    if inst_kw.strip():
                        applied_filters["institution_keyword"] = inst_kw.strip()
                        chips.append(f'Instytucja: "{inst_kw.strip()}"')

                elif fkey == "trend":
                    chosen_trends = st.multiselect(
                        "Wybierz trendy cytowań",
                        options=TREND_ORDER,
                        format_func=lambda t: f"{TREND_META[t]['short_label']} ({TREND_META[t]['threshold']})",
                        placeholder="Wszystkie trendy",
                        help=(
                            f"Porównanie cytowań w pełnym roku {OVERVIEW['recent_year']} do {OVERVIEW['prior_year']}: "
                            "Surging ≥ +25%, Growing +5% do +25%, Stable -5% do +5%, Declining ≤ -5%, New: 0 → >0."
                        ),
                        key="exp_trends",
                    )
                    if chosen_trends:
                        applied_filters["trend"] = chosen_trends
                        chips.append("Trend: " + ", ".join(TREND_META[t]["short_label"] for t in chosen_trends))

                elif fkey == "growth_pct":
                    gc1, gc2 = st.columns(2)
                    min_g = gc1.number_input("Min. wzrost r/r (%)", step=5.0, key="exp_min_growth")
                    max_g = gc2.number_input("Maks. wzrost r/r (%, 0 = brak)", step=10.0, key="exp_max_growth")
                    if min_g != 0.0:
                        applied_filters["min_growth_pct"] = min_g
                    if max_g != 0.0:
                        applied_filters["max_growth_pct"] = max_g
                    if min_g != 0.0 and max_g != 0.0:
                        chips.append(f"Wzrost r/r: {min_g:+.0f}% – {max_g:+.0f}%")
                    elif min_g != 0.0:
                        chips.append(f"Wzrost r/r ≥ {min_g:+.0f}%")
                    elif max_g != 0.0:
                        chips.append(f"Wzrost r/r ≤ {max_g:+.0f}%")

                elif fkey == "works_count":
                    wc1, wc2 = st.columns(2)
                    min_w = wc1.number_input("Min. publikacji", min_value=0, step=10, key="exp_min_works")
                    max_w = wc2.number_input("Maks. publikacji (0 = brak limitu)", min_value=0, step=50, key="exp_max_works")
                    if min_w > 0:
                        applied_filters["min_works"] = min_w
                    if max_w > 0:
                        applied_filters["max_works"] = max_w
                    if min_w > 0 and max_w > 0:
                        chips.append(f"Publikacje: {min_w} – {max_w}")
                    elif min_w > 0:
                        chips.append(f"Publikacje ≥ {min_w}")
                    elif max_w > 0:
                        chips.append(f"Publikacje ≤ {max_w}")

                elif fkey == "ai_ratio":
                    ai_pct = st.slider(
                        "Min. specjalizacja AI (% prac w AI)",
                        min_value=0,
                        max_value=100,
                        step=5,
                        key="exp_ai_pct",
                        help="Minimalny procent publikacji autora zaklasyfikowanych do tematyki AI.",
                    )
                    if ai_pct > 0:
                        applied_filters["min_ai_ratio"] = ai_pct / 100.0
                        chips.append(f"Specjalizacja AI ≥ {ai_pct}%")

                elif fkey == "topic_keyword":
                    topic_kw = st.text_input(
                        "Słowo kluczowe w tematyce AI",
                        placeholder="np. vision, robotics, language, medical...",
                        key="exp_topic",
                    )
                    if topic_kw.strip():
                        applied_filters["topic_keyword"] = topic_kw.strip()
                        chips.append(f'Tematyka: "{topic_kw.strip()}"')

                elif fkey == "seed_distance":
                    sc1, sc2 = st.columns(2)
                    chosen_seed = sc1.selectbox(
                        "Pionier AI",
                        options=list(SEED_NAMES.keys()),
                        format_func=lambda s: SEED_NAMES.get(s, s),
                        key="exp_seed_id",
                    )
                    max_hops = sc2.slider(
                        "Maks. przeskoków (Hops)",
                        min_value=0,
                        max_value=5,
                        key="exp_max_hops",
                    )
                    applied_filters["seed_id"] = chosen_seed
                    applied_filters["max_hops"] = max_hops
                    chips.append(f"Dystans: ≤ {max_hops} od {SEED_NAMES.get(chosen_seed, chosen_seed)}")

                elif fkey == "orcid_only":
                    has_orcid = st.checkbox(
                        "Pokaż wyłącznie badaczy ze zweryfikowanym profilem ORCID",
                        key="exp_orcid",
                    )
                    if has_orcid:
                        applied_filters["has_orcid"] = True
                        chips.append("Zweryfikowany ORCID")

if chips:
    chips_html = "".join(f'<span class="filter-chip">{html.escape(str(c))}</span>' for c in chips)
    st.markdown(f'<div class="chip-row">{chips_html}</div>', unsafe_allow_html=True)

st.markdown("---")

# ==============================================================================
# 3. Dedicated Sorting & Pagination Toolbar
# ==============================================================================
sort_col1, sort_col2, sort_col3, sort_col4 = st.columns([3.4, 2.2, 1.8, 2.6])
with sort_col1:
    sort_by = st.selectbox(
        "Sortuj wyniki według",
        options=list(SORT_OPTIONS.keys()),
        format_func=lambda k: SORT_OPTIONS[k]["label"],
        key="exp_sort_by",
    )
with sort_col2:
    sort_dir = st.selectbox(
        "Kolejność",
        options=["DESC", "ASC"],
        format_func=lambda d: "Malejąco ↓ (najwyższe)" if d == "DESC" else "Rosnąco ↑ (najniższe)",
        key="exp_sort_dir",
    )
with sort_col3:
    page_size = st.selectbox(
        "Na stronę",
        options=[25, 50, 100, 250],
        key="exp_page_size",
    )

# Reset page to 1 whenever filter/sort signature changes
query_sig = json.dumps(
    {"f": applied_filters, "sb": sort_by, "sd": sort_dir, "ps": page_size},
    sort_keys=True,
    default=str,
)
if st.session_state.get("exp_last_sig") != query_sig:
    st.session_state["exp_page"] = 1
    st.session_state["exp_last_sig"] = query_sig

current_page = int(st.session_state["exp_page"])

t0 = time.time()
total_count, df_page = load_researchers_page(
    DB_PATH,
    filters=applied_filters,
    sort_by=sort_by,
    sort_order=sort_dir,
    page_size=page_size,
    page=current_page,
)
query_secs = time.time() - t0
total_pages = max(1, math.ceil(total_count / page_size))
if current_page > total_pages:
    current_page = 1
    st.session_state["exp_page"] = 1

with sort_col4:
    st.markdown(
        f"<div style='font-size:0.84rem; font-weight:600; color:{T['text_muted']}; margin-bottom:0.32rem;'>Strona wyników</div>",
        unsafe_allow_html=True,
    )
    pg_prev, pg_info, pg_next = st.columns([1.2, 2.6, 1.2])
    pg_prev.button(
        "",
        icon=":material/chevron_left:",
        disabled=current_page <= 1,
        width="stretch",
        key="btn_prev_page",
        on_click=on_change_page,
        args=(-1, total_pages),
    )
    pg_info.markdown(
        f"<div style='text-align:center; padding-top:6px; font-size:0.88rem; font-weight:600; color:{T['text_secondary']};'>"
        f"{current_page} / {fmt_int(total_pages)}</div>",
        unsafe_allow_html=True,
    )
    pg_next.button(
        "",
        icon=":material/chevron_right:",
        disabled=current_page >= total_pages,
        width="stretch",
        key="btn_next_page",
        on_click=on_change_page,
        args=(1, total_pages),
    )

# ==============================================================================
# 4. Results Summary Header + Inline Quick Glossary Popover
# ==============================================================================
start_row = (current_page - 1) * page_size + 1 if total_count > 0 else 0
end_row = min(current_page * page_size, total_count)

hdr_l, hdr_r = st.columns([8, 4])
with hdr_l:
    st.markdown(
        f"**Znaleziono {fmt_int(total_count)} badaczy** "
        f"<span style='color:{T['text_muted']}; font-size:0.88rem;'>"
        f"(pozycje {fmt_int(start_row)}–{fmt_int(end_row)} • sortowanie: {SORT_OPTIONS[sort_by]['label']} "
        f"{'↓' if sort_dir == 'DESC' else '↑'} • {query_secs:.2f}s)</span>",
        unsafe_allow_html=True,
    )
with hdr_r:
    with st.popover("Metryki i trendy", icon=":material/info:", width="stretch"):
        st.markdown(f"**Trendy cytowań ({OVERVIEW['recent_year']} vs {OVERVIEW['prior_year']}):**")
        for key in TREND_ORDER:
            m = TREND_META[key]
            st.markdown(f"- **{m['short_label']}** (`{m['threshold']}`): {m['description']}")
        st.markdown("---")
        st.markdown(
            "- **Specjalizacja AI (%)**: odsetek publikacji badacza przypisanych do obszarów AI/CV/robotyki.\n"
            "- **h-index**: autor ma co najmniej *h* prac, z których każda była cytowana co najmniej *h* razy.\n"
            "- **Cyt. (ostatni rok)**: liczba cytowań uzyskanych w ostatnim pełnym roku kalendarzowym.\n"
            "- Pełne wyjaśnienia znajdziesz w zakładce **Metodologia i kryteria AI**."
        )

# ==============================================================================
# 5. Interactive Data Table (with click-to-select row!)
# ==============================================================================
selected_author_from_table: Optional[str] = None
if not df_page.empty:
    disp_df = df_page.copy()
    disp_df["country_display"] = disp_df["country"].apply(format_country_label)
    disp_df["ai_pct_display"] = (disp_df["ai_topic_ratio"].fillna(0.0) * 100.0).round(1)
    disp_df["openalex_url"] = disp_df["author_id"].apply(lambda aid: f"https://openalex.org/{aid}")

    table_view = disp_df[
        [
            "name",
            "institution",
            "country_display",
            "total_citations",
            "h_index",
            "works_count",
            "ai_pct_display",
            "citation_growth_pct",
            "openalex_url",
        ]
    ]

    table_event = st.dataframe(
        table_view,
        width="stretch",
        hide_index=True,
        height=min(560, 42 + len(table_view) * 35),
        on_select="rerun",
        selection_mode="single-row",
        column_config={
            "name": st.column_config.TextColumn("Badacz", width="medium"),
            "institution": st.column_config.TextColumn("Instytucja", width="medium"),
            "country_display": st.column_config.TextColumn("Kraj", width=155),
            "total_citations": st.column_config.NumberColumn("Cytowania", format="%d", width="small"),
            "h_index": st.column_config.NumberColumn("h-index", format="%d", width="small"),
            "works_count": st.column_config.NumberColumn("Prace", format="%d", width="small"),
            "ai_pct_display": st.column_config.ProgressColumn(
                "Specj. AI",
                min_value=0,
                max_value=100,
                format="%.0f%%",
                width="small",
                help="Procent publikacji badacza w dziedzinach AI.",
            ),
            "citation_growth_pct": st.column_config.NumberColumn(
                "Wzrost r/r",
                format="%+.1f%%",
                width="small",
                help=f"Zmiana procentowa cytowań między {OVERVIEW['prior_year']} a {OVERVIEW['recent_year']}.",
            ),
            "openalex_url": st.column_config.LinkColumn("Profil", display_text="OpenAlex ↗", width="small"),
        },
    )

    if table_event and table_event.selection and table_event.selection.rows:
        sel_idx = table_event.selection.rows[0]
        if 0 <= sel_idx < len(df_page):
            selected_author_from_table = str(df_page.iloc[sel_idx]["author_id"])

    exp_c1, exp_c2 = st.columns([6, 6])
    with exp_c1:
        st.caption("Kliknij dowolny wiersz w tabeli powyżej lub wybierz badacza poniżej, aby zobaczyć jego pełny profil.")
    with exp_c2:
        csv_export = df_page.drop(columns=["orcid"], errors="ignore").to_csv(index=False).encode("utf-8")
        st.download_button(
            label=f"Pobierz CSV ({len(df_page)} rekordów)",
            icon=":material/download:",
            data=csv_export,
            file_name=f"ai_researchers_strona_{current_page}.csv",
            mime="text/csv",
        )
else:
    st.info("Brak badaczy spełniających wybrane kryteria. Spróbuj poluzować część filtrów lub kliknij **Resetuj filtry**.")

# ==============================================================================
# 6. Deep-Dive Researcher Profile Card
# ==============================================================================
if not df_page.empty:
    st.markdown("---")
    st.subheader("Profil wybranego badacza", icon=":material/person:")

    author_options: Dict[str, str] = {}
    id_to_label: Dict[str, str] = {}
    for _, r in df_page.iterrows():
        lbl = (
            f"{r['name']} — {r['institution'] or 'Brak afiliacji'} "
            f"({r['country'] or '??'}, {fmt_int(r['total_citations'])} cyt.)"
        )
        author_options[lbl] = str(r["author_id"])
        id_to_label[str(r["author_id"])] = lbl

    labels_list = list(author_options.keys())
    default_sel_idx = 0
    if selected_author_from_table and selected_author_from_table in id_to_label:
        default_sel_idx = labels_list.index(id_to_label[selected_author_from_table])

    sel_c1, sel_c2 = st.columns([8, 4], vertical_alignment="bottom")
    with sel_c1:
        chosen_profile_label = st.selectbox(
            "Wybierz badacza do podglądu:",
            options=labels_list,
            index=default_sel_idx,
            help="Możesz również kliknąć dowolny wiersz w tabeli powyżej, aby automatycznie załadować profil.",
        )
    with sel_c2:
        st.caption("Kliknięcie wiersza w tabeli powyżej automatycznie otwiera profil tutaj.")

    chosen_author_id = author_options[chosen_profile_label]
    profile = load_author_profile(DB_PATH, chosen_author_id)

    if profile:
        trend_key = (profile.get("citation_trend") or "stable").lower()
        trend_meta = TREND_META.get(trend_key, TREND_META["stable"])
        orcid_val = profile.get("orcid")
        openalex_link = f"https://openalex.org/{profile.get('author_id')}"

        with st.container(border=True):
            # 1. Profile Header
            hdr_left, hdr_right = st.columns([8, 4], vertical_alignment="top")
            with hdr_left:
                st.markdown(f"### {profile.get('name')}")
                inst_text = html.escape(str(profile.get("institution") or "Brak przypisanej instytucji"))
                country_text = html.escape(format_country_label(profile.get("country")))
                st.markdown(f"**{inst_text}** &nbsp;•&nbsp; **{country_text}**", unsafe_allow_html=True)

                author_id_safe = html.escape(str(profile.get("author_id") or ""))
                openalex_href = html.escape(openalex_link, quote=True)
                links = [
                    f'OpenAlex: <a href="{openalex_href}" target="_blank" rel="noopener noreferrer" style="text-decoration:none; font-weight:600;"><code>{author_id_safe}</code> ↗</a>'
                ]
                if orcid_val:
                    orcid_href = html.escape(str(orcid_val), quote=True)
                    orcid_short = html.escape(str(orcid_val).replace("https://orcid.org/", ""))
                    links.append(
                        f'ORCID: <a href="{orcid_href}" target="_blank" rel="noopener noreferrer" style="text-decoration:none; font-weight:600;"><code>{orcid_short}</code> ↗</a>'
                    )
                st.markdown(" &nbsp;•&nbsp; ".join(links), unsafe_allow_html=True)

            with hdr_right:
                growth_pct = profile.get("citation_growth_pct")
                st.markdown(
                    f'<div style="text-align:right; padding-top:0.35rem;">'
                    f'{render_trend_pill_html(trend_key, growth_pct, is_dark=IS_DARK)}'
                    f'</div>',
                    unsafe_allow_html=True,
                )

            st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)

            # 2. Key Metrics Ribbon
            with st.container(border=True):
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Łączne cytowania", fmt_int(profile.get("total_citations", 0)))
                m2.metric("h-index / i10", f"{profile.get('h_index', 0)} / {profile.get('i10_index', 0)}")
                m3.metric(
                    "Publikacje (AI / razem)",
                    f"{fmt_int(profile.get('ai_works_count', 0))} / {fmt_int(profile.get('works_count', 0))}",
                )
                m4.metric("Specjalizacja AI", f"{float(profile.get('ai_topic_ratio') or 0) * 100:.1f}%")
                m5.metric("Cytowalność 2-letnia", f"{float(profile.get('two_yr_mean_citedness') or 0):.2f}")

            st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

            # 3. Row 1: Career Trajectory Chart & AI Topics (Equal 50/50 split)
            c1, c2 = st.columns(2)
            with c1:
                with st.container(border=True):
                    st.markdown("##### :material/show_chart: Trajektoria publikacji i cytowań w czasie")
                    yearly_stats = profile.get("yearly_stats", [])
                    if yearly_stats:
                        ydf = pd.DataFrame(yearly_stats)
                        fig_career = go.Figure()
                        fig_career.add_trace(
                            go.Bar(
                                x=ydf["year"],
                                y=ydf["works_count"],
                                name="Publikacje / rok",
                                marker_color=T["bar_works"],
                                yaxis="y",
                            )
                        )
                        fig_career.add_trace(
                            go.Scatter(
                                x=ydf["year"],
                                y=ydf["citations_count"],
                                name="Cytowania / rok",
                                mode="lines+markers",
                                line=dict(color=T["accent"], width=2.8),
                                marker=dict(size=5),
                                yaxis="y2",
                            )
                        )
                        fig_career.update_layout(
                            xaxis=dict(title="Rok", tickmode="linear", dtick=max(1, len(ydf) // 8)),
                            yaxis=dict(title="Publikacje", side="left", showgrid=True, gridcolor=T["grid"]),
                            yaxis2=dict(title="Cytowania", side="right", overlaying="y", showgrid=False),
                            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                            height=300,
                            margin=dict(l=15, r=15, t=30, b=15),
                        )
                        apply_plotly_theme(fig_career, T)
                        st.plotly_chart(fig_career, width="stretch")
                    else:
                        st.info("Brak danych rocznych o publikacjach i cytowaniach.")

            with c2:
                with st.container(border=True):
                    st.markdown("##### :material/category: Główne tematy badawcze AI")
                    topics_raw = profile.get("ai_topics")
                    has_topics = False
                    if topics_raw:
                        try:
                            topics_list = json.loads(topics_raw) if isinstance(topics_raw, str) else topics_raw
                            if topics_list:
                                has_topics = True
                                pills = "".join(
                                    f'<span class="topic-pill">{html.escape(str(t.get("display_name", "")))} ({html.escape(str(t.get("count", 0)))})</span>'
                                    for t in topics_list[:16]
                                )
                                st.markdown(
                                    f'<div style="min-height:285px; padding-top:6px;">{pills}</div>',
                                    unsafe_allow_html=True,
                                )
                        except Exception:
                            pass
                    if not has_topics:
                        st.info("Brak szczegółowej listy tematów badawczych AI w bazie.")

            st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

            # 4. Row 2: Top Co-Authors (Full width)
            with st.container(border=True):
                st.markdown("##### :material/group: Najczęstsi współautorzy")
                coauthors = profile.get("coauthors", [])
                if coauthors:
                    co_df = pd.DataFrame(coauthors)
                    co_df["Kraj"] = co_df["country"].apply(format_country_label)
                    st.dataframe(
                        co_df[["name", "institution", "Kraj", "shared_works_count", "total_citations"]].rename(
                            columns={
                                "name": "Współautor",
                                "institution": "Instytucja",
                                "Kraj": "Kraj",
                                "shared_works_count": "Wspólne prace",
                                "total_citations": "Cytowania",
                            }
                        ),
                        hide_index=True,
                        width="stretch",
                        height=280,
                        column_config={
                            "Współautor": st.column_config.TextColumn("Współautor", width="medium"),
                            "Instytucja": st.column_config.TextColumn("Instytucja", width="large"),
                            "Kraj": st.column_config.TextColumn("Kraj", width=160),
                            "Wspólne prace": st.column_config.NumberColumn("Wspólne prace", format="%d", width="small"),
                            "Cytowania": st.column_config.NumberColumn("Cytowania", format="%d", width="small"),
                        },
                    )
                else:
                    st.info("Brak zarejestrowanych współautorów w bazie.")

render_mini_footer(OVERVIEW)
