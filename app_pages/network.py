"""Collaboration Network page: interactive co-authorship subgraph explorer."""

from typing import Any, Dict, Optional, Tuple

import networkx as nx
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from constants import (
    PROMINENT_RESEARCHERS,
    REGIONS,
    format_country_label,
)
from db_queries import (
    load_country_collaborations,
    load_dense_core_collaborations,
    load_ego_collaborations,
    load_top_collaborations,
    load_top_researcher_in_country,
    search_researcher_candidates,
)
from ui_theme import apply_plotly_theme, fmt_int, get_theme_context, render_mini_footer

DB_PATH: str = st.session_state["_db_path"]
OVERVIEW = st.session_state["_overview"]
_, IS_DARK, T, _ = get_theme_context()

col_ctrl, col_graph = st.columns([3.8, 8.2])

with col_ctrl:
    with st.container(border=True):
        st.markdown("##### :material/tune: Ustawienia grafu")
        subgraph_mode = st.selectbox(
            "Perspektywa sieci",
            options=[
                "Społeczność kraju lub regionu",
                "Ego-sieć wybranego badacza",
                "Globalne jądro AI (Top cytowani)",
                "Najsilniejsze duety współpracy",
            ],
            index=0,
            help="Wybierz, jaki wycinek grafu współautorstwa chcesz przeanalizować.",
        )

        ego_target_id: Optional[str] = None
        ego_target_name: Optional[str] = None
        country_targets: Optional[Tuple[str, ...]] = None

        if "Społeczność kraju" in subgraph_mode:
            c_opts = [
                "Polska (PL)",
                "Europa (wszystkie kraje)",
                "Unia Europejska (UE-27)",
                "Niemcy (DE)",
                "Wielka Brytania (GB)",
                "Francja (FR)",
                "Szwajcaria (CH)",
                "Stany Zjednoczone (US)",
                "Chiny (CN)",
                "Kanada (CA)",
            ]
            chosen_c = st.selectbox("Kraj lub region", options=c_opts, index=0)
            if chosen_c == "Europa (wszystkie kraje)":
                country_targets = tuple(REGIONS["Europa (wszystkie kraje)"] or [])
            elif chosen_c == "Unia Europejska (UE-27)":
                country_targets = tuple(REGIONS["Unia Europejska (UE-27)"] or [])
            else:
                country_targets = (chosen_c.split("(")[-1].replace(")", "").strip(),)

            node_limit = st.slider(
                "Pula czołowych badaczy w regionie",
                min_value=15,
                max_value=200,
                value=65,
                step=5,
            )

        elif "Ego-sieć" in subgraph_mode:
            preset_labels = ["Wyszukaj badacza..."] + [p["label"] for p in PROMINENT_RESEARCHERS]
            chosen_preset = st.selectbox("Wybierz badacza", options=preset_labels, index=0)

            if chosen_preset.startswith("Wyszukaj"):
                default_top_pl = load_top_researcher_in_country(DB_PATH, "PL") or "Andrzej S Cichocki"
                ego_q = st.text_input(
                    "Nazwisko lub OpenAlex ID",
                    placeholder="np. Cichocki, Hinton, Kacprzyk...",
                    value=default_top_pl,
                )
                candidates = search_researcher_candidates(DB_PATH, ego_q)
                if candidates:
                    cand_map = {
                        f"{c['name']} ({c['country'] or '??'}, {fmt_int(c['total_citations'])} cyt.)": c
                        for c in candidates
                    }
                    sel_cand = st.selectbox("Dopasowani badacze", options=list(cand_map.keys()))
                    ego_target_id = cand_map[sel_cand]["author_id"]
                    ego_target_name = cand_map[sel_cand]["name"]
                else:
                    st.warning("Nie znaleziono badacza dla tej frazy.")
            else:
                p_match = next(p for p in PROMINENT_RESEARCHERS if p["label"] == chosen_preset)
                ego_target_id = p_match["id"]
                ego_target_name = p_match["name"]

            node_limit = st.slider(
                "Maks. liczba współautorów",
                min_value=10,
                max_value=120,
                value=35,
                step=5,
            )

        elif "Globalne jądro" in subgraph_mode:
            node_limit = st.slider(
                "Pula liderów globalnych",
                min_value=15,
                max_value=180,
                value=60,
                step=5,
            )
        else:
            node_limit = st.slider(
                "Pula bazowa czołowych autorów",
                min_value=20,
                max_value=250,
                value=100,
                step=10,
            )

        min_shared = st.slider(
            "Min. wspólnych publikacji",
            min_value=1,
            max_value=25,
            value=2 if "duety" not in subgraph_mode else 5,
            help="Minimalna liczba wspólnych prac łącząca dwóch badaczy krawędzią.",
        )
        max_edges = st.slider(
            "Maks. liczba połączeń (krawędzi)",
            min_value=20,
            max_value=450,
            value=180,
            step=20,
        )

        with st.expander("Wygląd i etykiety", icon=":material/palette:", expanded=False):
            layout_algo = st.selectbox("Układ grafu", ["Force-Directed (Spring)", "Kołowy (Circular)", "Warstwowy (Shell)"])
            spring_k = st.slider("Odstępy między węzłami", 0.2, 2.0, 0.75, 0.05)
            node_color_mode = st.selectbox(
                "Kolor węzłów",
                ["Kraj", "Liczba połączeń (Huby)", "Cytowania (skala log.)"],
            )
            label_mode = st.selectbox(
                "Etykiety nazwisk",
                ["Kluczowe huby (≥ 3 połączenia)", "Wszyscy", "Brak (tylko podpowiedź po najechaniu)"],
            )

