# AGENTS.md — Kontrakt projektu

> Skopiuj ten plik do katalogu głównego projektu i wypełnij pola `[UZUPEŁNIJ]` (niepotrzebne sekcje usuń).

## 1. Kontekst projektu
- **Cel biznesowy:** [UZUPEŁNIJ: jaki problem rozwiązujemy i dla kogo]
- **Typ zadania:** [UZUPEŁNIJ: raport / analiza ad-hoc / klasyfikacja / regresja / GLM / szeregi czasowe]
- **Główna metryka i definicja sukcesu:** [UZUPEŁNIJ: np. PR-AUC vs baseline, MAE, kluczowy KPI]

## 2. Struktura katalogów i własność plików
- `data/raw/` — **wyłącznie do odczytu** (nigdy nie nadpisuj ani nie usuwaj surowych plików).
- `data/processed/` — wyniki deterministycznego czyszczenia (`df_clean`) i artefakty pośrednie.
- `notebooks/` — eksploracja, audyt i prototypy (utrzymuj czystą kolejność uruchamiania od góry do dołu).
- `src/` — wielorazowe funkcje, potoki i moduły przeniesione z notatników.
- `tests/` — testy logiki czyszczenia, reguł danych i potoków.

## 3. Środowisko i komendy
- **Środowisko Python:** [UZUPEŁNIJ: np. `.venv\Scripts\activate` / `uv run`]
- **Testy:** [UZUPEŁNIJ: np. `pytest -q`]
- **Lint / format:** [UZUPEŁNIJ: np. `ruff check .`]
- **Gałąź główna:** [UZUPEŁNIJ: `main`]

## 4. Kontrakt danych, bezpieczeństwo i powtarzalność
- **Granulacja i klucze:** [UZUPEŁNIJ: co jest 1 wierszem, klucz główny, kolumna grupowa `client_id` / czasowa `event_date`]
- **Znane pułapki danych:** [UZUPEŁNIJ: ukryte braki typu `-999`/`""`, strefy czasowe, ograniczenia źródeł]
- **Prywatność (PII) i sekrety:** nigdy nie wypisuj surowych wierszy zawierających dane klientów/PII w terminalu, logach ani plikach Markdown (pokazuj wyłącznie schemat, typy, braki i agregaty); nie czytaj ani nie wypisuj `.env` ani kluczy API; nie commituj plików danych (`.csv`, `.parquet`, `.xlsx`, `.pkl`, `.joblib`) ani `.env`.
- **Powtarzalność:** używaj wyłącznie ścieżek względnych względem katalogu głównego projektu (zero ścieżek typu `C:\Users\...` lub `/home/...`) oraz jawnego `random_state` / seeda.

## 5. Workflow i styl pracy
- **Podział etapów:** dla EDA, audytu jakości, debugowania `merge` i czyszczenia deterministycznego stosuj skill `eda-and-data-quality`; dla podziałów danych, `Pipeline`/`ColumnTransformer`, CV, strojenia i metryk stosuj skill `ml-workflow`; dla projektowania, stylizacji, eksportu i review wykresów (`Matplotlib`/`Seaborn`/`Plotly`) stosuj skill `python-data-viz`; dla analiz GIS (`GeoPandas`, `Folium`, `DuckDB Spatial`, `EPSG:2180`/`4326`) stosuj skill `python-gis`.
- **Granica anty-leakage:** przy zadaniach ML nie wykonuj imputacji, skalowania ani przycinania outlierów po kwantylach przed splitem; holdout pozostaje zamrożony do końcowej oceny.
- **Styl i weryfikacja:** odpowiadaj zwięźle po polsku (z krótkim *dlaczego*), nazwy w kodzie pisz po angielsku, utrzymuj minimalizm bez zbędnych bibliotek i zawsze uruchom kod lub test przed zadeklarowaniem ukończenia zadania.
