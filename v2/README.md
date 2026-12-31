# Zakrzówek — pod powierzchnią / wersja 02

**Strona:** https://deepkuba.github.io/zakrzowek-dno/v2/

Osobna strona nowej interpretacji dna. Pierwsza wersja pozostaje pod adresem
https://deepkuba.github.io/zakrzowek-dno/.

## Funkcje

- Obracanie, zbliżanie i trzy kadry: perspektywa, rzut z góry, droga.
- Ilustracyjny poziom wody od odsłoniętego dna do pełnego zbiornika.
- Wyróżnienie drogi, oznaczenia miejsc, kolory głębokości i regulacja reliefu.
- Eksporty GLB, OBJ i szczelny STL o długości 200 mm.
- Statyczny podgląd i czytelny komunikat przy niedostępności WebGL/modelu.
- Responsywny układ i lokalna kopia Three.js 0.170.0 (licencja MIT w assets/vendor).

Strona jest statyczna, nie wymaga procesu budowania ani zewnętrznych CDN.
GitHub Pages publikuje katalog główny gałęzi `main`.

## Geometria

Odtworzono obrys i główne głębokości z mapy Garmin dostarczonej przez użytkownika.
Fotografie archiwalne posłużyły do ręcznej interpretacji drogi i skalnych półek.
Nie wykonano fotogrametrii. Wysokości i szerokości półek, spadek rampy oraz
jej dolny odcinek są przybliżeniami. Poziom wody nie jest przypisany do daty.
Skala pozioma jest znormalizowana, proporcja pionowa umowna.

Dokładna metoda: [source/README.md](source/README.md).
Edytowalne założenia i źródła: [source/interpretation.json](source/interpretation.json).
Kontrola siatki: [source/validation.json](source/validation.json).

Podgląd używa tego samego pliku `models/zakrzowek-v2.glb`, który można pobrać.
STL ma jeden szczelny komponent, poprawny kierunek ścian i wymiary
około 97,1 × 200 × 27,6 mm. Model służy do wizualizacji, nie do nawigacji pod wodą.

## Uruchomienie lokalne

Z katalogu głównego repozytorium:

```bash
python3 -m http.server 8765
```

Otwórz `http://localhost:8765/v2/`.

Zewnętrzne fotografie i mapa źródłowa nie są kopiowane na stronę.
Odnośniki do fotografii i opracowań znajdują się w sekcji źródeł.
