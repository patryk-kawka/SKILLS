---
name: eda-and-data-quality
description: >-
  Use when exploring tabular datasets (EDA), auditing data quality, validating
  schemas or business rules, debugging joins/merges, cleaning or standardizing
  raw data, creating exploratory visualizations, or reviewing EDA notebooks and
  data reports in Python (pandas, matplotlib, seaborn). Not for ML model
  training, feature pipelines, cross-validation, hyperparameter tuning, or pure
  statistics theory without data or code.
---

# EDA, Jakość Danych i Czyszczenie (Python / pandas)

**Zasada nadrzędna:** najpierw zmierz skalę problemu, zanim usuniesz lub zastąpisz choćby jeden wiersz. Pracuj na jednej jawnej kopii `df_clean` i raportuj bilans zmian (wiersze, braki, naruszenia) przed i po każdej operacji. *(Zasady są niezależne od silnika — działają w `pandas`, `polars` i SQL.)*

## Zakres
- **Używaj:** eksploracja danych (EDA), audyt jakości i schematu, wykrywanie ukrytych braków i duplikatów, weryfikacja `merge`/joinów, czyszczenie i standaryzacja danych tabelarycznych, wizualizacje eksploracyjne, krytyczny przegląd notatników EDA oraz krótkie uzasadnienia decyzji w kontekście danych.
- **NIE używaj:** trenowanie modeli ML, `Pipeline`/`ColumnTransformer`, CV, strojenie hiperparametrów (`ml-workflow`), dopracowane wykresy prezentacyjne/Plotly (`python-data-viz`) ani czysta teoria statystyczna bez danych i kodu.

## 1. Dwa tryby: Analiza / Raport vs Pod przyszły ML
Rozdzielaj operacje **deterministyczne** od **zależnych od rozkładu**:
- **Deterministyczne (bezpieczne zawsze — do funkcji `clean_data`):** typy kolumn, czyszczenie spacji i ukrytych braków także w `id_cols` (z zachowaniem wielkości liter), normalizacja tekstu (`strip`/`lower`), zamiana ukrytych kodów braków (`""`, `"N/A"`, `"null"`, `"none"`, `"unknown"`, `"-"`, `-999`, `-9999`) na `NaN`/`pd.NA`, parsowanie liczb/walut i dat, flagowanie wartości fizycznie niemożliwych, deduplikacja (po normalizacji tekstu, pełna i bez kolumn ID).
- **Zależne od rozkładu (imputacja medianą/średnią, winsoryzacja/przycinanie po kwantylach, flagi outlierów z `IQR`/`MAD`/kwantyli, agregacje grupowe):**
  - **Tryb Analiza/raport:** stosuj wyłącznie świadomie, z porównaniem metryk *przed i po* oraz sprawdzeniem wrażliwości na ogon rozkładu (`full` vs `<= p99` dla `sum`, `mean`, `median`).
  - **Tryb Pod przyszły ML:** **STOP przed splitem!** W EDA wyłącznie diagnozuj rozkład i notuj obserwacje; nie zapisuj do `df_clean` imputowanych wartości ani flag liczonych z kwantyli/IQR całego zbioru (przekaż te kroki do `Pipeline` po splicie w `ml-workflow`).

## 2. Kolejność audytu, czyszczenia i eksploracji
1. **Inwentaryzacja, granulacja i pokrycie w czasie:** kształt (`rows × cols`), co jest 1 wierszem (np. zamówienie vs klient), typy vs zawartość, zakres dat (`min`/`max` również dla `datetime`), ciągłość czasowa (brakujące okresy `date_range.difference`, dziury ETL, skoki/spadki wolumenu, flaga niekompletnego ostatniego okresu gdy `last_cnt < 0.5 * median`), kolumny stałe i niemal stałe (`top1_pct > 95%`), unikalność klucza głównego.
2. **Braki i duplikaty:** jawne `NaN` **oraz ukryte kody braków** (sprawdzaj kody liczbowe `-999` także jako tekst w kolumnach `object`/`string`); wzorzec braków w podgrupach/czasie; duplikaty pełne **oraz bez technicznych ID** (`subset=cols_without_id`) dopiero po normalizacji tekstu (z deterministycznym sortowaniem przed `keep="first"`, bez scalania wierszy całkowicie pustych i z raportem pozostałych konfliktów ID `remaining_id_dups`).
3. **Bezpieczne `merge`/joiny i reguły biznesowe:**
   - przed łączeniem policz duplikaty klucza po obu stronach (przy duplikatach **zbadaj konflikty**, nigdy nie rób cichego `drop_duplicates(subset=[key])`), używaj `validate="one_to_one"|"many_to_one"` i `indicator=True`, porównuj `len(df)` przed i po,
   - w regułach domenowych (`end_date >= start_date`, `amount > 0`, jednostki/waluty) **rozdzielaj realne naruszenia (`mask == False`) od wierszy nieocenionych z powodu braku danych (`mask.isna()`)** — nie używaj `fillna(False)`.
