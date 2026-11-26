"""Static metadata, geographic mappings, trend definitions, and glossary constants."""

from typing import Any, Dict, List, Optional
import pycountry

# ==============================================================================
# AI Pioneer Seeds (embedded so this project is 100% self-contained)
# ==============================================================================
SEED_INFO: Dict[str, Dict[str, str]] = {
    "lecun": {
        "author_id": "A5001226970",
        "name": "Yann LeCun",
        "area": "Deep Learning & Self-Supervised Learning (US/FR)",
    },
    "hinton": {
        "author_id": "A5108093963",
        "name": "Geoffrey E. Hinton",
        "area": "Deep Learning & Neural Networks (CA)",
    },
    "bengio": {
        "author_id": "A5086198262",
        "name": "Yoshua Bengio",
        "area": "Deep Learning & Generative AI (CA)",
    },
    "hassabis": {
        "author_id": "A5005349213",
        "name": "Demis Hassabis",
        "area": "Reinforcement Learning & Scientific AI (UK)",
    },
    "ng": {
        "author_id": "A5102617494",
        "name": "Andrew Y. Ng",
        "area": "Machine Learning & Applied AI (US)",
    },
    "feifei": {
        "author_id": "A5100450462",
        "name": "Li Fei-Fei",
        "area": "Computer Vision & Multimodal AI (US)",
    },
    "manning": {
        "author_id": "A5046006076",
        "name": "Christopher D. Manning",
        "area": "NLP, Computational Linguistics & LLMs (US)",
    },
    "sutskever": {
        "author_id": "A5006446297",
        "name": "Ilya Sutskever",
        "area": "Foundation Models, LLMs & Deep Learning (US)",
    },
    "sutton": {
        "author_id": "A5004923102",
        "name": "Richard S. Sutton",
        "area": "Reinforcement Learning (CA)",
    },
    "scholkopf": {
        "author_id": "A5044005697",
        "name": "Bernhard Schölkopf",
        "area": "Statistical ML, Causality & ELLIS (DE/EU)",
    },
    "valko": {
        "author_id": "A5106038276",
        "name": "Michal Valko",
        "area": "Reinforcement Learning, Bandits & LLMs (FR/EU)",
    },
}

SEED_NAMES: Dict[str, str] = {k: v["name"] for k, v in SEED_INFO.items()}

PROMINENT_RESEARCHERS: List[Dict[str, str]] = [
    {"name": "Yann LeCun", "id": "A5001226970", "country": "US", "label": "Yann LeCun (Meta AI / NYU, US)"},
    {"name": "Yoshua Bengio", "id": "A5086198262", "country": "CA", "label": "Yoshua Bengio (Mila / UdeM, CA)"},
    {"name": "Geoffrey E. Hinton", "id": "A5108093963", "country": "CA", "label": "Geoffrey E. Hinton (U. Toronto, CA)"},
    {"name": "Kaiming He", "id": "A5100700361", "country": "US", "label": "Kaiming He (MIT, US)"},
    {"name": "Ilya Sutskever", "id": "A5006446297", "country": "US", "label": "Ilya Sutskever (SSI / OpenAI, US)"},
    {"name": "Demis Hassabis", "id": "A5005349213", "country": "GB", "label": "Demis Hassabis (Google DeepMind, GB)"},
    {"name": "Andrew Zisserman", "id": "A5057678172", "country": "GB", "label": "Andrew Zisserman (Oxford, GB)"},
    {"name": "Pieter Abbeel", "id": "A5049349154", "country": "US", "label": "Pieter Abbeel (UC Berkeley, US)"},
    {"name": "Sergey Levine", "id": "A5026322200", "country": "US", "label": "Sergey Levine (UC Berkeley, US)"},
    {"name": "Li Fei-Fei", "id": "A5100450462", "country": "US", "label": "Li Fei-Fei (Stanford, US)"},
    {"name": "Andrew Y. Ng", "id": "A5102617494", "country": "US", "label": "Andrew Y. Ng (Stanford, US)"},
    {"name": "Bernhard Schölkopf", "id": "A5044005697", "country": "DE", "label": "Bernhard Schölkopf (MPI-IS, DE)"},
    {"name": "Janusz Kacprzyk", "id": "A5005837856", "country": "PL", "label": "Janusz Kacprzyk (IBS PAN, PL)"},
    {"name": "Andrzej S Cichocki", "id": "A5018676117", "country": "PL", "label": "Andrzej S Cichocki (RIKEN / UMK, PL)"},
    {"name": "Michał Choraś", "id": "A5009283476", "country": "PL", "label": "Michał Choraś (PBS Bydgoszcz, PL)"},
    {"name": "Rafał Kozik", "id": "A5042632349", "country": "PL", "label": "Rafał Kozik (PBS Bydgoszcz, PL)"},
    {"name": "Antoni Rogalski", "id": "A5082759235", "country": "PL", "label": "Antoni Rogalski (WAT Warszawa, PL)"},
]

# ==============================================================================
# Citation Trend Metadata & Definitions
# ==============================================================================
TREND_ORDER = ["accelerating", "growing", "stable", "declining", "new"]

