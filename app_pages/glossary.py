"""Methodology & AI Criteria page: classification rules, OpenAlex topics and subfields, pioneer graph, and metric definitions."""

import pandas as pd
import streamlit as st

from constants import SEED_INFO, TREND_META, TREND_ORDER
from ui_theme import get_theme_context, get_trend_colors, render_mini_footer

OVERVIEW = st.session_state["_overview"]
_, IS_DARK, T, _ = get_theme_context()

# ==============================================================================
# 1. Reguły kwalifikacji badacza AI (Kto trafia do bazy?)
# ==============================================================================
st.markdown("### :material/biotech: Jak definiujemy i kwalifikujemy badacza AI?")
st.markdown(
    "Baza **AI Researcher Atlas** powstaje w oparciu o zautomatyzowany proces analizy dorobku naukowego z otwartej "
    "bazy danych **OpenAlex**. Aby profil badacza został zakwalifikowany do naszego katalogu, musi pomyślnie przejść "
    "dwuetapową weryfikację bibliometryczną i tematyczną:"
)

c_crit1, c_crit2 = st.columns(2)
with c_crit1:
    with st.container(border=True):
        st.markdown("#### 1. Filtry progowe (Cutoffs)")
        st.markdown(
            """
            Każdy kandydat do bazy musi spełnić minimalne kryteria rozpoznawalności naukowej:
            - **Łączna liczba cytowań:** minimum **50 cytowań** (`cited_by_count ≥ 50`).
            - **Łączna liczba publikacji:** minimum **3 prace** (`works_count ≥ 3`).

            *Autorzy niespełniający tych progów są odrzucani jako `pruned_low_cit` (zbyt niski próg publikacyjny/cytowań).*
            """
        )

with c_crit2:
    with st.container(border=True):
        st.markdown("#### 2. Weryfikacja dorobku w AI")
        st.markdown(
            """
            O zakwalifikowaniu decyduje rzeczywista tematyka publikacji autora w OpenAlex:
            - Dla każdego autora pobierana jest pełna lista sklasyfikowanych tematów badawczych (**Topics**).
            - Praca jest zaliczana do AI, jeśli należy do **poddziedziny AI/CV** lub zawiera **kluczowe frazy AI** (szczegóły poniżej).
            - **Warunek wejścia:** autor musi posiadać co najmniej **1 publikację w obszarze AI** (`ai_works_count ≥ 1`).

            *Autorzy bez żadnej publikacji w AI są odrzucani jako `pruned_non_ai`.*
            """
        )

st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

# Specjalizacja w AI
with st.container(border=True):
    st.markdown("#### :material/psychology: Wskaźnik specjalizacji w AI (AI Focus Ratio)")
    st.markdown(
        "Nie każdy autor w bazie jest wyłącznie naukowcem AI — sztuczna inteligencja jest powszechnie stosowana w medycynie, "
        "fizyce, bioinformatyce czy lingwistyce. Dlatego każdemu profilowi wyliczamy precyzyjny wskaźnik specjalizacji:"
    )
    st.latex(
        r"\text{Specjalizacja w AI (\%)} = \frac{\text{Liczba publikacji autora zaklasyfikowanych do AI}}{\text{Łączna liczba publikacji we wszystkich sklasyfikowanych tematach}} \times 100\%"
    )
    st.markdown(
        """
        - **Wysoka specjalizacja (≥ 70%):** rdzenni badacze AI, uczenia maszynowego, widzenia komputerowego i NLP, których główny nurt pracy koncentruje się wokół rozwoju modeli.
        - **Umiarkowana specjalizacja (30% – 69%):** naukowcy o profilu hybrydowym (np. robotycy, inżynierowie systemowi, specjaliści od przetwarzania sygnałów).
        - **Niska specjalizacja (< 30%):** badacze interdyscyplinarni (np. biolodzy, lekarze, astronomowie), którzy w części swoich badań wykorzystują algorytmy uczenia maszynowego jako narzędzie.
        """
    )

st.markdown("---")

