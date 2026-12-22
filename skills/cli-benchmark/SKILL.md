---
name: cli-benchmark
description: Misst Laufzeit und Speicher eines Kommandozeilenwerkzeugs reproduzierbar mit hyperfine — gegen die eigene Vorversion oder gegen ein Konkurrenzprodukt — und macht daraus eine belegbare Zahl für README und Doku. Nur auf ausdrücklichen Wunsch laden (z. B. "miss, wie schnell X ist", "vergleich mit gitleaks/pa11y/lychee"). NICHT für Web-Performance (→ web-perf), nicht für Mikro-Benchmarks einzelner Funktionen (criterion) und nicht für Last-/Durchsatztests von Servern.
disable-model-invocation: true
---

# CLI-Benchmark mit hyperfine

Ziel: eine Zahl, die jemand anderes mit einem Befehl nachmessen kann. Die Zahl steht mit Rechner,
Version und Aufruf in der Doku; was das Skript nicht misst, steht nirgends als Leistungsversprechen.
Referenz: `casoon/nosecrets` → `scripts/bench.sh`, `docs/reference/performance.mdx`.

## Gotchas (zuerst lesen)

- **Maschinenlast verfälscht alles.** Vor jeder Messung `uptime` ansehen; ein Load-Average weit über
  der Kernzahl (andere Sessions, Playwright, Clippy) macht Läufe 20–50 % unruhig. Warten, bis die Last
  fällt (`until [ load < 30 ]; do sleep 20; done` im Hintergrund), oder die Last im Ergebnis nennen.
  Nie auf einer belasteten Maschine "10 % schneller" behaupten.
- **Gemeinsames `target/`-Verzeichnis.** Mit globalem `CARGO_TARGET_DIR` überschreibt der Build einer
  anderen Worktree/Session dasselbe `release/<name>`. Das Skript baut selbst und liest das Binary
  danach sofort; für Vergleiche zweier Stände je Stand ein eigenes `--target-dir`.
- **hyperfine 2.x hat ein anderes JSON.** 1.x: `results[].mean/median/stddev`. 2.x:
  `results[].summary.time_wall_clock.{mean,median,…}` plus `summary.memory_peak_resident`,
  `cpu_cycles`, `instructions`. Skripte müssen beide lesen (`scripts/compare.sh` tut es).
- **Exit-Code ≠ 0 bricht hyperfine ab.** Werkzeuge, die Funde mit Exit 1 melden (Scanner, Linter),
  brauchen `--ignore-failure`, oder der Lauf stoppt beim ersten Fund.
- **Kleine Befehle ohne Shell messen:** `--shell none` (hyperfine zieht sonst den Shell-Start ab,
  rechnet aber ungenau bei Befehlen unter 5 ms). Bei Pipes oder `cd` dagegen braucht es die Shell.
- **Median vor Mittelwert.** Ausreißer (Plattencache, Hintergrundlast) verschieben den Mittelwert,
  der Median bleibt stabil. Mittelwert, σ, Min, Max zusätzlich ausgeben; verglichen wird der Median.
- **Warm und kalt trennen.** `--warmup 5` misst den warmen Cache (der Normalfall für Entwickler).
  Kalte Läufe (`--prepare 'sudo purge'`, nur macOS) sind ein eigenes, benanntes Szenario.
- **Fixkosten von variablen Kosten trennen.** Ein Lauf ohne Arbeit (nichts gestaged, leere Datei)
  zeigt die Fixkosten pro Aufruf; Prozessstart (`--version`) trennt Binärstart davon. Erst die
  Aufteilung sagt, was sich zu optimieren lohnt.
- **Korpus deterministisch.** Fester Seed, erzeugt zur Laufzeit, in einem Temp-Verzeichnis; zwei
  Läufe scannen dieselben Bytes. Gepflanzte Funde (Nadeln) zeigen, dass das Werkzeug wirklich
  arbeitet und nicht leer zurückkehrt.
