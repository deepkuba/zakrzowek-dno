# Zakrzówek — model dna, wersja 2

Publiczny podgląd: https://deepkuba.github.io/zakrzowek-dno/v2/

Model poglądowy na podstawie dostarczonego PNG i fotografii archiwalnych.
Nowa geometria zawiera ciągłą drogę zjazdową, zakręt przy podwodnym cyplu,
skalną półkę oraz wyraźniejsze stopnie ścian wyrobiska.

## Metoda i zakres interpretacji

1. Obrys jest ponownie wydobywany z wewnętrznej krawędzi turkusowego pasa
   `garmin-bathymetry-original.png` (1792 × 2816 px).
2. `map_base.py` zawiera ręczne odczyty głównych poziomic z tego PNG oraz
   funkcje interpolacji i triangulacji. To kopia kodu etapu PNG, nie gotowego
   modelu. Żaden wcześniejszy GLB, OBJ, STL ani raster głębokości nie jest wejściem.
3. Głębokości przekształca funkcja monotoniczna, tworząc szersze odcinki półek
   i krótsze, strome przejścia. Poziomy tych stopni są ilustracyjne, nie pomiarowe.
4. Rampa jest osobnym ograniczeniem pola wysokości: edytowalna oś, zmienna
   szerokość, monotoniczny spadek i krótkie połączenie ze ścianami. Spline XY
   i interpolator PCHIP głębokości tworzą ciągły przebieg.
5. Siatka próbkowana co 5 pikseli odwzorowuje jedno ciągłe dno. Eksport GLB
   jest jednocześnie geometrią wczytywaną przez publiczny podgląd.

Zestawienie ze zdjęciami jest ręczną interpretacją położenia charakterystycznego
cypla, wcięcia brzegu i zakrętu drogi. Nie wykonano kalibracji kamer,
fotogrametrii, georeferencji ani pomiarów szerokości lub spadku drogi.
Najmniej pewny jest dolny odcinek łączący rampę z głębszym dnem.

Materiały: zdjęcia 4 i 11 galerii Kraken; zdjęcie Andrzeja Słoty opisane jako
1992 r. w Fotopolsce (źródło podane w katalogu: MNK); zdjęcia lotnicze
1965–2005 w publikacji A. Wagner, ryc. 10; szkic B. Lipy / BestDivers;
ryc. 3 w Motyka i in., Energies 2022, 15, 4382. Pełne adresy i rola każdego
źródła są w `interpretation.json`.

Publikacja Motyki i in. podaje lokalne zagłębienie 38 m przy dawnej pompowni.
Nie dodano go do modelu bez potwierdzonej lokalizacji. Model zachowuje zakres
około 0–31,3 m wynikający z interpretacji dostarczonej mapy.

## Skala i eksporty

- GLB: powierzchnia z kolorami głębokości, oś Y w górę.
- OBJ: powierzchnia, oś Z w górę.
- STL: zamknięta bryła, około 97,1 × 200 × 27,6 mm, oś Z w górę.
- `depth-field.npz`: pole głębokości, obrys i oś rampy do dalszej edycji.
- `validation.json`: kontrola spójności, szczelności i przebiegu rampy.

Dłuższy bok GLB/OBJ = 1 umowna jednostka; zakres pionowy = 0,12 jednostki.
Nie ma potwierdzonej skali poziomej w metrach. Suwak reliefu na stronie
zmienia wysokość tylko w podglądzie, a nie w pobieranych plikach.
Suwak wody pokazuje ilustracyjne poziomy względem 0. Nie reprezentuje
konkretnych dat ani ilości wody podczas historycznego zalewania.

## Ponowne generowanie

Pakiety: numpy, scipy, Pillow, matplotlib, shapely >= 2, trimesh.

```bash
python3 generate.py --source /sciezka/garmin-bathymetry-original.png --output ./output
```

`map_base.py` musi znajdować się obok `generate.py`.
Oryginalny PNG i fotografie zewnętrzne nie są publikowane w repozytorium strony.
