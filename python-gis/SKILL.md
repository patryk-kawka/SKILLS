---
name: python-gis
description: >-
  Use when working with geospatial vector data, maps, or spatial analysis in
  Python using GeoPandas, Shapely, PyProj, Folium, or DuckDB Spatial: CRS
  transformations (Poland EPSG:2180 / EPSG:4326), geometry validation, spatial
  joins (sjoin, sjoin_nearest), buffers, overlays, GeoParquet/GeoPackage I/O,
  interactive Folium maps, or reviewing GIS code and notebooks. Not for
  non-spatial tabular EDA, standard charts, or ML model pipelines.
---

# Analizy GIS w Pythonie (GeoPandas / Folium / DuckDB Spatial — Polska)

**Zasada nadrzędna:** najpierw zweryfikuj `crs`, `total_bounds` i poprawność geometrii, zanim uruchomisz jakikolwiek `sjoin`, bufor czy obliczenie powierzchni. Wszystkie metryki w Polsce licz wyłącznie w **`EPSG:2180` (PUWG 1992, metry)**, a do wymiany i `Folium` używaj **`EPSG:4326` (WGS84)**.

## Zakres
- **Używaj:** operacje wektorowe (`GeoPandas`, `Shapely`, `PyProj`), analiza dużych zbiorów przestrzennych w `DuckDB Spatial` (GeoParquet), walidacja/naprawa geometrii, interaktywne mapy w `Folium` oraz krytyczny review kodu i notatników GIS.
- **NIE używaj:** nieprzestrzenne/zwykłe EDA bez geometrii (`eda-and-data-quality`), standardowe wykresy `Matplotlib`/`Seaborn`/`Plotly` (`python-data-viz`) ani trenowanie/CV modeli ML (`ml-workflow`).

## 1. CRS dla Polski i pułapki osi
- **Obowiązkowy sanity check po wczytaniu (`gdf.crs`, `total_bounds` i udział rekordów poza Polską):**
  - Polska w `EPSG:4326`: `X (lon) ∈ [14.0, 24.2]`, `Y (lat) ∈ [49.0, 54.9]`.
  - Polska w `EPSG:2180`: `X (E) ∈ [140 000, 880 000]`, `Y (N) ∈ [120 000, 810 000]`.
  - Odwrócone zakresy wykrywają zamienione `lat`/`lon` (np. 52°E, 19°N to Ocean Indyjski). Zamiast twardego `assert` na samym `total_bounds` (jeden rekord `(0, 0)` rozbija cały zakres), policz udział obiektów poza bbox Polski.
- **Żelazna reguła metryk:** `.area`, `.length`, `.buffer(r)`, `.distance()`, `sjoin_nearest(max_distance=...)` i centroidy licz **wyłącznie w `EPSG:2180`**. **Nigdy** w `EPSG:4326` (stopnie!) ani w `EPSG:3857` (Web Mercator przy 52°N zawyża powierzchnie w Polsce **~2,6×** / o ~160% z powodu $1/\cos^2\varphi$).
- **`set_crs()` vs `to_crs()`:** `set_crs` tylko przypisuje brakującą etykietę (nie przelicza współrzędnych!); do konwersji układu zawsze używaj `to_crs("EPSG:2180")` / `to_crs("EPSG:4326")`.
- **Kolejność współrzędnych:** `GeoPandas`/`Shapely`/`DuckDB` oczekują `(lon, lat)` (`gpd.points_from_xy(df["lon"], df["lat"], crs="EPSG:4326")`, `ST_Point(lon, lat)`), natomiast **`Folium` oczekuje `[lat, lon]`**.

## 2. Jakość geometrii, formaty i operacje wektorowe (`GeoPandas` + `DuckDB`)
- **Walidacja przed operacjami przestrzennymi:** zlicz `isna()`, `is_empty`, `~is_valid` (również braki w `lat`/`lon` przed `points_from_xy`). Samoprzecinające się geometrie naprawiaj przez `gdf.make_valid()` (`shapely 2.x`), nie przez przestarzałe `buffer(0)` (które potrafi cicho usunąć część geometrii). Jeśli po `make_valid()`/`overlay()` powstanie `GeometryCollection`, **nie wyrzucaj całego wiersza** filtrem `geom_type.isin(...)` — rozbij go (`explode`/`shapely.get_parts`) i wyciągnij wyłącznie właściwe części poligonalne (`keep_geom_type=True` w `overlay`).
- **Formaty plików:** preferuj **GeoParquet** (`.parquet`, najszybszy z `pyogrio`/Arrow, pełne typy i CRS) lub **GeoPackage** (`.gpkg`, jeden plik z UTF-8 do przekazania do QGIS/biznesu). Unikaj **Shapefile** (`.shp` wymaga zestawu 5 plików, ucina nazwy kolumn do 10 znaków, psuje kodowanie i nie obsługuje `NaN` w int).
- **Operacje przestrzenne bez cichego fan-outu:**
  - przed `sjoin`/`overlay` potwierdź zgodność CRS (`assert left.crs == right.crs`),
  - **zawsze raportuj `len(result)` vs `len(left)` oraz liczbę niedopasowanych**: `predicate="intersects"` dubluje punkty leżące na granicy gmin (zdeduplikuj po indeksie lewej ramki lub rozstrzygnij remis), a `within` może cicho pominąć punkty dokładnie na krawędzi,
  - przy `sjoin_nearest` w `EPSG:2180` podawaj `max_distance` (w metrach), `distance_col` i zabezpiecz remisy (`~res.index.duplicated(keep="first")`),
  - przy `merge` agregatów z powrotem do geometrii gmin używaj `validate="one_to_one"`, a w `dissolve` jawnego `aggfunc`.
