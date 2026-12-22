# Rust-Optimierung — Ergebnis <Projekt>

Stand: <Datum> · git <rev vorher> → <rev nachher> · rustc <version> · <OS/CPU, Kerne>
Modus: <quick-optimize | deep-optimize | verify> · Schwelle <3> % und 2σ

## Gesamtergebnis

| Kennzahl | Vorher | Nachher | Δ |
|---|---|---|---|
| Laufzeit `<befehl>` (Median) | | | |
| Peak-RSS | | | |
| Binary-Größe (<profil>) | | | |
| Build clean / inkrementell | | | |
| Pakete im Graphen | | | |
| Tests | <n> | <n> (gleiche Anzahl, grün) | |

(Ausgabe von `compare_results.py baseline.json final.json` hier einfügen.)

## Einzelne Änderungen

| # | Änderung | Klasse | Ergebnis | Δ Hauptkennzahl | Nebenwirkung | Status |
|---|---|---|---|---|---|---|
| 1 | <lto = "thin" in [profile.dist]> | A | besser | <−8 % Laufzeit> | <+40 % Release-Build> | behalten |
| 2 | <BufWriter für stdout> | A | Rauschen | <±1 %> | – | verworfen |

## Qualität

- Tests: <n> vor, <n> nach, alle grün
- Ausgaben byte-identisch: <ja / Abweichung erklärt>
- Neues `unsafe`: <keins | Stelle + Freigabe + Miri-Lauf>
- Neue Laufzeit-Dependencies: <keine | Crate + Begründung>
- Öffentliche API: <unverändert | Änderung + Freigabe>

## Messbedingungen und Grenzen

<Last, Thermik, Netzteil, Eingabedaten; was nicht gemessen wurde (z. B. Linux, Windows, CI)>
