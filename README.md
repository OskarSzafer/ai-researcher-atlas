# 🧠 AI Researcher Atlas

Lokalny dashboard analityczny (Streamlit + Plotly) do eksploracji bazy badaczy sztucznej inteligencji, przygotowany dla członków studenckiego koła naukowego. Aplikacja działa w trybie **tylko do odczytu** na lokalnym pliku bazy SQLite i obsługuje motyw jasny oraz ciemny.

---

## Zakładki aplikacji

1. **Przegląd bazy** — skala bazy danych (liczba sklasyfikowanych autorów, zakwalifikowani badacze AI, kraje, instytucje, liderzy), rozkład trendów cytowań rok do roku, Top 10 krajów z wyróżnieniem Polski oraz informacje o pochodzeniu danych.
2. **Eksplorator badaczy** — wielokryterialne filtry (dodawane i usuwane karty filtrów: wyszukiwanie po nazwisku/instytucji/OpenAlex ID, zakres cytowań, region/kraj, h-index, instytucja, trend cytowań, wzrost r/r %, liczba publikacji, specjalizacja AI %, tematyka, dystans do pionierów AI, ORCID), sortowanie po 9 metrykach, paginacja, eksport bieżącej strony do CSV oraz szczegółowy profil wybranego badacza (trajektoria kariery, tematy AI, współautorzy).
3. **Mapa i demografia** — interaktywna mapa świata (skala logarytmiczna), rankingi krajów, przegląd wiodących instytucji badawczych (globalnie, w Polsce, w Europie i wybranych krajach) oraz wykres wpływu (`h-index` vs łączne cytowania).
4. **Sieć współpracy** — interaktywny graf współautorstwa w 4 perspektywach: społeczność kraju/regionu, ego-sieć wybranego badacza, globalne jądro AI oraz najsilniejsze duety współpracy.
5. **Metodologia i kryteria AI** — opis reguł kwalifikacji badaczy AI (progi cytowań i publikacji, poddziedziny OpenAlex `1702` i `1707`, dopasowanie słów kluczowych), definicje trendów (`Surging`, `Growing`, `Stable`, `Declining`, `New`), słownik metryk bibliometrycznych oraz porównanie OpenAlex vs Google Scholar.

---

## Wymagania

- **System operacyjny:** Windows 10/11, macOS lub Linux
- **Python:** 3.10 lub nowszy
- **Miejsce na dysku:** ok. **8 GB** wolnego miejsca na plik bazy `researchers_prod.db` (~7 GB) oraz środowisko Pythona
- **Pamięć RAM:** minimum **2 GB** wolnego RAM (zalecane 4+ GB dla komfortowej pracy z grafem i filtrami)

---

## Szybki start

> [!IMPORTANT]
> Token dostępowy `<HF_TOKEN>` do prywatnego datasetu z bazą danych jest udostępniony członkom koła osobno na naszym kanale komunikacji. We wszystkich poleceniach poniżej zastąp `<HF_TOKEN>` otrzymanym tokenem (bez nawiasów ostrych `<>`).

### Windows (PowerShell)

#### 1. Sklonuj repozytorium

```powershell
git clone https://github.com/OskarSzafer/ai-researcher-atlas.git
cd ai-researcher-atlas
```

#### 2. Pobierz plik bazy danych (`researchers_prod.db`)

Uruchom poniższe polecenie w katalogu głównym projektu (`ai-researcher-atlas`), używając **`curl.exe`** (w PowerShellu samo `curl` jest aliasem do `Invoke-WebRequest`, dlatego należy wpisać `curl.exe`):

```powershell
curl.exe -L -C - -H "Authorization: Bearer <HF_TOKEN>" -o researchers_prod.db "https://huggingface.co/datasets/OskarSzafer/ai-researchers-db/resolve/main/researchers_prod.db"
```

Flaga `-C -` umożliwia bezpieczne **wznowienie przerwanego pobierania** — w razie utraty połączenia wystarczy powtórzyć dokładnie to samo polecenie.

#### 3. Uruchom dashboard

**Najprościej (skrypt automatyczny — tworzy `.venv`, instaluje pakiety i startuje aplikację):**

```powershell
.\run.bat
```

*(Możesz też wskazać ścieżkę do bazy w innym folderze: `.\run.bat "D:\dane\researchers_prod.db"`)*

