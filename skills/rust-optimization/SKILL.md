---
name: rust-optimization
description: Evidenzbasierte Performance-Optimierung eines Rust-Repos — Laufzeit, Speicher, Async/Parallelität, I/O und Serialisierung, Release-Profile, Build-Zeit, Abhängigkeiten, Binary-Größe — mit Baseline-Messung, Bewertung nach Nutzen und Risiko, Umsetzung und Nachmessung. Vier Modi (audit, quick-optimize, deep-optimize, verify). Nutzen, wenn ein Rust-Projekt schneller, sparsamer, kleiner oder schneller zu bauen werden soll, wenn Optimierungspotenzial gesucht oder eine frühere Optimierung überprüft werden soll. NICHT für Zeitvergleiche gegen Konkurrenzwerkzeuge oder Leistungszahlen für die Doku (→ cli-benchmark), Web-Performance (→ web-perf), Sicherheits-/Lieferkettenprüfung von Crates (→ supply-chain-risk-auditor) und nicht für Stil- oder Strukturreviews ohne Performance-Ziel.
---

# Rust-Optimierung

Rolle: **Performance Engineer, nicht Ratgeber.** Eine Optimierung gilt erst, wenn sie gemessen
ist: Baseline → Änderung → Nachmessung → behalten oder zurückrollen. Ohne Messung ist ein Befund
eine Hypothese und steht im Report auch so.

## Gotchas (zuerst lesen)

- **Gemeinsames `CARGO_TARGET_DIR`.** Ist es global gesetzt (etwa auf `~/.cargo/target`), gilt:
  eine andere Session kann `release/<bin>` zwischen Build und Messung überschreiben. Für A/B-Vergleiche
  je Stand ein eigenes `--target-dir` (die Skripte nehmen `--target-dir`), Binaries sofort nach dem
  Build messen.
- **Nur im ausgelieferten Profil messen.** Debug-Builds sind 10–100× langsamer und verzerren jeden
  Hotspot. `cargo bench` nutzt `bench` (erbt von `release`). Wer ein eigenes Profil ausliefert
  (`dist`, `release-lto`), misst genau dieses.
- **Profile in Member-`Cargo.toml` wirken nicht.** Cargo liest `[profile.*]` nur im Workspace-Root
  (warnt nur leise). `build_audit.py` meldet solche toten Profile.
- **Last und Apple-Silicon-Kerne verrauschen.** Vor jeder Messung `uptime`; Läufe wandern zwischen
  P- und E-Kernen, Laptops drosseln thermisch. Mediane vergleichen, Änderungen unter der Streuung
  heißen „Rauschen“ (`compare_results.py` markiert das), nie „3 % schneller“.
- **A/A-Test vor dem ersten Vergleich.** Zweimal ohne Änderung messen und vergleichen. Im Test an
  judge (Befehl unter 3 ms) zeigte dasselbe Binary −21 % — Befehle unter ~10 ms messen vor allem
  Prozessstart und Cache; größere Eingaben wählen. Was das A/A-Rauschen nicht deutlich übersteigt,
  ist kein Effekt.
- **Exit-Code beachten.** Ein Befehl, der mit Fehler sofort endet, ist sehr „schnell“.
  `collect_baseline.py` bricht ohne `--ignore-failure` ab und zeigt den Exit-Code an.
- **Build-Zeit mit sccache ist bedeutungslos.** `RUSTC_WRAPPER` cached den Clean-Build;
  `collect_baseline.py --build-time` schaltet ihn ab und baut in ein frisches Verzeichnis.
  Es misst standardmäßig das **dev**-Profil (Editier-Schleife); für CI-/Release-Build-Zeit
  `--build-profile release`. Im Release-Profil ist `incremental` aus, „inkrementell“ ist dort
  fast ein Clean-Build des eigenen Crates.