TREND_META: Dict[str, Dict[str, str]] = {
    "accelerating": {
        "display_name": "Surging",
        "label": "Surging (silny wzrost)",
        "short_label": "▲▲ Surging",
        "badge_text": "▲▲ Surging",
        "threshold": "≥ +25% r/r",
        "color": "#059669",
        "bg_color": "#ECFDF5",
        "border_color": "#A7F3D0",
        "dark_color": "#34D399",
        "dark_bg_color": "rgba(16, 185, 129, 0.16)",
        "dark_border_color": "rgba(52, 211, 153, 0.35)",
        "description": (
            "Liczba cytowań w ostatnim pełnym roku wzrosła o co najmniej 25% względem "
            "roku poprzedniego. Często wskazuje na przełomową publikację lub wschodzącego lidera."
        ),
    },
    "growing": {
        "display_name": "Growing",
        "label": "Growing (stabilny wzrost)",
        "short_label": "▲ Growing",
        "badge_text": "▲ Growing",
        "threshold": "+5% do +25% r/r",
        "color": "#2563EB",
        "bg_color": "#EFF6FF",
        "border_color": "#BFDBFE",
        "dark_color": "#60A5FA",
        "dark_bg_color": "rgba(59, 130, 246, 0.16)",
        "dark_border_color": "rgba(96, 165, 250, 0.35)",
        "description": (
            "Liczba cytowań w ostatnim pełnym roku wzrosła o 5% do 25% względem roku poprzedniego. "
            "Oznacza zdrowy, systematyczny rozwój rozpoznawalności badacza."
        ),
    },
    "stable": {
        "display_name": "Stable",
        "label": "Stable (stabilny poziom)",
        "short_label": "● Stable",
        "badge_text": "● Stable",
        "threshold": "-5% do +5% r/r",
        "color": "#B45309",
        "bg_color": "#FEF3C7",
        "border_color": "#FDE68A",
        "dark_color": "#FBBF24",
        "dark_bg_color": "rgba(245, 158, 11, 0.16)",
        "dark_border_color": "rgba(251, 191, 36, 0.35)",
        "description": (
            "Zmiana cytowań rok do roku mieści się w przedziale od -5% do +5% "
            "(lub brak cytowań w obu analizowanych latach). Typowe dla ugruntowanych badaczy."
        ),
    },
    "declining": {
        "display_name": "Declining",
        "label": "Declining (spadek)",
        "short_label": "▼ Declining",
        "badge_text": "▼ Declining",
        "threshold": "≤ -5% r/r",
        "color": "#DC2626",
        "bg_color": "#FEF2F2",
        "border_color": "#FECACA",
        "dark_color": "#F87171",
        "dark_bg_color": "rgba(239, 68, 68, 0.16)",
        "dark_border_color": "rgba(248, 113, 113, 0.35)",
        "description": (
            "Liczba cytowań spadła o ponad 5% względem roku poprzedniego. "
            "Uwaga: u wielkich pionierów o dziesiątkach tysięcy cytowań niewielki spadek procentowy bywa naturalnym efektem wysokiej bazy."
        ),
    },
    "new": {
        "display_name": "New",
        "label": "New (nowa dynamika)",
        "short_label": "★ New",
        "badge_text": "★ New",
        "threshold": "0 → >0 r/r",
        "color": "#7C3AED",
        "bg_color": "#F5F3FF",
        "border_color": "#DDD6FE",
        "dark_color": "#A78BFA",
        "dark_bg_color": "rgba(139, 92, 246, 0.16)",
        "dark_border_color": "rgba(167, 139, 250, 0.35)",
        "description": (
            "Badacz uzyskał 0 cytowań w roku bazowym, lecz pojawiły się cytowania w ostatnim pełnym roku "
            "(np. początek kariery lub powrót aktywności publikacyjnej)."
        ),
    },
}

TREND_COLOR_MAP: Dict[str, str] = {k: v["color"] for k, v in TREND_META.items()}

# ==============================================================================
# Regions & Country Labels
# ==============================================================================
REGIONS: Dict[str, Optional[List[str]]] = {
    "Cały świat (wszystkie kraje)": None,
    "Europa (wszystkie kraje)": [
        "AL", "AD", "AT", "BY", "BE", "BA", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR",
        "DE", "GR", "HU", "IS", "IE", "IT", "LV", "LI", "LT", "LU", "MT", "MD", "MC", "ME",
        "NL", "MK", "NO", "PL", "PT", "RO", "RU", "SM", "RS", "SK", "SI", "ES", "SE", "CH",
        "UA", "GB", "VA",
    ],
    "Unia Europejska (UE-27)": [
        "AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE",
        "IT", "LV", "LT", "LU", "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE",
    ],
    "Ameryka Północna": ["US", "CA", "MX"],
    "Azja": ["CN", "JP", "KR", "IN", "SG", "TW", "HK", "IL", "SA", "AE", "MY", "TH", "VN", "ID", "PK", "BD", "PH"],
    "Ameryka Łacińska": ["BR", "AR", "CL", "CO", "PE", "UY", "CR", "PA", "MX"],
    "Bliski Wschód i Afryka": ["IL", "SA", "AE", "TR", "QA", "ZA", "EG", "NG", "KE", "MA", "TN", "GH"],
    "Oceania": ["AU", "NZ"],
}

