# Binary-Größe (Nr. 30)

## Problem
Große Binaries verlängern Download, Installation, Start (Paging) und — bei Tauri — die
Paketgröße. Ursache meist Dependencies und Monomorphisierung, nicht der eigene Code.

## Erkennung
- `cargo bloat --release --crates` — Anteil je Crate; `cargo bloat --release -n 30` — größte
  Funktionen. (`cargo install cargo-bloat`.)
- `cargo llvm-lines --release` — generischer Code mit vielen Instanzen.
- `collect_baseline.py` misst die Dateigröße jedes Binaries.
- Tauri: Rust-Binary und Frontend-Assets getrennt betrachten (`src-tauri/target/release/bundle`).

## Hebel (Reihenfolge nach Risiko)
1. Ungenutzte Dependencies/Features (dependencies.md).
2. Generics entkoppeln (cpu-and-simd.md, Inner-Function-Trick), `dyn` an Stellen, die nicht heiß sind.
3. Profil: `lto`, `codegen-units = 1` (compiler-profiles.md).
4. `strip = "symbols"`, `opt-level = "s"`/`"z"`, `panic = "abort"` — Verhaltens-/Laufzeitkosten,
   Klasse C.
5. Nightly `-Zbuild-std` mit `panic_immediate_abort` — nur Hinweis, Klasse C.
- `upx` komprimiert, löst aber Antivirus-Fehlalarme aus und verschlechtert Start → nicht empfehlen.

## Messung
Dateigröße (Bytes) vor/nach im ausgelieferten Profil; bei `opt-level` s/z zusätzlich Laufzeit.
`cargo bloat` vor/nach als Beleg, welcher Anteil verschwunden ist.

## Risiken
Siehe Profil-Risiken. Messung im falschen Profil (release statt dist) ist der häufigste Fehler.

## Entscheidung
Für CLIs und Tauri: ab ~10 MB lohnt ein Blick; Hebel 1–3 Klasse A, 4–5 nur mit Begründung.

## Tests
Programm startet und Kernbefehle laufen im ausgelieferten Profil (Smoke-Test mit dem Binary).

## Quellen
- https://github.com/johnthagen/min-sized-rust
- https://github.com/RazrFalcon/cargo-bloat