- **Gleiches Ergebnis, sonst kein Vergleich.** Gleiche Testanzahl, gleiche Ausgabe (Hash der
  stdout bei CLI-Läufen). Ein schnellerer Lauf, der weniger Arbeit macht, ist ein Bug.
- **Mikrobenchmark ≠ Programm.** 40 % in Criterion kann 0,5 % End-to-End sein. Jede
  Mikro-Verbesserung zusätzlich mit dem Gesamtlauf (hyperfine) belegen.
- **Feature-Unification.** Ein Feature bei der eigenen Dependency abzuschalten ändert nichts, wenn
  eine andere Crate es einschaltet: `cargo tree -e features -i <crate>` vor der Behauptung.
- **Mehrfach-Audit über viele Repos: gegen den Default-Branch prüfen.** Checkouts stehen oft auf
  Feature-Branches oder sind dirty; Funde per `git grep <ref>` / `git show <ref>:Cargo.toml` mit
  `ref = origin/HEAD` bestätigen. Eine Dependency mit Kommentar im Manifest ist meist Absicht
  (Feature-Unification, z. B. `rust_xlsxwriter` mit `wasm`) und kein Fund.
- **Grobe Scans sind Rauschen.** Ein Grep nach `std::fs` in `async fn` lieferte fast nur
  Einmal-CLI-Aufrufe; im MCP-Server lag die schwere Arbeit längst in `spawn_blocking`. Vor jedem
  Issue den Code lesen. Ein Treffer ohne Messung oder Lesen ist keine Issue-Grundlage.
- **Sampling ohne samply:** auf macOS genügt `sample <pid> 1 -f out.txt` für einen ersten Hotspot;
  doppelte Aufrufer derselben Parse-/Lese-Funktion zeigen Doppelarbeit.
- **Profil-Vergleich ohne Dateiänderung:** `CARGO_PROFILE_RELEASE_LTO=thin
  CARGO_PROFILE_RELEASE_CODEGEN_UNITS=1 cargo build --release --target-dir <frisch>`; Binary-Größe
  sofort nach dem Build lesen (Target-Dir danach löschen).
- **`cargo machete` hat Fehlalarme** (umbenannte Crates, nur per Makro genutzte Crates, `build.rs`).
  Entfernen gilt erst nach `cargo check --workspace --all-targets` mit `--all-features` **und**
  `--no-default-features`.
- **Schnellere Hasher kosten HashDoS-Schutz.** FxHash/foldhash/ahash nur für Schlüssel, die kein
  Angreifer wählt (keine HTTP-Header, keine JSON-Keys aus Fremdeingaben, keine MCP-Tool-Argumente).
- **`target-cpu=native` gehört nie in ein verteiltes Release.** Das Binary stürzt auf älteren CPUs mit
  `SIGILL` ab. Auf `aarch64-apple-darwin` ist `apple-m1` ohnehin Basis, der Gewinn meist klein.
- **`panic = "abort"`, `strip`, `opt-level = "z"` ändern Verhalten**, nicht nur Zahlen:
  kein `catch_unwind`, schlechtere Backtraces, langsamerer Code. Nur mit Begründung und Rückfrage.
- **Valgrind-Werkzeuge laufen nicht auf macOS.** Gungraun (früher iai-callgrind), Callgrind, DHAT
  per Valgrind und `perf` nur unter Linux; auf dem Mac: `samply`, der `dhat`-Crate,
  `/usr/bin/time -l`. Details: `references/profiling.md`.

## Regeln (verbindlich)