COUNTRY_NAMES: Dict[str, str] = {
    "PL": "Polska",
    "US": "Stany Zjednoczone",
    "GB": "Wielka Brytania",
    "DE": "Niemcy",
    "FR": "Francja",
    "CA": "Kanada",
    "CN": "Chiny",
    "JP": "Japonia",
    "IT": "Włochy",
    "ES": "Hiszpania",
    "CH": "Szwajcaria",
    "NL": "Holandia",
    "SE": "Szwecja",
    "AU": "Australia",
    "KR": "Korea Południowa",
    "IN": "Indie",
    "IL": "Izrael",
    "BE": "Belgia",
    "AT": "Austria",
    "DK": "Dania",
    "FI": "Finlandia",
    "NO": "Norwegia",
    "CZ": "Czechy",
    "UA": "Ukraina",
    "SG": "Singapur",
    "BR": "Brazylia",
    "TW": "Tajwan",
    "PT": "Portugalia",
    "GR": "Grecja",
    "HU": "Węgry",
    "RO": "Rumunia",
    "IE": "Irlandia",
    "NZ": "Nowa Zelandia",
    "TR": "Turcja",
    "RU": "Rosja",
    "ZA": "RPA",
    "MX": "Meksyk",
    "CL": "Chile",
    "AR": "Argentyna",
    "CO": "Kolumbia",
    "EG": "Egipt",
    "SA": "Arabia Saudyjska",
    "AE": "ZEA",
    "IR": "Iran",
    "EE": "Estonia",
    "SK": "Słowacja",
    "LT": "Litwa",
    "SI": "Słowenia",
    "HR": "Chorwacja",
    "BG": "Bułgaria",
    "LV": "Łotwa",
    "CY": "Cypr",
    "LU": "Luksemburg",
    "IS": "Islandia",
    "RS": "Serbia",
    "TH": "Tajlandia",
    "VN": "Wietnam",
    "MY": "Malezja",
    "ID": "Indonezja",
    "PK": "Pakistan",
    "BD": "Bangladesz",
    "PH": "Filipiny",
    "HK": "Hongkong",
}


def format_country_label(code: Optional[str]) -> str:
    if not isinstance(code, str):
        return "Nieokreślony"
    clean = code.strip().upper()
    if not clean or clean == "UNKNOWN":
        return "Nieokreślony"
    name = COUNTRY_NAMES.get(clean)
    if name:
        return f"{name} ({clean})"
    try:
        match = pycountry.countries.get(alpha_2=clean)
        return f"{match.name} ({clean})" if match else clean
    except (LookupError, KeyError, AttributeError):
        return clean


def to_iso3(code: Optional[str]) -> Optional[str]:
    if not isinstance(code, str) or not code.strip():
        return None
    try:
        match = pycountry.countries.get(alpha_2=code.strip().upper())
        return match.alpha_3 if match else None
    except (LookupError, KeyError, AttributeError):
        return None


def get_country_name(code: Optional[str]) -> str:
    if not isinstance(code, str):
        return "Nieokreślony"
    clean = code.strip().upper()
    if not clean or clean == "UNKNOWN":
        return "Nieokreślony"
    if clean in COUNTRY_NAMES:
        return COUNTRY_NAMES[clean]
    try:
        match = pycountry.countries.get(alpha_2=clean)
        return match.name if match else clean
    except (LookupError, KeyError, AttributeError):
        return clean


# ==============================================================================
# Sorting Options for Researcher Explorer
# ==============================================================================
SORT_OPTIONS: Dict[str, Dict[str, Any]] = {
    "total_citations": {
        "label": "Łączne cytowania",
        "sql_col": "r.total_citations",
        "default_dir": "DESC",
    },
    "h_index": {
        "label": "h-index",
        "sql_col": "r.h_index",
        "default_dir": "DESC",
    },
    "citation_growth_pct": {
        "label": "Wzrost cytowań r/r (%)",
        "sql_col": "r.citation_growth_pct",
        "default_dir": "DESC",
    },
    "citations_recent_year": {
        "label": "Cytowania w ostatnim pełnym roku",
        "sql_col": "r.citations_recent_year",
        "default_dir": "DESC",
    },
    "works_count": {
        "label": "Liczba wszystkich publikacji",
        "sql_col": "r.works_count",
        "default_dir": "DESC",
    },
    "ai_works_count": {
        "label": "Liczba publikacji AI",
        "sql_col": "r.ai_works_count",
        "default_dir": "DESC",
    },
    "ai_topic_ratio": {
        "label": "Specjalizacja AI (%)",
        "sql_col": "r.ai_topic_ratio",
        "default_dir": "DESC",
    },
    "two_yr_mean_citedness": {
        "label": "Średnia cytowalność 2-letnia",
        "sql_col": "r.two_yr_mean_citedness",
        "default_dir": "DESC",
    },
    "name": {
        "label": "Nazwisko badacza",
        "sql_col": "r.name",
        "default_dir": "ASC",
    },
}
