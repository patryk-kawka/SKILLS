---
name: ml-workflow
description: >-
  Use when designing, training, validating, tuning, or reviewing Python ML
  workflows with scikit-learn, XGBoost, LightGBM, CatBoost, Optuna, or
  statsmodels (GLM): train/test/holdout splits, Pipeline and ColumnTransformer,
  feature engineering and selection, cross-validation or custom CV wrappers,
  Nested CV, metric selection, or critical review of ML code and notebooks.
  Not for EDA (exploratory data analysis) or pure statistics theory without
  project or code context.
---

# ML Workflow (Python / scikit-learn / statsmodels)

**Zasada nadrzędna:** żaden parametr uczony z danych nie może zobaczyć holdoutu ani foldu walidacyjnego przed ewaluacją. Każdy model porównuj z prostym baseline'em i oceniaj metryką dopasowaną do celu oraz struktury danych.

## Zakres
- **Używaj:** projektowanie, trenowanie, walidacja, strojenie i review workflow ML (`scikit-learn`, `XGBoost`/`LightGBM`/`CatBoost`, `Optuna`, `statsmodels` GLM) oraz krótkie uzasadnienia decyzji i pojęć w kontekście projektu/notatnika.
- **NIE używaj:** etap EDA (użyj `eda-and-data-quality`) ani czysta teoria statystyczna bez kodu lub kontekstu projektowego.

## 1. Kolejność prac i brak wycieku danych
1. **Czyszczenie czysto strukturalne (bez statystyk z danych):** wielkość liter/spacje, typy, **deduplikacja również bez kolumn ID** (`subset=cols_without_id`), a potem praca wyłącznie na **jednej** kopii (`df_clean`).
2. **Zamrożenie holdoutu:** podział zgodny ze strukturą danych przed jakimkolwiek `fit`. Jeśli holdout był wcześniej oglądany lub testowany — jawnie oznacz obciążenie i nie raportuj go jako bezstronnej oceny końcowej.
3. **Wszystko uczące się parametrów zamykaj w `Pipeline`/`ColumnTransformer`** dopasowywanym wyłącznie na `train` / w foldzie (`SimpleImputer`, skalery, `OneHotEncoder`/`OrdinalEncoder`, kodowanie wysokiej kardynalności, PCA, selekcja cech, balansowanie klas).
4. **Kolejność w potoku:**
   1. **Imputacja** — braki niosące sygnał zachowaj jako `add_indicator=True` lub kategorię `"MISSING"`. Gdy kolejny krok FE działa na nazwach kolumn, użyj `ColumnTransformer(..., verbose_feature_names_out=False).set_output(transform="pandas")`.
   2. **Feature engineering** — proporcje, interakcje, cechy czasowe/grupowe bez przecieku; pilnuj współliniowości (modele liniowe/GLM), sensowności binningu oraz tego, by `remainder="drop"` nie wyciął nowo utworzonych cech przed skalowaniem.
   3. **Kodowanie kategorii** — dobór kodowania wysokiej kardynalności traktuj jako **eksperyment w pipeline'ie w CV** (np. `TargetEncoder(cv=StratifiedKFold(...))` vs `OneHotEncoder(min_frequency=...)` / `OrdinalEncoder`), nie doklejkę po wyborze modelu.
   4. **Skalowanie** — tylko gdy wymaga tego rodzina modelu (pomiń wskaźniki braków).
   5. **Selekcja cech na końcu** (`SelectFromModel`, `RFE`/`RFECV`, L1 — uwaga: w `sklearn >= 1.8` używaj `l1_ratio=1`, w `1.4–1.7` `penalty="l1"`) porównywana w CV z `"passthrough"`, oceniając kompromis: liczba cech vs wynik vs złożoność.

