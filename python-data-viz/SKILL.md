---
name: python-data-viz
description: >-
  Use when designing, building, styling, exporting, or reviewing data
  visualizations, multi-panel figures, ML evaluation plots, or interactive
  charts in Python using Matplotlib, Seaborn, or Plotly (chart selection,
  visual hierarchy, annotations, colorblind-safe palettes, slide/report PNG,
  SVG, or HTML output). Not for raw data cleaning/auditing, ML pipeline
  training, or pure theory without charts or plotting code.
---

# Wizualizacja Danych w Pythonie (Matplotlib / Seaborn / Plotly)

**Zasada nadrzędna:** jeden wykres odpowiada na jedno pytanie. Najpierw uczciwość skali i liczebność próby (`n`), potem hierarchia wizualna (szary kontekst + 1–2 akcenty i tytuł z wnioskiem), na końcu czystość eksportu.

## Zakres
- **Używaj:** dobór typu wykresu, stylizacja, adnotacje, panele wielowykresowe, wykresy ewaluacji modeli ML, wykresy interaktywne (`Plotly`), eksport PNG/SVG/PDF/HTML oraz krytyczny review wykresów i kodu wizualizacji.
- **NIE używaj:** audyt jakości i czyszczenie surowych danych (`eda-and-data-quality`), trenowanie i walidacja modeli ML (`ml-workflow`) ani czysta teoria bez wykresów lub kodu wizualizacji.

## 1. Dobór biblioteki, trybu i standardów kodu
- **Brak domyślnego zapisu do plików:** nie wywołuj `savefig(...)` ani `write_html(...)` domyślnie — wyświetlaj/zwracaj figurę (`fig, ax` / `plt.show()` lub `fig.show()`) bezpośrednio w notatniku. Zapisuj wykres na dysk (PNG/SVG/PDF/HTML) **wyłącznie wtedy, gdy użytkownik wyraźnie poprosi o eksport do pliku**.
- **`Matplotlib` / `Seaborn` (statyczne):** slajdy, raporty, PDF, PNG lub wektorowe SVG. Zawsze używaj obiektowego API (`fig, ax`), `layout="constrained"` i kontekstowego stylu (`with plt.rc_context(...)`) zamiast globalnej mutacji `rcParams`. Wyrównuj tytuł i podtytuł idealnie do tej samej lewej krawędzi. Gdy użytkownik prosi o eksport: `fig.savefig(..., dpi=300, bbox_inches="tight", facecolor="white")` i dopiero wtedy `plt.close(fig)`.
- **`Plotly` (interaktywne):** eksploracja i interaktywne raporty z `template="plotly_white"`, dopracowanym `hovertemplate` (zawsze z `<extra></extra>`, jednostkami i `n`) oraz `hovermode="x unified"` + `xaxis_hoverformat="%Y-%m"` dla danych miesięcznych. Poziomą legendę umieszczaj **pod osią X** (`y=-0.18`), żeby nie kolidowała z tytułem ani adnotacjami u góry. Dla > 10 tys. punktów stosuj `go.Scattergl` (WebGL) lub agregację; przy jawnym eksporcie HTML domyślnie `include_plotlyjs="cdn"` (a `True` tylko przy wymogu pełnego offline). Przy `px.line(..., facet_col=...)` czyść prefiksy z tytułów paneli (`for_each_annotation(... split("=")[-1])`).
- **Tryb Analityczny / ML:** czytelne osie z jednostkami, `n`, niepewność i linie referencyjne — np. 2-panelowa ewaluacja OOF: krzywa PR z poziomą linią baseline (`pos_rate`) + krzywa kalibracji (`n_bins=10, strategy="quantile"`) z przekątną `[0,1]` i lekkim zapasem granic (`-0.02..1.03`), żeby nie przycinać markerów.
- **Tryb Prezentacyjny (*Storytelling with Data*):** tytuł = wniosek (*action title*), podtytuł = kontekst/okres/`n`, usunięta górna i prawa ramka, dyskretna siatka pod danymi (`set_axisbelow(True)`), szary kontekst + 1–2 kolory akcentu, bezpośrednie etykiety zamiast odległej legendy.