# ==============================================================================
# 2. Wykaz poddziedzin i słów kluczowych OpenAlex
# ==============================================================================
st.markdown("### :material/label: Lista poddziedzin i tematów kwalifikujących do AI")
st.markdown(
    "OpenAlex stosuje wielopoziomową taksonomię opartą na modelach językowych i analizie cytowań, przypisując każdą pracę do "
    "ponad 4 500 szczegółowych tematów (*Topics*). W naszym crawlerze praca zostaje zakwalifikowana jako AI na podstawie dwóch mechanizmów:"
)

t_col1, t_col2 = st.columns(2)
with t_col1:
    with st.container(border=True):
        st.markdown("##### :material/account_balance: Oficjalne poddziedziny OpenAlex (Subfields)")
        st.markdown(
            """
            Każdy temat wchodzący w skład jednej z poniższych dwóch poddziedzin OpenAlex jest **automatycznie i w 100% kwalifikowany jako AI**:
            - **`Subfield 1702` — Artificial Intelligence:**
              - Uczenie maszynowe i głębokie (*Deep Learning, Reinforcement Learning*),
              - Sieci neuronowe i architektury transformatorów (*Transformers, LLMs*),
              - Przetwarzanie języka naturalnego (*Natural Language Processing, Text Mining*),
              - Reprezentacja wiedzy, wnioskowanie i logika rozmyta.
            - **`Subfield 1707` — Computer Vision and Pattern Recognition:**
              - Rozpoznawanie i segmentacja obrazów, detekcja obiektów,
              - Generowanie obrazów (*GANs, Diffusion Models*),
              - Przetwarzanie wideo, analiza ruchu i śledzenie obiektów,
              - Analiza wzorców i biometria.
            """
        )

with t_col2:
    with st.container(border=True):
        st.markdown("##### :material/search: Słowa kluczowe w nazwach tematów (Keyword Matching)")
        st.markdown(
            """
            Część istotnych nurtów AI w OpenAlex bywa przypisana do pokrewnych poddziedzin (np. *Control and Systems Engineering* "
            "lub *Information Systems*). Aby ich nie pominąć, kwalifikujemy każdy temat zawierający w nazwie którekolwiek ze słów kluczowych:
            - **`robot` / `robotics`:** robotyka manipulacyjna, roboty autonomiczne, robot learning.
            - **`autonomous driving` / `autonomous vehicle`:** pojazdy autonomiczne, percepcja i planowanie trajektorii.
            - **`bandit algorithm`:** algorytmy wielorękich bandytów, optymalizacja eksploracji w RL.
            - **`information retrieval`:** neuronowe wyszukiwanie informacji, ranking semantyczny.
            - **`recommender system`:** systemy rekomendacji treści i produktów, filtrowanie kolaboratywne.
            - **`federated learning`:** uczenie federacyjne, rozproszone i chroniące prywatność ML.
            """
        )

# Tabela najczęstszych tematów w bazie
st.markdown("<div style='height:0.35rem;'></div>", unsafe_allow_html=True)
with st.container(border=True):
    st.markdown("##### :material/format_list_bulleted: Czołowe tematy badawcze zidentyfikowane w naszej bazie badaczy AI")
    st.caption("Poniżej zestawiono najliczniej reprezentowane tematy OpenAlex, na podstawie których badacze trafili do katalogu:")

    sample_topics = [
        {"Temat OpenAlex": "Advanced Neural Network Applications", "Obszar": "Deep Learning & Sieci neuronowe", "Poddziedzina": "Computer Vision / AI"},
        {"Temat OpenAlex": "Domain Adaptation and Few-Shot Learning", "Obszar": "Adaptacja domenowa & Uczenie z małą liczbą próbek", "Poddziedzina": "Computer Vision / AI"},
        {"Temat OpenAlex": "Neural Networks and Applications", "Obszar": "Architektury sieci neuronowych i zastosowania", "Poddziedzina": "Artificial Intelligence"},
        {"Temat OpenAlex": "Topic Modeling and Text Mining", "Obszar": "Modelowanie tematyczne & Przetwarzanie tekstu", "Poddziedzina": "Information Retrieval / NLP"},
        {"Temat OpenAlex": "Reinforcement Learning in Robotics", "Obszar": "Uczenie przez wzmacnianie w sterowaniu robotów", "Poddziedzina": "Robotics & Control"},
        {"Temat OpenAlex": "Natural Language Processing Techniques", "Obszar": "Metody i modele NLP / LLM", "Poddziedzina": "Artificial Intelligence"},
        {"Temat OpenAlex": "Generative Adversarial Networks and Image Synthesis", "Obszar": "Modele generatywne i synteza obrazu", "Poddziedzina": "Computer Vision"},
        {"Temat OpenAlex": "Stochastic Gradient Optimization Techniques", "Obszar": "Optymalizacja stochastyczna w uczeniu maszynowym", "Poddziedzina": "Artificial Intelligence"},
        {"Temat OpenAlex": "Multimodal Machine Learning Applications", "Obszar": "Uczenie multimodalne (wizja + język + dźwięk)", "Poddziedzina": "Computer Vision / AI"},
        {"Temat OpenAlex": "Adversarial Robustness in Machine Learning", "Obszar": "Odporność modeli na ataki adwersarialne", "Poddziedzina": "Artificial Intelligence"},
        {"Temat OpenAlex": "Speech Recognition and Synthesis", "Obszar": "Rozpoznawanie i synteza mowy", "Poddziedzina": "Signal Processing / AI"},
        {"Temat OpenAlex": "Federated Learning and Privacy-Preserving ML", "Obszar": "Uczenie federacyjne i ochrona prywatności", "Poddziedzina": "Distributed ML"},
    ]
    st.dataframe(pd.DataFrame(sample_topics), width="stretch", hide_index=True)

