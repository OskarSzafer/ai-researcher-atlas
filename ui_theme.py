"""Shared theme tokens, styling helpers, Plotly theming, and formatting utilities."""

import math
from typing import Any, Dict, Optional, Tuple

import plotly.graph_objects as go
import streamlit as st

from constants import TREND_META, TREND_ORDER

THEME_TOKENS: Dict[str, Dict[str, str]] = {
    "light": {
        "bg": "#FFFFFF",
        "card_bg": "#FFFFFF",
        "surface": "#F8FAFC",
        "surface_alt": "#F1F5F9",
        "border": "#E2E8F0",
        "border_strong": "#CBD5E1",
        "text": "#0F172A",
        "text_secondary": "#334155",
        "text_muted": "#64748B",
        "accent": "#2563EB",
        "accent_soft_bg": "#EFF6FF",
        "accent_soft_border": "#BFDBFE",
        "accent_soft_text": "#1D4ED8",
        "highlight_pl": "#DC2626",
        "grid": "#F1F5F9",
        "bar_muted": "#94A3B8",
        "bar_light": "#CBD5E1",
        "bar_works": "#BFDBFE",
        "map_land": "#F1F5F9",
        "map_coast": "#CBD5E1",
        "edge_weak": "#CBD5E1",
        "edge_mid": "#94A3B8",
        "edge_strong": "#2563EB",
        "node_outline": "#FFFFFF",
        "node_label": "#0F172A",
        "rule_badge_bg": "rgba(255, 255, 255, 0.90)",
    },
    "dark": {
        "bg": "#0B1120",
        "card_bg": "#111C33",
        "surface": "#162032",
        "surface_alt": "#1E293B",
        "border": "#283548",
        "border_strong": "#3E4C5E",
        "text": "#F8FAFC",
        "text_secondary": "#CBD5E1",
        "text_muted": "#94A3B8",
        "accent": "#3B82F6",
        "accent_soft_bg": "rgba(59, 130, 246, 0.16)",
        "accent_soft_border": "rgba(96, 165, 250, 0.35)",
        "accent_soft_text": "#93C5FD",
        "highlight_pl": "#F87171",
        "grid": "#1E293B",
        "bar_muted": "#64748B",
        "bar_light": "#475569",
        "bar_works": "#1E3A8A",
        "map_land": "#162032",
        "map_coast": "#3E4C5E",
        "edge_weak": "#283548",
        "edge_mid": "#64748B",
        "edge_strong": "#60A5FA",
        "node_outline": "#0B1120",
        "node_label": "#F1F5F9",
        "rule_badge_bg": "rgba(11, 17, 32, 0.75)",
    },
}


def detect_native_theme() -> str:
    try:
        t = getattr(st.context.theme, "type", None)
        if t in ("light", "dark"):
            return t
    except Exception:
        pass
    return "light"


def get_theme_context() -> Tuple[str, bool, Dict[str, str], Dict[str, str]]:
    """Return (active_mode, is_dark, tokens, active_trend_colors) for the current run."""
    mode = str(st.session_state.get("_active_theme", "light"))
    is_dark = mode == "dark"
    tokens = THEME_TOKENS[mode]
    trend_colors = {k: get_trend_colors(k, is_dark)[0] for k in TREND_ORDER}
    return mode, is_dark, tokens, trend_colors


def get_trend_colors(trend_key: str, is_dark: bool) -> Tuple[str, str, str]:
    """Return (text_color, bg_color, border_color) for a trend badge/card."""
    meta = TREND_META.get(trend_key, TREND_META["stable"])
    if is_dark:
        return (
            meta.get("dark_color", meta["color"]),
            meta.get("dark_bg_color", meta["bg_color"]),
            meta.get("dark_border_color", meta["border_color"]),
        )
    return meta["color"], meta["bg_color"], meta["border_color"]