**Alternatywnie — ręcznie (`venv` + `pip` lub `uv`):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Lub z użyciem [`uv`](https://docs.astral.sh/uv/):

```powershell
uv venv .venv
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\streamlit.exe run app.py
```

---

### Linux / macOS

#### 1. Sklonuj repozytorium

```bash
git clone https://github.com/OskarSzafer/ai-researcher-atlas.git
cd ai-researcher-atlas
```

#### 2. Pobierz plik bazy danych (`researchers_prod.db`)

Uruchom poniższe polecenie w katalogu głównym projektu (`ai-researcher-atlas`):

```bash
curl -L -C - -H "Authorization: Bearer <HF_TOKEN>" -o researchers_prod.db "https://huggingface.co/datasets/OskarSzafer/ai-researchers-db/resolve/main/researchers_prod.db"
```

Flaga `-C -` pozwala **wznowić przerwane pobieranie** — po przerwaniu połączenia po prostu uruchom powyższą komendę ponownie w tym samym katalogu.

#### 3. Uruchom dashboard

**Najprościej (skrypt automatyczny — tworzy `.venv`, instaluje pakiety i startuje aplikację):**

```bash
chmod +x run.sh
./run.sh
```

*(Możesz też przekazać ścieżkę do pliku `.db` jako argument: `./run.sh /sciezka/do/researchers_prod.db`)*

**Alternatywnie — ręcznie (`venv` + `pip` lub `uv`):**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Lub z użyciem [`uv`](https://docs.astral.sh/uv/):

```bash
uv venv .venv
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/streamlit run app.py
```

Po uruchomieniu otwórz przeglądarkę pod adresem **`http://localhost:8501`** (jeśli nie otworzy się automatycznie).

---

## Pochodzenie danych i licencje

- **Dane naukowe:** zrzut grafu badaczy AI zbudowany na podstawie otwartego katalogu **[OpenAlex](https://openalex.org)** (dane udostępniane na licencji **CC0 1.0 — domena publiczna**).
- **Bezpieczeństwo pliku bazy:** aplikacja otwiera bazę SQLite w ścisłym trybie tylko do odczytu (`mode=ro`, `PRAGMA query_only = ON`), nie modyfikując pobranego pliku `researchers_prod.db`.
- **Kod aplikacji:** udostępniony na licencji **MIT** (szczegóły w pliku [`LICENSE`](LICENSE)).

---

## Rozwiązywanie problemów (Troubleshooting)

- **Błąd „Nie znaleziono pliku bazy danych SQLite”:**
  Aplikacja szuka pliku bazy automatycznie w następującej kolejności:
  1. ścieżka ze zmiennej środowiskowej `RESEARCHER_DB_PATH`,
  2. `./researchers_prod.db` (katalog główny repozytorium),
  3. `./data/researchers_prod.db`,
  4. `./data/researchers.db` oraz `./researchers.db`.

  Jeśli przechowujesz plik `.db` poza katalogiem projektu (np. na innym dysku), ustaw zmienną `RESEARCHER_DB_PATH` przed uruchomieniem:
  - **Windows PowerShell:**
    ```powershell
    $env:RESEARCHER_DB_PATH = "D:\Dane\researchers_prod.db"
    streamlit run app.py
    ```
  - **Linux / macOS:**
    ```bash
    export RESEARCHER_DB_PATH="/sciezka/do/researchers_prod.db"
    streamlit run app.py
    ```
  Możesz też przekazać ścieżkę bezpośrednio do skryptu uruchomieniowego: `./run.sh /sciezka/do/researchers_prod.db` lub `.\run.bat "D:\Dane\researchers_prod.db"`.

- **Przerwane pobieranie dużego pliku (~7 GB):**
  Ponów dokładnie to samo polecenie `curl` / `curl.exe` z flagą `-C -` w tym samym folderze — `curl` podejmie pobieranie od miejsca, w którym zostało przerwane. Jeśli serwer zwróci błąd przy próbie wznowienia po wygaśnięciu sesji, usuń częściowy plik i uruchom pobieranie od początku.

- **Błąd lub bardzo mały pobrany plik (kilkaset bajtów zamiast ~7 GB):**
  Upewnij się, że token `<HF_TOKEN>` został wklejony poprawnie, nie zawiera dodatkowych spacji ani znaków `<>`, a na Windowsie używasz `curl.exe` (a nie aliasu `curl` z PowerShella).

- **Port `8501` jest już zajęty:**
  Uruchom aplikację na innym porcie:
  ```bash
  streamlit run app.py --server.port 8502
  ```
  Lub z użyciem skryptów pomocniczych:
  - Linux/macOS: `PORT=8502 ./run.sh`
  - Windows PowerShell: `$env:PORT = "8502"; .\run.bat`