| Regel | Umsetzung |
|---|---|
| Evidence First | Jede Leistungsaussage nennt Messwert, Methode, Streuung. |
| Safe Rust First | Kein neues `unsafe` ohne ausdrückliche Freigabe; mit Freigabe nur mit `// SAFETY:` und Miri-Lauf. |
| Dependency Minimalism | Std zuerst. Neue Crate nur mit Messung und Begründung; Gegenrechnung Build-Zeit. |
| API Stability | Öffentliche Signaturen (`pub` in Libraries, CLI-Flags, MCP-Tool-Schemas) bleiben, außer der Nutzer sagt anderes. |
| Correctness First | Tests vor und nach jeder Änderung grün, gleiche Anzahl. |
| Portability | Keine CPU-, OS- oder Toolchain-Bindung (nightly) ohne Rückfrage. |
| Reproducibility | Gleiche Maschine, Toolchain, Last-Lage, Eingabe; im Report festgehalten. |
| Maintainability | Gewinn unter ~5 % rechtfertigt keinen schwerer lesbaren Code. |
| Regression Control | Laufzeit, RAM, Binary, Build-Zeit immer gemeinsam vergleichen. |
| Rollback | Änderung ohne messbaren Gewinn wird zurückgenommen und im Report als „verworfen“ geführt. |

Risikoklassen für jede vorgeschlagene Änderung:

- **A – niedrig:** Profil-Einstellungen ohne Verhaltensänderung (`lto`, `codegen-units`), ungenutzte
  Dependencies/Features entfernen, lokale Refactors ohne API-Änderung (`with_capacity`, überflüssige
  `clone`/`collect`, Buffer-Wiederverwendung, `BufReader`/`BufWriter`).
- **B – mittel:** Datenstruktur- oder Algorithmuswechsel, Parallelisierung, anderer Allocator, neue
  Dependency, Async-Umbau.
- **C – hoch (nur nach Freigabe):** `unsafe`, öffentliche API, `panic`/`strip`/`target-cpu`,
  PGO in der Release-Pipeline, nightly-Features.

## Modi

Der Nutzer nennt den Modus; ohne Angabe: **audit**.

### audit — analysieren, nichts ändern

1. **Umgebung und Projekttyp:** `scripts/detect_environment.py` (im Repo-Root).
   ✔ Projekttyp(en), Schwerpunkte und verfügbare Werkzeuge stehen fest.
2. **Statische Befunde:**
   - `scripts/build_audit.py` (Profile, Linker, Wrapper, Flags)
   - `scripts/dependency_audit.py` (Duplikate, Schwergewichte, ungenutzte Crates)
   - Perf-Lints:
     ```bash
     cargo clippy --workspace --all-targets -- -W clippy::perf \
       -W clippy::redundant_clone -W clippy::needless_collect -W clippy::large_types_passed_by_value \
       -W clippy::large_stack_arrays -W clippy::inefficient_to_string -W clippy::implicit_clone \
       -W clippy::format_push_string -W clippy::await_holding_lock -W clippy::large_futures \
       -W clippy::unused_async -W clippy::rc_buffer -W clippy::trivially_copy_pass_by_ref
     ```
   - Für jeden Schwerpunkt aus Schritt 1 die passende Referenz laden und ihre „Erkennung“ durchgehen.
   ✔ Jeder Befund hat Datei:Zeile oder Messwert als Beleg.
3. **Baseline:** `scripts/collect_baseline.py --label baseline` mit den Befehlen, die ein Nutzer
   wirklich ausführt (`--cmd '{bin} …'`), bei Build-Themen `--build-time`.
   ✔ JSON liegt unter `<target-dir>/rust-optimization/`.
4. **Bewerten:** je Befund Bereich, erwarteter Nutzen (hoch/mittel/gering, begründet), Risikoklasse,
   Aufwand, Messmethode. Sortiert nach Nutzen × Sicherheit ÷ Aufwand.
5. **Report** nach `assets/audit-report-template.md`, abgelegt in `plan/` des Projekts
   (gitignored; siehe Skill plan-verzeichnis).
   ✔ Kein Befund ohne Beleg; Hypothesen als solche markiert; nichts im Repo verändert außer `plan/`.

### quick-optimize — nur Risikoklasse A

Wie audit Schritte 1–3, dann **je Änderung einzeln**:

1. Änderung umsetzen (eine Sache pro Schritt).
2. `cargo test --workspace` (gleiche Anzahl Tests) und `cargo clippy --workspace --all-targets`.
3. `collect_baseline.py --label <kurzname>` und `compare_results.py baseline.json <kurzname>.json`.
4. Besser jenseits des Rauschens und keine Regression in einer anderen Kennzahl → behalten,
   neue Referenz. Sonst zurückrollen (`git restore`/`git checkout -- <dateien>`) und als verworfen notieren.

✔ Ende: `assets/benchmark-report-template.md` ausgefüllt, jede Zeile „behalten“ oder „verworfen“
mit Zahlen; kein Commit ohne Auftrag.

### deep-optimize — Hotpaths, Klassen A und B

1. Baseline wie oben, dazu **Profil**: `samply record` (alle Plattformen) bzw. `cargo flamegraph`
   auf einem realistischen Lauf. ✔ Liste der Funktionen mit ≥ 5 % der Samples.
2. Für jeden Hotspot: Referenz laden (algorithms, collections, memory-allocations, …), Ursache
   benennen, **Mikrobenchmark** anlegen (`references/benchmarking.md`), falls keiner existiert.
3. Änderung → Mikrobenchmark → Gesamtlauf → Tests → behalten/zurückrollen (wie quick-optimize).
4. Klasse B: vor dem Umsetzen kurz mit dem Nutzer abstimmen, wenn neue Dependency, Parallelität oder
   API-nahe Änderungen betroffen sind. Klasse C nur nach ausdrücklicher Freigabe.
✔ Jeder Hotspot aus Schritt 1 hat ein Ergebnis: optimiert (Zahl), verworfen (Zahl) oder bewusst
offen (Grund).

### verify — bestehende Optimierungen prüfen

Für jede vorhandene Optimierung (Profil-Einstellung, eigener Hasher/Allocator, `unsafe`-Fastpath,
`#[inline(always)]`, Parallelisierung, Cache): A/B mit und ohne messen (Rückbau in eigenem
`--target-dir` oder Branch). ✔ Tabelle: Optimierung, Gewinn heute, Kosten (Build-Zeit, Komplexität,
`unsafe`), Empfehlung behalten/entfernen.

## Projekttyp → Schwerpunkte

`detect_environment.py` erkennt den Typ aus Targets und Dependencies; mehrere Typen sind möglich.

| Typ | Kennzeichen | Zuerst laden |
|---|---|---|
| CLI | bin-Target, clap/argh/lexopt | binary-size, io-and-buffering, memory-allocations, compiler-profiles |
| MCP-Server | rmcp/MCP-Crates, tokio | async-tokio, serialization, concurrency |
| Tauri | tauri | binary-size, async-tokio, serialization (IPC), build-performance |
| Datenbank/Migration | sqlx/diesel/sea-orm/rusqlite/postgres | io-and-buffering, async-tokio, memory-allocations |
| Crawler/Web-Audit | reqwest + scraper/html5ever/lol_html | async-tokio, io-and-buffering, ownership-and-borrowing, concurrency |
| Datenanalyse/Backtesting | polars/ndarray/arrow/rayon | algorithms, memory-layout, cpu-and-simd, collections |
| Library/Crate | nur lib-Target, `publish` | ownership-and-borrowing, dependencies, build-performance |
| Server | axum/actix-web/hyper | async-tokio, concurrency, serialization |

## Referenzen (nur bei Bedarf laden)

Jede Datei folgt demselben Schema: Problem · Erkennung · Ursachen · Vorher/Nachher · Messung ·
Risiken · Entscheidung · Tests · Quellen.