st.markdown("---")

# ==============================================================================
# 3. Graf powiązań i Pionierzy AI
# ==============================================================================
st.markdown("### :material/hub: Graf powiązań i dystans do pionierów AI")
st.markdown(
    "Dystans do pioniera AI (**Hops**) określa najkrótszą ścieżkę w grafie współautorstwa dzielącą danego badacza od "
    "jednego z 11 wybitnych naukowców stanowiących punkty odniesienia (Seeds) naszego crawlera:"
)

p_col1, p_col2 = st.columns([7, 5])
with p_col1:
    with st.container(border=True):
        st.markdown("##### :material/groups: 11 Pionierów AI (Punkty odniesienia grafu)")
        pioneers_data = [
            {"Pionier": info["name"], "Obszar i specjalizacja": info["area"]}
            for info in SEED_INFO.values()
        ]
        st.dataframe(pd.DataFrame(pioneers_data), width="stretch", hide_index=True, height=280)

with p_col2:
    with st.container(border=True):
        st.markdown("##### :material/timeline: Co oznacza liczba przeskoków (Hops)?")
        st.markdown(
            """
            - **0 przeskoków:** bezpośrednio sam pionier AI.
            - **1 przeskok:** bezpośredni współautor pioniera (wspólna recenzowana publikacja).
            - **2 przeskoki:** współautor bezpośredniego współpracownika pioniera.
            - **3+ przeskoki:** dalsze środowisko naukowe w globalnej sieci AI.

            *Graf przeszukiwany jest algorytmem Breadth-First Search (BFS), gwarantując znalezienie najkrótszej możliwej ścieżki.*
            """
        )

st.markdown("---")

# ==============================================================================
# 4. Trendy cytowań i metryki bibliometryczne
# ==============================================================================
st.markdown(f"### :material/trending_up: Trendy dynamiki cytowań (`{OVERVIEW['recent_year']}` vs `{OVERVIEW['prior_year']}`)")
st.markdown(
    f"Trend cytowań mierzy roczną dynamikę rozpoznawalności badacza, porównując cytowania zdobyte w ostatnim pełnym roku kalendarzowym "
    f"(**{OVERVIEW['recent_year']}**) do roku go poprzedzającego (**{OVERVIEW['prior_year']}**):"
)
st.latex(
    rf"\text{{Wzrost cytowań r/r (\%)}} = \frac{{\text{{Cytowania}}_{{{OVERVIEW['recent_year']}}} - \text{{Cytowania}}_{{{OVERVIEW['prior_year']}}}}}{{\text{{Cytowania}}_{{{OVERVIEW['prior_year']}}}}} \times 100\%"
)
st.caption(
    "Uwaga: Nie uwzględniamy bieżącego, niepełnego roku kalendarzowego w wyliczaniu trendu, aby zapobiec sztucznym spadkom wynikającym z niekompletnych danych."
)

