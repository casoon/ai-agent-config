# Rust-Optimierung — Audit <Projekt>

Stand: <Datum> · git <rev> · rustc <version> · <OS/CPU, Kerne> · Last bei Messung <x>
Modus: audit (keine Änderungen am Code) · Projekttyp(en): <cli, mcp-server, …>

## Baseline

| Kennzahl | Wert | Methode |
|---|---|---|
| Laufzeit `<befehl>` | <median> ± <σ> | hyperfine, <n> Läufe |
| Peak-RSS `<befehl>` | <MiB> | hyperfine 2.x / /usr/bin/time |
| Binary `<name>` (<profil>) | <MiB> | Dateigröße |
| Build clean / inkrementell (<profil>) | <s> / <s> | collect_baseline --build-time, ohne Wrapper |
| Pakete im Graphen (ohne dev) | <n> | dependency_audit |
| Tests | <n> bestanden | cargo test --workspace |

Rohdaten: `<target-dir>/rust-optimization/<workspace>/baseline.json`

## Befunde (sortiert nach Nutzen × Sicherheit ÷ Aufwand)

| # | Bereich | Befund | Beleg | Nutzen | Risiko | Aufwand | Messung |
|---|---|---|---|---|---|---|---|
| 1 | <Abhängigkeiten> | <tokio mit full> | <Cargo.toml:12> | <mittel: Build-Zeit> | A | gering | Build clean vorher/nachher |
| 2 | | | | | | | |

Nutzen „hoch/mittel/gering“ mit einem Satz Begründung; ohne Messung als **Hypothese** markieren.

## Bewusst nicht empfohlen

- <z. B. FxHash in der Request-Verarbeitung: Schlüssel stammen aus Fremdeingaben (HashDoS)>
- <z. B. target-cpu=native: Binary wird verteilt>

## Nächste Schritte

- quick-optimize für Befunde <#…> (Klasse A)
- deep-optimize für <Hotpath>, Voraussetzung: <Profiling-Werkzeug installieren / realistische Eingabe>
- Freigabe nötig für: <Klasse-C-Befunde>