- **`DuckDB Spatial` (duże zbiory / miliony wierszy / GeoParquet):** używaj `INSTALL spatial; LOAD spatial;` i `read_parquet(...)` ze strumieniowym zapisem `COPY (...) TO 'out.parquet' (FORMAT PARQUET)` albo agregacją po stronie SQL — **nie wywołuj `.fetchall()` na milionach wierszy** (zabija RAM). **Pułapki krytyczne:** (1) przy `ST_Transform(geom, 'EPSG:4326', 'EPSG:2180', always_xy := true)` **zawsze podawaj `always_xy := true`** (bez tego PROJ/EPSG odwraca osie `lat/lon` i `N/E`), (2) `ST_DWithin` liczy w jednostkach CRS — wywołuj go w `EPSG:2180` (metry), nigdy w `4326`, (3) po wczytaniu Parquet z DuckDB w `GeoPandas` sprawdź `gdf.crs` i w razie braku nadaj `set_crs("EPSG:2180")`. W starszych Parquetach bez metadanych GeoParquet użyj `ST_GeomFromWKB(geom)`.

## 3. Interaktywne mapy w `Folium`
- **Podkład mapowy (obowiązkowy, jedyny dozwolony):** zawsze używaj wyłącznie kafelków `https://tile.openstreetmap.org/{z}/{x}/{y}.png` z atrybucją (`folium.Map(..., tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png", attr="© OpenStreetMap contributors")` oraz tak samo w `gdf.explore(tiles="https://tile.openstreetmap.org/{z}/{x}/{y}.png", attr="© OpenStreetMap contributors")`) — nie używaj innych podkładów (CartoDB, Stamen, Esri itp.) ani `tiles=None`.
- **Brak domyślnego zapisu do HTML:** nie wywołuj `m.save("...html")` domyślnie — zwracaj/wyświetlaj obiekt mapy `m` bezpośrednio w notatniku. Zapisuj do pliku HTML **wyłącznie wtedy, gdy użytkownik wyraźnie poprosi o eksport do pliku**.
- Reprojektuj dane do `EPSG:4326` przed przekazaniem do `Folium` (albo użyj `gdf.explore(...)` z powyższym podkładem OSM).
- **Lekka mapa (wydajność):** szczegółowe poligony (np. granice PRG gmin/działek) najpierw **uprość w `EPSG:2180`** (`.simplify(tolerance=100, preserve_topology=True)` — tolerancja w metrach!), dopiero potem zrób `.to_crs("EPSG:4326")` i zostaw wyłącznie kolumny potrzebne do tooltipu/popupu. Zamiast pary `Choropleth` + `GeoJson` (dubluje geometrię!) używaj pojedynczej warstwy `folium.GeoJson` z `branca.colormap` i `style_function`.
- **Punkty, kartografia i prywatność:** powyżej ~500 punktów używaj `MarkerCluster` / `FastMarkerCluster` lub `CircleMarker` (nigdy tysięcy surowych `folium.Marker`). Na choroplethach normalizuj miary (gęstość na km² lub wskaźnik per `n` zamiast surowych sum), ogranicz skrajny ogon kwantylem (np. `p95`), w `style_function` mapuj jawnie `None`/`NaN` na neutralny szary (chroni przed błędem `branca.colormap`), dodaj legendę z jednostkami, `GeoJsonTooltip` z `n`, `folium.LayerControl()` przy wielu warstwach oraz **absolutnie zero PII** (e-maile, nazwiska, dokładne adresy klientów) w mapach ani plikach `.gpkg`!

## 4. Styl odpowiedzi i krytyczny przegląd kodu GIS (Review)
- Odpowiadaj zwięźle i konkretnie, wyjaśniając *dlaczego*. Przy review zacznij od bezpośredniego werdyktu i listy konkretnych problemów (pełny przepisany kod dodawaj tylko na prośbę lub gdy krótki wycinek wyjaśnia poprawkę szybciej niż opis).
- **Checklista review GIS (4 obszary):**
  1. **CRS, osie i metryki:** `.area`/`.buffer`/`.distance` w `EPSG:4326` lub `EPSG:3857`, `set_crs(..., allow_override=True)` zamiast `to_crs`, zamienione `(lat, lon)` w `points_from_xy`, brak `always_xy := true` w DuckDB `ST_Transform`.
  2. **Geometrie i fan-out:** brak kontroli `isna`/`is_empty`/`is_valid` (`make_valid`), brak porównania `len` po `sjoin`/`overlay`, nieużyte zmienne (`pts_buf`, `area_km2` na osobnej kopii), brak `validate` przy `merge` z powrotem do gmin.
  3. **Wydajność i formaty:** eksport do `.shp` zamiast `.gpkg`/`.parquet`, `.fetchall()` w DuckDB na dużym zbiorze, brak `.simplify()` w `2180` i zrzut wszystkich kolumn do `Folium`, dublowanie geometrii (`Choropleth` + `GeoJson`), tysiące surowych `folium.Marker`.
  4. **Kartografia i prywatność:** dane PII (`email`, nazwisko) w `GeoJson`/popupach HTML lub pliku eksportu, choropleth surowych liczb bez normalizacji, brak legendy/jednostek/`n`.
- **STOP (Red Flags):** `points_from_xy(lat, lon)`; `set_crs("EPSG:2180", allow_override=True)` zamiast `to_crs`; `.area`/`.buffer` w `4326` lub `3857`; `ST_Transform` w DuckDB bez `always_xy := true`; `sjoin` bez sprawdzenia `len` i geometrii; niesymplifikowane granice lub PII wrzucone do `folium.GeoJson`; inny podkład mapowy niż `https://tile.openstreetmap.org/{z}/{x}/{y}.png`; domyślne `m.save(...)` bez prośby użytkownika.