for key in TREND_ORDER:
    m = TREND_META[key]
    fg, bg, brd = get_trend_colors(key, IS_DARK)
    st.markdown(
        f"""
        <div class="trend-card" style="background:{bg}; border-color:{brd};">
            <div class="trend-card-header">
                <span class="trend-card-title" style="color:{fg};">{m['label']}</span>
                <span class="trend-card-rule" style="color:{fg};">{m['threshold']}</span>
            </div>
            <p class="trend-card-desc">{m['description']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("<div style='height:0.8rem;'></div>", unsafe_allow_html=True)

# Definicje metryk bibliometrycznych
with st.container(border=True):
    st.markdown("#### :material/menu_book: Słownik podstawowych wskaźników bibliometrycznych")
    st.markdown(
        """
        - **Łączne cytowania (Total Citations):** suma wszystkich cytowań publikacji badacza zarejestrowanych w OpenAlex w całej karierze.
        - **h-index:** autor posiada indeks *h*, jeśli ma co najmniej *h* prac, z których każda była cytowana co najmniej *h* razy (np. `h-index = 30` oznacza minimum 30 prac z co najmniej 30 cytowaniami). Łączy produktywność i realny rezonans prac.
        - **i10-index:** liczba publikacji badacza, które zdobyły co najmniej 10 cytowań (standard stosowany powszechnie m.in. w Google Scholar).
        - **Średnia cytowalność 2-letnia (2-yr Mean Citedness):** średnia liczba cytowań przypadająca na prace badacza opublikowane w ciągu ostatnich 2 lat — odzwierciedla aktualną siłę najnowszych publikacji, niezależnie od dorobku sprzed dekad.
        """
    )

st.markdown("---")

# ==============================================================================
# 5. OpenAlex a Google Scholar — skąd biorą się różnice?
# ==============================================================================
st.markdown("### :material/balance: OpenAlex a Google Scholar — skąd biorą się różnice?")
st.markdown(
    "Jeśli sprawdzisz konkretnego naukowca w Google Scholar, zauważysz, że wartości cytowań i `h-index` mogą się różnić od tych w naszej bazie. "
    "Wynika to z odmiennych założeń technologicznych i licencyjnych obu platform:"
)
comp_df = pd.DataFrame(
    [
        {
            "Aspekt": "Zakres indeksowanych źródeł",
            "Ta baza (OpenAlex)": "Głównie recenzowane czasopisma, prestiżowe konferencje, repozytoria preprintów (Crossref, arXiv, PubMed, ORCID, ROR).",
            "Google Scholar": "Wszystko powyżej + szara literatura (prezentacje ze slajdami, raporty techniczne, prace dyplomowe, konspekty wykładów).",
        },
        {
            "Aspekt": "Łączenie i kuratorowanie profili",
            "Ta baza (OpenAlex)": "W pełni automatyczne rozróżnianie autorów oparte na grafie powiązań, ORCID i afiliacjach — u bardzo popularnych nazwisk profil bywa niekiedy podzielony.",
            "Google Scholar": "Ręcznie potwierdzane i łączone przez samych badaczy (bardzo wysoka dokładność dla aktywnych profili, brak profilu dla autorów, którzy go nie założyli).",
        },
        {
            "Aspekt": "Różnica w liczbie cytowań",
            "Ta baza (OpenAlex)": "Zazwyczaj o ok. 10–30% niższe liczby cytowań i nieco niższy h-index niż w Google Scholar (brak szarej literatury).",
            "Google Scholar": "Zazwyczaj wyższe liczby cytowań ze względu na szerszy indeks nieformalnych źródeł.",
        },
        {
            "Aspekt": "Aktualność i licencja",
            "Ta baza (OpenAlex)": f"Statyczna zsynchronizowana migawka (stan na {OVERVIEW['snapshot_date_str']}); w pełni otwarta licencja CC0 (Public Domain).",
            "Google Scholar": "Indeksowanie ciągłe; dane zamknięte, brak oficjalnego otwartego API do celów badawczych.",
        },
    ]
)
st.dataframe(comp_df, width="stretch", hide_index=True)

render_mini_footer(OVERVIEW)