- **Keine echten Geheimnisse im Skript.** Fake-Tokens zur Laufzeit aus Teilen zusammensetzen, sonst
  schlägt der Self-Scan oder der GitHub-Push-Schutz an.
- **Schneller heißt nur etwas bei gleichem Ergebnis.** Vor jedem Vergleich mit Konkurrenz: gleiche
  Eingabe, gleiche Aufgabe, und ein Korrektheits-Tor (gleiche Funde oder erklärte Unterschiede).
  Ein Werkzeug, das die Hälfte der Arbeit weglässt, ist nicht "schneller".

## Ablauf: eigenes Werkzeug messen

1. **Fragen festlegen.** Welche Befehle erlebt ein Nutzer? (Start, typischer Aufruf, Gesamtlauf.)
   ✔ Liste von 3–6 Befehlen, je mit Begründung.
2. **Korpus erzeugen** (Skript, fester Seed, Nadeln). ✔ zwei Läufe erzeugen identische Bytes.
3. **Messen** mit `hyperfine --warmup 5 --runs 50 --shell none --ignore-failure --export-json`.
   ✔ `uptime` vor dem Lauf notiert.
4. **Zweimal hintereinander messen**, Mediane vergleichen. ✔ Abweichung unter 10 % je Befehl; wer
   darüber liegt, nennt es offen in der Doku (Last, Plattencache), statt es zu glätten.
5. **Tabelle in die Doku** (Median, Mittelwert, σ, Min, Max; Rechner, Kerne, OS, Version, Last).
   ✔ Doku-Seite nennt Aufruf, Rechner und Einschränkungen; kein Satz verspricht mehr als gemessen.
6. **Überschreitet etwas die eigene Zusage** (z. B. früheres "<50 ms")? Dann Folge-Issue mit der
   Aufteilung der Kosten, nicht stillschweigend die Zahl schönen und nicht in derselben Änderung
   optimieren.

## Ablauf: gegen Konkurrenz messen

1. **Konkurrenten und Versionen festhalten** (Binary-Version, Installationsweg, Lizenz). Nur Werkzeuge
   nehmen, deren Lizenz Vergleichszahlen erlaubt; Quellen und Aufruf in die Doku.
2. **Gleiche Aufgabe herstellen:** gleicher Korpus, vergleichbare Konfiguration (Standard gegen
   Standard; Abweichungen benennen). Ausgaben in eine Datei, nicht ins Terminal.
3. **Korrektheits-Tor:** Funde vergleichen (Anzahl, Überlappung, Unterschiede erklären). Ein
   Recall/Precision-Vergleich auf dem Korpus mit gepflanzten Funden gehört neben die Zeiten.
   ✔ Tabelle "gefunden / übersehen / Fehlalarme" je Werkzeug.
4. **Messen** mit `scripts/compare.sh <korpus> -- "<befehl A>" "<befehl B>" …`; es gibt Median,
   Faktor gegenüber dem Schnellsten und (hyperfine 2.x) Spitzenspeicher aus.
   ✔ Mindestens zwei Läufe, Last notiert.
5. **Ehrlich formulieren:** "Auf <Rechner>, <Korpus>, <Versionen> braucht X 4× weniger Zeit und
   10× weniger Speicher als Y" — nicht "X ist schneller". Nachteile (fehlende Funde, Funktionen)
   nennen. ✔ Der Satz in README/Doku nennt Korpus, Version und Aufruf.
6. **Reproduzierbar ablegen:** `scripts/bench*.sh` im Repo, nicht in CI (Zeitrauschen, Kosten), vor
   Releases lokal laufen lassen.

## Werkzeuge

- `scripts/compare.sh` — vergleicht beliebig viele Befehle mit hyperfine, liest 1.x- und 2.x-JSON,
  gibt Markdown mit Median, Faktor und Spitzenspeicher aus.
- Installation: `brew install hyperfine` oder `cargo install hyperfine`.