## 2. Walidacja krzyżowa, wrappery i strojenie
- **Splitter wg struktury:** `KFold(shuffle=True)` (regresja i.i.d.) | `StratifiedKFold(shuffle=True)` (klasyfikacja, szczególnie niezbalansowana/wieloklasowa) | `GroupKFold`/`StratifiedGroupKFold` (powtarzające się grupy; ID grupy usuń z `X`) | `TimeSeriesSplit(gap=h)` / podział chronologiczny (szeregi czasowe, lagi wyłącznie z `shift >= 1`).
- **Własne wrappery CV:** domyślnie bazuj na kanonicznym [references/cv_template.py](references/cv_template.py) (`cv_test_template` + `summarize_cv_results`; obsługuje `pr_auc`, `shuffle=False`, `pred_mode="label"` dla metryk etykietowych). Zawsze stosuj fabrykę pipeline'u w pętli, niekolizyjne `X_cv_train`/`y_cv_train`/`X_cv_val`/`y_cv_val`, wyniki **train + val** (luka), odtwarzanie OOF z oryginalnymi indeksami (`pd.Series(..., index=...).reindex(...)`) oraz raport średniej + rozrzutu (`std`, `min`, `max`) i stabilności na kilku `random_state`.
- **Strojenie i Nested CV:** składnia `krok__parametr`, kontrola kosztu (`RandomizedSearchCV` / `Optuna`). Gdy ten sam zbiór służyłby do strojenia i końcowej oceny — stosuj **Nested CV** (zewnętrzna pętla ocenia, wewnętrzna stroi; dla `Optuna` uruchamiaj osobne `create_study()` wewnątrz każdego zewnętrznego foldu ze stałym budżetem `n_trials`/`timeout`). Nie raportuj `gs.best_score_` jako bezstronnego wyniku końcowego.

## 3. Wymagania modeli, baseline i metryki
- **Liniowe z regularyzacją, SVM, k-NN, NN:** skalowanie obowiązkowe, kontrola kodowania i współliniowości.
- **Drzewa, RF, boosting (`XGBoost`, `LightGBM`, `CatBoost`, `HistGradientBoosting`):** skalowanie numerycznych zbędne; natywną obsługę kategorii i `NaN` porównuj w CV z alternatywnym kodowaniem. Przy `early_stopping` (`eval_set`) **wydzielaj zbiór zatrzymujący wyłącznie z `X_cv_train`**, nigdy nie podawaj `X_cv_val` ani holdoutu.
- **Modele statystyczne / GLM (`statsmodels`):** ta sama zasada anty-leakage (`ColumnTransformer(...).set_output(transform="pandas")` z `OneHotEncoder(drop="first", handle_unknown="ignore")` uczony wyłącznie na `train`, `sm.add_constant(..., has_constant="add")`); świadomy dobór `family`/`link` (`Binomial/Logit`, `Poisson/Log` lub `NegativeBinomial` przy nadmiernej dyspersji `pearson_chi2/df_resid >> 1`, `Gamma/Log`, `Tweedie`), `offset`/`exposure`, kontrola VIF (`> 5–10`) i ocena out-of-sample obok `AIC`/`BIC`.
- **Baseline i metryki:** zawsze porównuj do prostego baseline'u (`Dummy*` / prosty model / naiwny benchmark czasowy). Niezbalansowanie -> ostrożność wobec `Accuracy`, preferuj `PR-AUC`, a próg pod koszty `FP vs FN` dobieraj wyłącznie na OOF (`class_weight="balanced"` i SMOTE zniekształcają surowe prawdopodobieństwa — pod `log_loss`/Briera/koszty porównaj model bez ważenia lub użyj `CalibratedClassifierCV` na `train`). Wieloklasowość -> `macro` vs `weighted` + `log_loss`; regresja -> wpływ outlierów na `RMSE` vs `MAE`, ujemne `R²`.

## 4. Styl odpowiedzi i krytyczny przegląd (Review)
- Odpowiadaj zwięźle i konkretnie, wyjaśniając *dlaczego*, bez sztywnych schematów wbrew specyfice danych; krótkie wyjaśnienia pojęć podawaj w kontekście projektu. Przy review zacznij od bezpośredniego werdyktu i listy błędów (pełny przepisany kod tylko na prośbę lub gdy krótszy niż opis).
- **Checklista review (4 obszary):**
  1. **Wycieki:** `fit` przed splitem, zły podział dla grup/czasu, `eval_set` na `X_cv_val`, próg/strojenie na teście, brak Nested CV przy `best_score_`.
  2. **Spójność:** nieużyta kopia `df_clean`, duplikaty ukryte za ID, nadpisane `X_train` w CV, rozjazd kod vs opisy.
  3. **Rzetelność oceny:** brak baseline'u, brak rozrzutu (`std`/`min`/`max`) i luki `train–val`, skażony holdout bez zastrzeżenia, optymistyczne wnioski (`Accuracy` przy nierównych klasach).
  4. **Przejrzystość decyzji:** skalowanie niezgodne z modelem, bezrefleksyjny binning, arbitralne progi/enkodery nieporównane w CV.
- **STOP (Red Flags):** `fit_transform`/`get_dummies` przed splitem; `drop_duplicates()` bez wykluczenia ID; raportowanie `gs.best_score_` jako wyniku końcowego; oglądany holdout bez zastrzeżenia; brak baseline'u; sama średnia CV bez luki `train–val`, rozrzutu i kontroli `random_state`.