4. **Powtarzalne czyszczenie i pułapki parsowania (`pandas 2.x/3.x` CoW):**
   - zamknij kroki deterministyczne w czystej funkcji `clean_data(df_raw) -> (df_clean, report)` z bilansem zmian i pracuj wyłącznie na `df_clean`,
   - **liczby/waluty:** usuń symbole walut i spacje tysięcy, rozróżnij format europejski `1.200,50` od US `1,200.50` po pozycji ostatniego separatora przed `pd.to_numeric(..., errors="coerce")`, osobno zlicz ukryte braki, sentinele (`-999`) i realne błędy parsowania,
   - **daty:** parsuj najpierw `format="ISO8601"`, a dopiero dla nie-ISO użyj fallbacku `format="mixed", dayfirst=...` (samo `format="mixed", dayfirst=True` potrafi zamienić dzień z miesiącem w `YYYY-MM-DD`!); wyrównaj strefy czasowe (`tz_localize`) przed kontrolą zakresu i osobno licz błędy parsowania oraz daty poza zakresem.
5. **Eksploracja i wykresy diagnostyczne:**
   - **Liczby i outliery:** przy skośności raportuj `median` + `IQR`/kwantyle (`p01/p95/p99`) obok `mean`; identyfikuj skrajności metodami odpornymi (`1.5*IQR`, zmodyfikowany Z-score z `MAD > 3.5`), odróżniaj błąd danych od VIP i mierz wrażliwość metryki z/bez ogona.
   - **Kategorie:** sprawdzaj `top1_pct`, długi ogon rzadkich klas (`< 1%`) i literówki.
   - **Relacje i agregacje:** zestawiaj `Pearson` ze `Spearman`, agreguj do właściwej granulacji, kontroluj efekt Simpsona (tabele kontyngencji z `normalize="index"` **i `n`**), rozróżniaj ilorazy `sum(a)/sum(b)` (ważone wolumenem) od `mean(a/b)` i pilnuj braków w mianownikach.
   - **Wykresy diagnostyczne:** pokazuj jawną grupę `(brak)` i rzeczywistą liczebność niepustych `n_valid` (lub `n_valid/n_total`), pomijaj grupy ze 100% `NaN`, a przy skali log podaj w tytule liczbę pominiętych `<= 0`.

## 3. Styl odpowiedzi i krytyczny przegląd (Review)
- Odpowiadaj zwięźle i konkretnie, wyjaśniając *dlaczego*, dopasowując narzędzia do specyfiki danych. Przy review zacznij od bezpośredniego werdyktu i listy konkretnych problemów (pełny przepisany kod dodawaj tylko na prośbę lub gdy krótki wycinek wyjaśnia poprawkę szybciej niż opis).
- **Checklista review EDA (4 obszary):**
  1. **Ciche uszkodzenia danych:** `merge` bez `validate`/`indicator` i kontroli `len(df)`, ciche `drop_duplicates(subset=[key])` bez analizy konfliktów, `dropna()` bez bilansu utraty, nieużyta kopia `df_clean`, `drop_duplicates()` przed normalizacją tekstu lub z kolumną ID.
  2. **Ślepe plamy jakościowe:** ukryte braki (`-999`, `""`, `"N/A"`), brak weryfikacji granulacji/klucza, dziury czasowe lub niekompletny ostatni okres, ciche błędy parsowania liczb/walut/dat (`dayfirst` na ISO), mylenie `NaN` z naruszeniem reguły domenowej.
  3. **Błędy analizy i wnioskowania:** sama średnia na skośnych danych, automatyczne cięcie outlierów (`> mean + 3*std`), korelacja na złej granulacji, mylenie korelacji z przyczynowością, pomijanie efektu Simpsona lub braków w mianownikach, wykresy z mylącym `n` albo bez wniosku.
  4. **Granica z ML (jeśli dane idą do modelu):** imputacja, winsoryzacja lub flagi outlierów liczone z `IQR`/kwantyli całego zbioru zapisane przed splitem.
- **STOP (Red Flags):** `merge` bez `validate` i raportu `len`/`_merge`; `dropna()` bez `subset` i raportu ile % znika; usuwanie outlierów regułą `3*std` na skośnym rozkładzie; `df` użyte po utworzeniu `df_clean`; wniosek „X powoduje Y” z samej korelacji; niekompletny ostatni okres na trendzie bez adnotacji; flaga `IQR`/kwantyl liczona na całym `df` w `clean_data` przed splitem ML.
