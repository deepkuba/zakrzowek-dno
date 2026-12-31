# Zakrzówek — model dna 3D

Publiczny podgląd: https://deepkuba.github.io/zakrzowek-dno/

**Nowa wersja 2, z drogą zjazdową i tarasami interpretowanymi ze zdjęć:**
https://deepkuba.github.io/zakrzowek-dno/v2/ — [opis, źródła i metoda](v2/README.md).
Poniższy opis dotyczy pierwszej wersji, pozostawionej do porównania.

Obrotowa wizualizacja przybliżonego modelu dna Zakrzówka, z widokiem z góry,
regulacją wysokości reliefu oraz eksportami GLB, OBJ i STL (200 mm).

Model odtworzono wyłącznie z pliku `garmin-bathymetry-original.png`.
Obrys pobrano z wewnętrznej krawędzi jasnoturkusowego pasa przy poziomicach.
Główne formy dna zinterpretowano z przebiegu wybranych poziomic i wygładzono.
Nie użyto wcześniejszych modeli.

Skala pozioma jest znormalizowana, a pionowa umowna. Model służy do wizualizacji
przybliżonego kształtu dna. Surowa mapa źródłowa nie jest częścią
tej publikacji.

## Hosting

Statyczna strona GitHub Pages, publikowana z katalogu głównego gałęzi `main`.
Nie wymaga instalacji zależności ani budowania. Podgląd korzysta z Three.js
0.170.0 ładowanego z esm.sh. Wymaga przeglądarki z WebGL i JavaScriptem.

## Pliki

- `index.html` — publiczna strona z opisem i odnośnikami do eksportów.
- `viewer.html` — samodzielny eksport obrotowego podglądu z osadzoną geometrią.
- `preview.png` — widok statyczny.
- `models/` — modele do pobrania.

GLB używa osi Y skierowanej w górę; OBJ i STL — osi Z.
STL to szczelna bryła o wymiarach około 97 × 200 × 23 mm.
