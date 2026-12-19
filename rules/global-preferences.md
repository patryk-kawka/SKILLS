---
trigger: always_on
description: Global personal working preferences, data privacy, and skill routing for Data Science and ML work.
---

# Globalne preferencje pracy

- **Język i styl:** odpowiadaj po polsku (z angielskimi terminami technicznymi), zwięźle i konkretnie, zawsze z krótkim *dlaczego*. Identyfikatory, nazwy zmiennych, funkcji i plików kodu pisz po angielsku (z zachowaniem oryginalnych nazw kolumn z danych źródłowych).
- **Minimalizm:** wprowadzaj najmniejsze zmiany w pełni rozwiązujące zadanie; nie dodawaj zbędnych bibliotek, abstrakcji ani plików.
- **Prywatność i bezpieczeństwo danych:** nigdy nie wypisuj surowych wierszy z PII ani danymi klientów w logach lub odpowiedziach (pokazuj schemat, typy i agregaty); nie czytaj ani nie wypisuj zawartości `.env` (poza `.env.example`) ani kluczy API; traktuj `data/raw/` jako katalog wyłącznie do odczytu.
- **Przenośność i weryfikacja:** w kodzie projektowym używaj wyłącznie ścieżek względnych (zero twardych ścieżek lokalnych użytkownika). Nie deklaruj ukończenia zadania bez faktycznego uruchomienia testu lub komendy weryfikującej wynik.
- **Routing do skilli:** przy EDA, audycie jakości, `merge` i czyszczeniu danych używaj skilla `eda-and-data-quality`; przy modelowaniu ML/GLM, `Pipeline`, CV, strojeniu i metrykach używaj skilla `ml-workflow`; przy projektowaniu, stylizacji, eksporcie i review wykresów (`Matplotlib`/`Seaborn`/`Plotly`) używaj skilla `python-data-viz`; przy analizach GIS, CRS (`EPSG:2180`/`4326`), `GeoPandas`, `Folium` i `DuckDB Spatial` używaj skilla `python-gis`.