def inject_theme_styles(mode: str, native_mode: str) -> None:
    """Inject clean theme-aware styles, typography, and layout rules."""
    t = THEME_TOKENS[mode]

    shell_styles = f"""
        :root, .stApp {{
            --background-color: {t['bg']} !important;
            --secondary-background-color: {t['surface']} !important;
            --text-color: {t['text']} !important;
            --primary-color: {t['accent']} !important;
        }}
        .stApp,
        [data-testid="stAppViewContainer"],
        [data-testid="stMain"] {{
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stHeader"] {{
            border-bottom: 1px solid {t['border']} !important;
            background-color: {t['bg']} !important;
        }}
        [data-testid="stHeader"] a,
        [data-testid="stHeader"] span,
        [data-testid="stHeader"] p,
        [data-testid="stHeader"] svg {{
            color: {t['text']} !important;
            fill: {t['text']} !important;
        }}
        .stApp a {{
            color: {t['accent']} !important;
        }}
        .stApp hr {{
            border-color: {t['border']} !important;
        }}
        [data-testid="stVerticalBlockBorderWrapper"] {{
            border-color: {t['border']} !important;
            background-color: {t['card_bg']} !important;
        }}
        [data-testid="stDataFrame"] {{
            border: 1px solid {t['border']} !important;
            border-radius: 8px;
            overflow: hidden;
        }}
    """

    st.markdown(
        f"""
        <style>
        {shell_styles}
        .block-container {{
            max-width: 1380px;
        }}

        /* Clean end-user top bar: remove Deploy button & developer menu */
        [data-testid="stAppDeployButton"],
        [data-testid="stMainMenu"] {{
            display: none !important;
        }}
        [data-testid="stHeader"] {{
            border-bottom: 1px solid {t['border']};
            background-color: {t['bg']} !important;
        }}

        /* Dock Light/Dark switcher neatly in the top-right header bar on desktop */
        @media (min-width: 769px) {{
            .st-key-ui_theme_mode {{
                position: fixed !important;
                top: 0.48rem !important;
                right: 1.25rem !important;
                z-index: 999995 !important;
                width: auto !important;
            }}
            .st-key-ui_theme_mode [data-testid="stButtonGroup"] {{
                margin: 0 !important;
            }}
            .st-key-ui_theme_mode button {{
                padding-top: 0.22rem !important;
                padding-bottom: 0.22rem !important;
                min-height: 2rem !important;
                font-size: 0.82rem !important;
                border-radius: 8px !important;
                font-weight: 600 !important;
            }}
        }}

        /* Section Titles */
        .page-title {{
            font-size: 1.65rem;
            font-weight: 800;
            color: {t['text']};
            letter-spacing: -0.025em;
            margin-bottom: 0.15rem;
            line-height: 1.25;
            -webkit-font-smoothing: antialiased;
        }}
        .page-subtitle {{
            font-size: 0.92rem;
            color: {t['text_muted']};
            margin-bottom: 1rem;
            line-height: 1.5;
        }}
        .page-subtitle b {{
            color: {t['text']};
            font-weight: 600;
        }}

        /* Pills & Badges */
        .chip-row {{
            display: flex;
            flex-wrap: wrap;
            gap: 7px;
            margin: 0.45rem 0 0.85rem 0;
            align-items: center;
        }}
        .filter-chip {{
            display: inline-flex;
            align-items: center;
            background-color: {t['accent_soft_bg']};
            color: {t['accent_soft_text']};
            border: 1px solid {t['accent_soft_border']};
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.8rem;
            font-weight: 600;
            letter-spacing: 0.01em;
            box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
            line-height: 1.35;
        }}
        .topic-pill {{
            display: inline-block;
            background-color: {t['surface_alt']};
            color: {t['text_secondary']};
            border: 1px solid {t['border']};
            border-radius: 999px;
            padding: 4px 12px;
            font-size: 0.8rem;
            font-weight: 500;
            margin: 0 5px 6px 0;
            line-height: 1.35;
        }}
        .trend-pill {{
            display: inline-flex;
            align-items: center;
            gap: 4px;
            border-radius: 999px;
            padding: 3px 12px;
            font-size: 0.8rem;
            font-weight: 700;
            letter-spacing: 0.02em;
            border: 1px solid transparent;
            line-height: 1.35;
        }}

        /* Glossary & Trend Cards */
        .trend-card {{
            border-radius: 10px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
            border: 1px solid {t['border']};
            transition: border-color 0.15s ease;
        }}
        .trend-card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.4rem;
        }}
        .trend-card-title {{
            font-weight: 700;
            font-size: 0.95rem;
            letter-spacing: -0.01em;
        }}
        .trend-card-rule {{
            font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
            font-size: 0.78rem;
            font-weight: 600;
            padding: 2px 8px;
            border-radius: 6px;
            background: {t['rule_badge_bg']};
        }}
        .trend-card-desc {{
            font-size: 0.86rem;
            color: {t['text_secondary']};
            line-height: 1.55;
            margin: 0;
        }}

        /* Profile Card */
        .profile-header-box {{
            background: {t['surface']};
            border: 1px solid {t['border']};
            border-radius: 12px;
            padding: 1.15rem 1.3rem;
            margin-bottom: 1rem;
        }}
        .profile-name {{
            font-size: 1.45rem;
            font-weight: 800;
            color: {t['text']};
            margin: 0 0 0.25rem 0;
            letter-spacing: -0.02em;
        }}
        .profile-meta {{
            font-size: 0.9rem;
            color: {t['text_secondary']};
            line-height: 1.6;
        }}
        .mini-stat {{
            background: {t['card_bg']};
            border: 1px solid {t['border']};
            border-radius: 10px;
            padding: 0.7rem 0.85rem;
            text-align: left;
        }}
        .mini-stat-label {{
            font-size: 0.74rem;
            color: {t['text_muted']};
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}
        .mini-stat-val {{
            font-size: 1.25rem;
            font-weight: 800;
            color: {t['text']};
            margin-top: 0.15rem;
            letter-spacing: -0.02em;
        }}

        /* Info Footer */
        .footer-card {{
            background: {t['surface']};
            border: 1px solid {t['border']};
            border-radius: 12px;
            padding: 1.25rem 1.45rem;
            margin-top: 1.5rem;
            color: {t['text_secondary']};
            font-size: 0.86rem;
            line-height: 1.6;
        }}
        .footer-title {{
            font-size: 0.92rem;
            font-weight: 700;
            color: {t['text']};
            margin-bottom: 0.45rem;
            letter-spacing: -0.01em;
        }}
        .footer-divider {{
            border: none;
            border-top: 1px solid {t['border']};
            margin: 0.85rem 0;
        }}
        .footer-meta-line {{
            font-size: 0.8rem;
            color: {t['text_muted']};
            display: flex;
            flex-wrap: wrap;
            gap: 1rem;
            justify-content: space-between;
        }}

        /* Compact global footer for subpages */
        .mini-footer {{
            margin-top: 2rem;
            padding-top: 0.85rem;
            border-top: 1px solid {t['border']};
            font-size: 0.78rem;
            color: {t['text_muted']};
            display: flex;
            flex-wrap: wrap;
            justify-content: space-between;
            gap: 0.5rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def apply_plotly_theme(fig: go.Figure, t: Dict[str, str]) -> go.Figure:
    """Apply consistent light/dark typography, gridlines, and hover tooltips to Plotly charts."""
    fig.update_layout(
        font=dict(color=t["text"], family="Inter, system-ui, sans-serif"),
        title_font=dict(color=t["text"], family="Inter, system-ui, sans-serif"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(
            bgcolor=t["surface"],
            font_color=t["text"],
            bordercolor=t["border_strong"],
            font_family="Inter, system-ui, sans-serif",
        ),
    )
    fig.update_xaxes(gridcolor=t["grid"], zerolinecolor=t["border"])
    fig.update_yaxes(gridcolor=t["grid"], zerolinecolor=t["border"])
    return fig


def fmt_int(value: Any) -> str:
    """Format integer with thin non-breaking space as thousands separator (Polish style)."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "0"
    return f"{int(round(float(value))):,}".replace(",", "\u202f")


def fmt_pct(value: Any, signed: bool = False, decimals: int = 1) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    v = float(value)
    if signed:
        return f"{v:+.{decimals}f}%"
    return f"{v:.{decimals}f}%"


def render_trend_pill_html(
    trend: Optional[str], growth_pct: Optional[float] = None, is_dark: bool = False
) -> str:
    key = (trend or "stable").lower()
    meta = TREND_META.get(key, TREND_META["stable"])
    fg, bg, brd = get_trend_colors(key, is_dark)
    extra = f" ({fmt_pct(growth_pct, signed=True)})" if growth_pct is not None else ""
    return (
        f'<span class="trend-pill" style="background:{bg};'
        f'color:{fg};border-color:{brd};">'
        f'{meta["badge_text"]}{extra}</span>'
    )


def render_mini_footer(overview: Dict[str, Any]) -> None:
    st.markdown(
        f"""
        <div class="mini-footer">
            <span>Źródło danych: <a href="https://openalex.org" target="_blank">OpenAlex</a> (licencja CC0 1.0 — domena publiczna)</span>
            <span>Stan bazy: <b>{overview['snapshot_date_str']}</b> • Okno trendów: <b>{overview['recent_year']} vs {overview['prior_year']}</b></span>
        </div>
        """,
        unsafe_allow_html=True,
    )
