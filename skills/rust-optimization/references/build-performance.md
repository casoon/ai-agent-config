# Build-Zeiten (Nr. 27)

## Problem
Lange Clean-Builds (CI, neue Worktrees) und lange inkrementelle Builds (Entwicklungsschleife).
Die Hebel sind verschieden — erst messen, welche Zeit stört.

## Erkennung
- `cargo build --timings` (bzw. `collect_baseline.py --build-time`, legt `cargo-timing.html` ab):
  Crates auf dem kritischen Pfad, lange Build-Skripte, schlecht parallelisierte Phasen.
- Inkrementell: eine Datei im Hauptcrate ändern, `cargo build` messen; dominiert das Linken
  (letzte Phase in `--timings`), hilft ein schnellerer Linker.
- `dependency_audit.py`: Anzahl Proc-Macro-Crates und Build-Skripte (laufen vor allem anderen).
- `cargo llvm-lines` für Monomorphisierungslast im eigenen Code.

## Hebel
| Hebel | Wirkt auf | Hinweis |
|---|---|---|
| `cargo check` statt `build` in der Schleife | inkrementell | IDE nutzt ohnehin check |
| `[profile.dev] debug = "line-tables-only"` oder `0` | inkrementell, Platte | global in `~/.cargo/config.toml` setzbar |
| schnellerer Linker | inkrementell | Linux x86_64: rust-lld ist seit Rust 1.90 Standard; andere Linux-Targets: mold oder lld; macOS: Standard-ld (ld-prime) ist schnell; Windows MSVC: `rust-lld` |
| sccache / Cache in CI | clean | hilft nicht bei inkrementellen Builds, verträgt sich nicht mit `incremental` |
| Features/Dependencies reduzieren | clean | siehe dependencies.md |
| Workspace aufteilen | inkrementell | Änderung in einem Blatt-Crate baut weniger neu |
| Generics in innere Funktionen | beides | siehe cpu-and-simd.md |
| `[profile.dev.package."*"] opt-level = 1..3` | Laufzeit der Debug-Builds | kostet einmalig Clean-Build-Zeit |
| Cranelift-Backend für dev | inkrementell | nightly (`-Zcodegen-backend`) → Klasse C |
| Paralleles Frontend `-Zthreads` | beides | nightly → Klasse C |
| `hint-mostly-unused` | clean, große API-Crates | nightly, Status vor Nutzung prüfen → Klasse C |

## Messung
Clean-Build in frischem Target-Dir **ohne** `RUSTC_WRAPPER`; inkrementeller Build nach
`touch` einer Quelldatei. Je drei Läufe, Median. `collect_baseline.py --build-time` erledigt
beides. CI-Zeiten getrennt (anderer Rechner, kalter Cache).

## Risiken
Workspace-Aufteilung ist ein Architektur-Umbau (Klasse B, API-Grenzen). Linker-Konfiguration in
`.cargo/config.toml` des Repos gilt für alle Mitwirkenden — muss auf allen Plattformen
funktionieren (Target-spezifisch eintragen: `[target.x86_64-unknown-linux-gnu]`).

## Entscheidung
Dev-Profil und Linker: Klasse A (lokal), Klasse B wenn im Repo für alle. Abhängigkeiten
reduzieren: siehe dependencies.md. Nightly-Hebel nur als Hinweis im Report.

## Tests
Build auf allen unterstützten Plattformen (CI-Matrix laut ci-budget nur auf Tag/Dispatch).

## Quellen
- https://doc.rust-lang.org/cargo/guide/build-performance.html
- https://doc.rust-lang.org/cargo/reference/timings.html
- https://blog.rust-lang.org/2025/09/01/rust-lld-on-1.90.0-stable/
- https://nnethercote.github.io/perf-book/compile-times.html