# Fetch graph edges
if "Ego-sieć" in subgraph_mode and ego_target_id:
    collab_df = load_ego_collaborations(
        DB_PATH, ego_target_id, max_coauthors=node_limit, min_shared=min_shared, max_edges=max_edges
    )
elif "Społeczność kraju" in subgraph_mode and country_targets:
    collab_df = load_country_collaborations(
        DB_PATH, country_targets, top_author_count=node_limit, min_shared=min_shared, max_edges=max_edges
    )
elif "Globalne jądro" in subgraph_mode:
    collab_df = load_dense_core_collaborations(
        DB_PATH, top_author_count=node_limit, min_shared=min_shared, max_edges=max_edges
    )
else:
    collab_df = load_top_collaborations(
        DB_PATH, top_author_count=node_limit, min_shared=min_shared, max_edges=max_edges
    )

with col_graph:
    with st.container(border=True):
        if not collab_df.empty:
            G = nx.Graph()
            for _, r in collab_df.iterrows():
                u, v = r["author_1"], r["author_2"]
                G.add_edge(u, v, weight=int(r["shared_works_count"]))
                if "country" not in G.nodes[u]:
                    G.nodes[u].update(
                        {
                            "country": r.get("country_1"),
                            "institution": r.get("inst_1") or "Brak danych",
                            "citations": int(r.get("cit_1") or 0),
                            "h_index": int(r.get("h_1") or 0),
                        }
                    )
                if "country" not in G.nodes[v]:
                    G.nodes[v].update(
                        {
                            "country": r.get("country_2"),
                            "institution": r.get("inst_2") or "Brak danych",
                            "citations": int(r.get("cit_2") or 0),
                            "h_index": int(r.get("h_2") or 0),
                        }
                    )

            if layout_algo.startswith("Kołowy"):
                pos = nx.circular_layout(G)
            elif layout_algo.startswith("Warstwowy"):
                pos = nx.shell_layout(G)
            else:
                pos = nx.spring_layout(G, k=spring_k, iterations=50, seed=42)

            tier_specs = [
                {"min": 1, "max": 2, "color": T["edge_weak"], "width": 1.1},
                {"min": 3, "max": 8, "color": T["edge_mid"], "width": 2.0},
                {"min": 9, "max": 999999, "color": T["edge_strong"], "width": 3.4},
            ]
            edge_traces = []
            for spec in tier_specs:
                ex, ey = [], []
                for u, v, data in G.edges(data=True):
                    w = data.get("weight", 1)
                    if spec["min"] <= w <= spec["max"]:
                        x0, y0 = pos[u]
                        x1, y1 = pos[v]
                        ex.extend([x0, x1, None])
                        ey.extend([y0, y1, None])
                if ex:
                    edge_traces.append(
                        go.Scatter(
                            x=ex,
                            y=ey,
                            mode="lines",
                            line=dict(width=spec["width"], color=spec["color"]),
                            hoverinfo="none",
                            showlegend=False,
                        )
                    )

            mid_x, mid_y, mid_text = [], [], []
            for u, v, data in G.edges(data=True):
                x0, y0 = pos[u]
                x1, y1 = pos[v]
                mid_x.append((x0 + x1) / 2.0)
                mid_y.append((y0 + y1) / 2.0)
                mid_text.append(f"<b>{u}</b> ↔ <b>{v}</b><br>Wspólne publikacje: <b>{data['weight']}</b>")

            mid_trace = go.Scatter(
                x=mid_x,
                y=mid_y,
                mode="markers",
                marker=dict(size=7, color="rgba(0,0,0,0)"),
                hoverinfo="text",
                hovertext=mid_text,
                showlegend=False,
            )

            palette = px.colors.qualitative.Safe + px.colors.qualitative.Plotly + px.colors.qualitative.Pastel
            unique_countries = sorted({G.nodes[n].get("country") or "??" for n in G.nodes()})
            c_color_map = {c: palette[i % len(palette)] for i, c in enumerate(unique_countries)}

            node_x, node_y, node_hover, node_labels = [], [], [], []
            node_sizes, node_symbols, node_line_colors, node_line_widths, node_colors = [], [], [], [], []

            for node in G.nodes():
                x, y = pos[node]
                node_x.append(x)
                node_y.append(y)
                deg = G.degree(node)
                c_code = G.nodes[node].get("country") or "??"
                inst = G.nodes[node].get("institution") or "Brak danych"
                cits = G.nodes[node].get("citations", 0)
                h_idx = G.nodes[node].get("h_index", 0)
                is_ego = bool(ego_target_name and node == ego_target_name)

                node_hover.append(
                    f"<b>{node}</b>{' ⭐ [Wybrany badacz]' if is_ego else ''}<br>"
                    f"Kraj: {format_country_label(c_code)}<br>"
                    f"Instytucja: {inst}<br>"
                    f"Cytowania: <b>{fmt_int(cits)}</b> • h-index: <b>{h_idx}</b><br>"
                    f"Połączenia w tym grafie: <b>{deg}</b>"
                )

                if label_mode == "Wszyscy":
                    node_labels.append(node if len(node) <= 18 else node[:16] + "…")
                elif label_mode.startswith("Kluczowe"):
                    node_labels.append(node if (deg >= 3 or is_ego) else "")
                else:
                    node_labels.append("")

                sz = min(34, max(12, int(10 + deg * 2.4)))
                if is_ego:
                    sz = max(sz, 34)
                    node_symbols.append("star")
                    node_line_colors.append(T["highlight_pl"])
                    node_line_widths.append(2.8)
                else:
                    node_symbols.append("circle")
                    node_line_colors.append(T["node_outline"])
                    node_line_widths.append(1.6)
                node_sizes.append(sz)

                if node_color_mode == "Kraj":
                    node_colors.append(c_color_map.get(c_code, "#60A5FA"))
                elif "Liczba połączeń" in node_color_mode:
                    node_colors.append(deg)
                else:
                    node_colors.append(np.log10(max(1, cits)))

            marker_cfg: Dict[str, Any] = dict(
                size=node_sizes,
                symbol=node_symbols,
                color=node_colors,
                line=dict(color=node_line_colors, width=node_line_widths),
            )
            if node_color_mode != "Kraj":
                marker_cfg["colorscale"] = "Viridis" if "Liczba" in node_color_mode else "Blues"
                marker_cfg["colorbar"] = dict(
                    title="Połączenia" if "Liczba" in node_color_mode else "log10(Cyt.)",
                    thickness=12,
                    len=0.55,
                )

            node_trace = go.Scatter(
                x=node_x,
                y=node_y,
                mode="markers+text" if not label_mode.startswith("Brak") else "markers",
                text=node_labels,
                textposition="top center",
                textfont=dict(size=9, color=T["node_label"]),
                hoverinfo="text",
                hovertext=node_hover,
                marker=marker_cfg,
                showlegend=False,
            )

            fig_net = go.Figure(
                data=edge_traces + [mid_trace, node_trace],
                layout=go.Layout(
                    title=f"Podgraf współpracy ({G.number_of_nodes()} badaczy, {G.number_of_edges()} połączeń)",
                    showlegend=False,
                    hovermode="closest",
                    margin=dict(b=10, l=10, r=10, t=38),
                    xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
                    height=520,
                ),
            )
            apply_plotly_theme(fig_net, T)
            st.plotly_chart(fig_net, width="stretch")

            nm1, nm2, nm3, nm4 = st.columns(4)
            nm1.metric("Badacze (węzły)", fmt_int(G.number_of_nodes()))
            nm2.metric("Współprace (krawędzie)", fmt_int(G.number_of_edges()))
            density = (
                (2.0 * G.number_of_edges()) / (G.number_of_nodes() * (G.number_of_nodes() - 1))
                if G.number_of_nodes() > 1
                else 0.0
            )
            nm3.metric("Gęstość sieci", f"{density:.3f}")
            top_hub = max(G.nodes(), key=lambda n: G.degree(n))
            nm4.metric("Główny hub", top_hub[:18], f"{G.degree(top_hub)} połączeń", delta_color="off")
        else:
            st.info("Brak połączeń spełniających wybrane kryteria. Spróbuj obniżyć próg minimalnych wspólnych publikacji.")

if not collab_df.empty:
    with st.expander("Tabela najsilniejszych partnerstw w tym podgrafie", icon=":material/table_rows:"):
        tbl = collab_df.copy()
        tbl["Kraj 1"] = tbl["country_1"].apply(format_country_label)
        tbl["Kraj 2"] = tbl["country_2"].apply(format_country_label)
        st.dataframe(
            tbl[["author_1", "Kraj 1", "author_2", "Kraj 2", "shared_works_count", "cit_1", "cit_2"]].rename(
                columns={
                    "author_1": "Badacz 1",
                    "author_2": "Badacz 2",
                    "shared_works_count": "Wspólne prace",
                    "cit_1": "Cytowania 1",
                    "cit_2": "Cytowania 2",
                }
            ),
            width="stretch",
            hide_index=True,
        )

render_mini_footer(OVERVIEW)
