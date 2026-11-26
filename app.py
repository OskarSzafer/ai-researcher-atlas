#!/usr/bin/env python3
"""AI Researcher Atlas — Entrypoint & Top Navigation Router."""

import streamlit as st

from db_queries import (
    load_database_overview,
    resolve_database_path,
)
from ui_theme import (
    detect_native_theme,
    fmt_int,
    inject_theme_styles,
)

# ==============================================================================
# Page Configuration (No Sidebar — Full-Width Top Navigation)
# ==============================================================================
st.set_page_config(
    page_title="AI Researcher Atlas",
    page_icon=":material/psychology:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

NATIVE_THEME = detect_native_theme()

# Default theme respects the user's browser/system preference ("light" or "dark")
if "ui_theme_mode" not in st.session_state:
    st.session_state["ui_theme_mode"] = NATIVE_THEME
if "ui_theme_last_valid" not in st.session_state:
    st.session_state["ui_theme_last_valid"] = NATIVE_THEME

# ==============================================================================
# Resolve Single Fixed Database & Load Static Overview Metadata
# ==============================================================================
try:
    DB_PATH, _ = resolve_database_path()
except Exception as exc:
    st.error(f"Nie udało się uruchomić bazy danych: {exc}")
    st.stop()

if not DB_PATH:
    st.error(
        "Nie znaleziono pliku bazy danych SQLite (`researchers_prod.db`).\n\n"
        "Pobierz plik `researchers_prod.db` do katalogu głównego projektu (zgodnie z instrukcją "
        "w pliku `README.md`) albo do podkatalogu `data/researchers_prod.db`, lub wskaż własną "
        "ścieżkę przez zmienną środowiskową `RESEARCHER_DB_PATH`."
    )
    st.stop()

with st.spinner("Wczytywanie statystyk bazy danych..."):
    OVERVIEW = load_database_overview(DB_PATH)

st.session_state["_db_path"] = DB_PATH
st.session_state["_overview"] = OVERVIEW

# ==============================================================================
# Native Top Navigation (Zero Sidebar)
# ==============================================================================
pages = [
    st.Page(
        "app_pages/overview.py",
        title="Przegląd bazy",
        icon=":material/dashboard:",
        url_path="przeglad",
        default=True,
    ),
    st.Page(
        "app_pages/explorer.py",
        title="Eksplorator badaczy",
        icon=":material/person_search:",
        url_path="eksplorator",
    ),
    st.Page(
        "app_pages/demographics.py",
        title="Mapa i demografia",
        icon=":material/public:",
        url_path="demografia",
    ),
    st.Page(
        "app_pages/network.py",
        title="Sieć współpracy",
        icon=":material/hub:",
        url_path="siec",
    ),
    st.Page(
        "app_pages/glossary.py",
        title="Metodologia i kryteria AI",
        icon=":material/fact_check:",
        url_path="metodologia",
    ),
]

current_page = st.navigation(pages, position="top")

# Shared Top Page Header (Title + Subtitle on Left, Light/Dark Switcher on Right)
PAGE_HEADERS = {
    "przeglad": (
        "Przegląd bazy danych",
        f'Zasięg bazy badaczy AI: <b>{fmt_int(OVERVIEW["countries_count"])}</b> krajów &nbsp;•&nbsp; '
        f'<b>{fmt_int(OVERVIEW["institutions_count"])}</b> instytucji &nbsp;•&nbsp; '
        f'<b>{fmt_int(OVERVIEW["high_impact_count"])}</b> liderów (10k+ cytowań)',
    ),
    "eksplorator": (
        "Eksplorator badaczy AI",
        "Wyszukuj, filtruj i sortuj badaczy z całego świata oraz przeglądaj szczegółowe profile kariery i współautorów.",
    ),
    "demografia": (
        "Mapa i demografia badaczy AI",
        "Rozkład geograficzny, wiodące ośrodki naukowe oraz zależność między h-indexem a cytowaniami.",
    ),
    "siec": (
        "Sieć współpracy naukowej",
        "Eksploruj klastry współautorstwa, lokalne środowiska naukowe oraz ego-sieci wybranych badaczy.",
    ),
    "metodologia": (
        "Metodologia, kryteria kwalifikacji i metryki AI",
        "Szczegółowy opis reguł kwalifikacji badaczy AI, lista uwzględnionych poddziedzin i tematów OpenAlex oraz definicje wskaźników bibliometrycznych.",
    ),
    "slownik": (
        "Metodologia, kryteria kwalifikacji i metryki AI",
        "Szczegółowy opis reguł kwalifikacji badaczy AI, lista uwzględnionych poddziedzin i tematów OpenAlex oraz definicje wskaźników bibliometrycznych.",
    ),
}

hdr_title, hdr_subtitle = PAGE_HEADERS.get(current_page.url_path, (current_page.title, ""))

# Compact Light/Dark switcher (docked into the top-right header bar via .st-key-ui_theme_mode)
chosen_theme = st.segmented_control(
    "Motyw",
    options=["light", "dark"],
    format_func=lambda m: ":material/light_mode: Jasny" if m == "light" else ":material/dark_mode: Ciemny",
    selection_mode="single",
    label_visibility="collapsed",
    width="content",
    key="ui_theme_mode",
)
if chosen_theme in ("light", "dark"):
    st.session_state["ui_theme_last_valid"] = chosen_theme
    ACTIVE_THEME = chosen_theme
else:
    ACTIVE_THEME = str(st.session_state.get("ui_theme_last_valid", "light"))

st.session_state["_active_theme"] = ACTIVE_THEME
inject_theme_styles(ACTIVE_THEME, NATIVE_THEME)

st.markdown(f'<div class="page-title">{hdr_title}</div>', unsafe_allow_html=True)
if hdr_subtitle:
    st.markdown(f'<div class="page-subtitle">{hdr_subtitle}</div>', unsafe_allow_html=True)

# Execute active page
current_page.run()
