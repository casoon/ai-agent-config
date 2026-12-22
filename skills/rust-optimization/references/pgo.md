# Profile-Guided Optimization (Nr. 26)

## Problem
Der Compiler optimiert ohne Wissen darüber, welche Zweige und Funktionen tatsächlich heiß sind.
PGO liefert dieses Wissen aus echten Läufen; typische Gewinne bei verzweigungsreichem Code
(Parser, Compiler, Interpreter, Analyzer) 5–20 %, bei numerischem Code wenig.

## Voraussetzungen
- `rustup component add llvm-tools-preview` (liefert `llvm-profdata`).
- Ein **repräsentativer Trainingslauf**, reproduzierbar per Skript. Ohne ihn kein PGO — ein
  schlechter Trainingslauf optimiert für den falschen Pfad.
- `cargo-pgo` (`cargo install cargo-pgo`) automatisiert die Schritte.

## Ablauf mit cargo-pgo
```bash
cargo pgo build                       # instrumentiertes Binary
./target/<triple>/release/<bin> …     # Trainingslauf(e) mit realistischen Eingaben
cargo pgo optimize                    # Build mit Profildaten
```
Optional BOLT (Linux, x86_64/aarch64): `cargo pgo bolt build --with-pgo` etc.; Details in der
cargo-pgo-Doku. Manuell: `-Cprofile-generate=<dir>`, `llvm-profdata merge`, `-Cprofile-use=<file>`.

## Messung
A/B: gleiches Profil mit und ohne PGO, gemessen auf **anderen** Eingaben als den
Trainingsdaten (sonst Überanpassung). hyperfine, Median, mehrere Eingaben.

## Risiken
- Build-Pipeline wird zweistufig und braucht den Trainingslauf in CI/Release (Laufzeit, Minuten —
  siehe Skill ci-budget). Cross-Compiling erschwert den Trainingslauf.
- `llvm-profdata` muss zur LLVM-Version von rustc passen (llvm-tools-preview derselben Toolchain).
- Veraltete Profile nach Codeänderungen bringen weniger, schaden aber selten.

## Entscheidung
Erst nach Profil-, LTO- und Algorithmus-Optimierung. Nur bei CPU-gebundenen, verzweigungsreichen
Programmen mit stabiler Workload. In die Release-Pipeline: Klasse C (Freigabe).

## Tests
Testsuite gegen das PGO-Binary laufen lassen (`cargo pgo test` bzw. Integrationstests gegen das
Binary).

## Quellen
- https://doc.rust-lang.org/rustc/profile-guided-optimization.html
- https://github.com/Kobzol/cargo-pgo