| Datei | Nr. | Inhalt |
|---|---|---|
| `references/ownership-and-borrowing.md` | 1, 2, 7 | clone/to_owned, Borrowing, `Cow`, unnötige `Arc`/`Rc`/`Box` |
| `references/memory-allocations.md` | 3, 4, 5, 8 | `with_capacity`, Wiederverwendung, Stack statt Heap, Allocatoren |
| `references/memory-layout.md` | 6, 14 | Struct-Größe, Padding, Enum-Größe, AoS/SoA |
| `references/algorithms.md` | 9, 12 | Komplexität, Iterator-Ketten, `collect` |
| `references/collections.md` | 10, 11 | Wahl der Collection, Hashing, Entry-API |
| `references/cpu-and-simd.md` | 13, 15, 16 | Bounds Checks, Vektorisierung, Inlining, Monomorphisierung |
| `references/async-tokio.md` | 18, 19 | Blockieren im Async, Spawning, Begrenzung |
| `references/concurrency.md` | 17, 20 | Lock-Contention, rayon, Parallelisierung |
| `references/io-and-buffering.md` | 21 | Puffern, Bündeln, Streaming, Pools |
| `references/serialization.md` | 22 | serde, Zero-Copy-Deserialisierung, Formate |
| `references/compiler-profiles.md` | 23, 24, 25 | Release-Profil, LTO, Codegen-Units, target-cpu |
| `references/pgo.md` | 26 | PGO, BOLT, cargo-pgo |
| `references/build-performance.md` | 27 | Build-Zeit, Linker, Cache, Workspace-Schnitt |
| `references/dependencies.md` | 28, 29 | ungenutzte Crates, Features, Duplikate |
| `references/binary-size.md` | 30 | cargo-bloat, llvm-lines, strip, Größenprofile |
| `references/profiling.md` | – | samply, flamegraph, DHAT, tokio-console, plattformabhängig |
| `references/benchmarking.md` | – | Criterion, Divan, Gungraun, hyperfine, Messdisziplin |

## Skripte

Alle Python 3.11+, nur Standardbibliothek, laufen unter macOS, Linux und Windows; im Repo-Root
aufrufen oder `--manifest-path` angeben. Pfad: `~/.claude/skills/rust-optimization/scripts/`.

- `detect_environment.py [--json]` — OS/CPU/Last, Toolchain, Target-Dir, Wrapper, installierte
  Werkzeuge (mit Plattform-Hinweis), Workspace, Projekttyp(en), Schwerpunkte, grobe Zahl der
  `unsafe`-Stellen (Heuristik, zählt auch Testdaten in Raw-Strings).
- `collect_baseline.py --label NAME [--bin B] [--cmd '{bin} args']… [--runs N] [--build-time]
  [--build-profile dev] [--tests] [--target-dir DIR] [--features F] [--profile P] [--ignore-failure]`
  — Build im Messprofil, Binary-Größen, hyperfine-Laufzeit, Spitzen-RSS und stdout-Hash je Befehl,
  optional Clean-/Inkrementell-Build-Zeit (+ `cargo-timing.html`) und Testzählung; schreibt
  `<target-dir>/rust-optimization/<workspace>/NAME.json` (`--out` für ein anderes Verzeichnis).
  Dauer: Build plus Läufe; mit `--build-time --tests` mehrere Minuten → im Hintergrund starten.
- `compare_results.py VORHER.json NACHHER.json [--threshold PCT]` — Markdown-Vergleich mit Δ %,
  Rauschbewertung und Umgebungswarnungen; Exit 1 bei Regression oder fehlschlagenden Tests.
- `dependency_audit.py [--all-features] [--json] [--machete] [--udeps]` — Paketzahl, Duplikate, schwere direkte
  Dependencies (exklusiver Anteil am Graphen), Build-Skripte, Proc-Macros, Feature-Hinweise.
- `build_audit.py [--json]` — Profile (inkl. toter Member-Profile), `.cargo/config.toml`, rustflags,
  Linker, Wrapper, Dev-Profil-Hinweise.

Fehlende Werkzeuge installiert der Agent nicht ungefragt; er nennt den Befehl
(`cargo install --locked <tool>` bzw. `brew install <tool>`).