## 2. Dobór typu wykresu, uczciwość skali i Visual QA
- **Kategorie:** poziomy bar chart posortowany malejąco z bezpośrednimi etykietami wartości i `n` (dla wartości +/- kotwicz oś w `0` przez `axvline(0)` i dopasuj stronę oraz kolor etykiet do znaku); gdy oś musi być zawężona — dot/lollipop plot zamiast ucinania słupków.
- **Czas:** line chart (lub slope chart dla 2 punktów). **Niekompletny ostatni okres** oznacz odcinkiem przerywanym + pustym markerem i adnotacją (w Plotly: 3 trace'y spięte przez `legendgroup`, łącznik z `hoverinfo="skip"` bez duplikacji tooltipu, `add_vline(x=last_dt.isoformat())`).
- **Rozkład / relacja / macierze / wiele grup:**
  - histogram+KDE/boxplot/ECDF (przy skali log podaj w tytule liczbę pominiętych `<= 0`; na `matplotlib 3.11+` dla boxplotu preferuj czyste `ax.boxplot(..., tick_labels=...)`),
  - macierze korelacji w `Seaborn`: dolny trójkąt (`np.triu(..., k=1)`), `cmap="RdBu_r"`, `center=0`, `vmin=-1, vmax=1`, `annot=True, fmt=".2f"`,
  - scatter z `alpha`/hexbin przy nakładaniu punktów; dla > 4–5 serii użyj **small multiples ze wspólną osią Y** i szarym kontekstem tła zamiast „spaghetti” (na osi dat używaj `mdates.AutoDateLocator(maxticks=4)` + `ConciseDateFormatter`, nie `MaxNLocator`, i włączaj etykiety X na każdym dolnym widocznym panelu).
- **Udział w całości:** posortowany bar chart lub 100% stacked bar (max 3–4 kategorie). Unikaj pie/donut chartów; **zero 3D**.
- **Uczciwość skali i palety:**
  - Wykres słupkowy **zawsze zaczyna się od 0**; unikaj podwójnej osi Y (`twinx()`) — zastąp dwoma panelami jeden pod drugim ze wspólną osią X lub scatter plotem.
  - Palety bezpieczne dla daltonistów: kategoryczna **Okabe-Ito** (`#0072B2`, `#D55E00`, `#009E73`, `#CC79A7`, `#E69F00`) + szary kontekst (`#C5CBD3` / `#4A5568`), ciągła `viridis`/`cividis`, rozbieżna `RdBu_r` z centrum w `0` (`center=0` / `TwoSlopeNorm`). Nigdy `rainbow` ani `jet`.
- **Weryfikacja wizualna (Visual QA — przy eksporcie do PNG):** wyłącznie gdy użytkownik poprosił o zapis wykresu statycznego do pliku PNG, po zapisaniu **obejrzyj wyrenderowany obraz narzędziem `read_file`** przed oddaniem — sprawdź ucięte marginesy, nachodzące etykiety/daty/legendę, czytelność fontów i zgodność tytułu-wniosku z wykresem.

## 3. Styl odpowiedzi i krytyczny przegląd wykresów (Review)
- Odpowiadaj zwięźle i konkretnie, wyjaśniając *dlaczego*. Przy review zacznij od bezpośredniego werdyktu i listy konkretnych problemów (pełny przepisany kod dodawaj tylko na prośbę lub gdy krótki wycinek wyjaśnia poprawkę szybciej niż opis).
- **Checklista review (4 obszary):**
  1. **Forma i czytelność:** linia na dyskretnych kategoriach, nieposortowane słupki, spaghetti > 5 serii, overplotting, pie/3D, brak bezpośrednich etykiet tam gdzie legenda przeszkadza.
  2. **Uczciwość skali i statystyki:** obcięta oś Y na bar charcie, podwójna oś Y (`twinx()`), brak liczebności `n` i jednostek, ukryte `NaN` lub `<= 0` przy log-skali, różne skale w facetach, nieoznaczony niekompletny ostatni okres.
  3. **Hierarchia i dostępność:** paleta `rainbow`/`jet` lub kolory nieodróżnialne przy daltonizmie, nijaki tytuł bez wniosku, kolizje tytułu/legendy/adnotacji/dat.
  4. **Kod i eksport:** globalne `plt.*` / mutacja `rcParams` zamiast `fig, ax`, zapis bez `dpi=300` i `bbox_inches="tight"`, brak `read_file` na wyrenderowanym PNG, surowy tooltip Plotly bez `<extra></extra>`, ciężki SVG przy > 10 tys. punktów.
- **STOP (Red Flags):** `ylim` nie od 0 na `bar`/`barh`; `twinx()` dla dwóch różnych metryk; `plt.plot` łączący dyskretne kategorie; paleta `rainbow`/`jet`; domyślne `savefig()`/`write_html()` bez prośby użytkownika; przy jawnym eksporcie `savefig()` bez `dpi=300` i `bbox_inches="tight"` lub oddanie PNG bez obejrzenia przez `read_file`; ciągła linia do niekompletnego ostatniego miesiąca.
