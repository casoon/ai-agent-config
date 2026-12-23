# CPU: Bounds Checks, Vektorisierung, Inlining, Monomorphisierung (Nr. 13, 15, 16)

## Problem
Der Compiler kann Schleifen nicht vektorisieren oder Prüfungen nicht entfernen, weil er Indizes
oder Längen nicht beweisen kann; Generics erzeugen viel Code (Build-Zeit, I-Cache), fehlendes
Inlining über Crate-Grenzen verhindert Optimierungen.

## Erkennung
- Index-Schleifen `for i in 0..n { a[i] … b[i] }` im Hotpath; Clippy `needless_range_loop`.
- Assembly: `cargo asm --lib <pfad::fn>` (cargo-show-asm) und nach `panic_bounds_check` suchen;
  vektorisierter Code zeigt SIMD-Register (`xmm/ymm` auf x86, `v0.4s`/`q0` auf aarch64).
- `cargo llvm-lines --release | head -30`: Funktionen mit vielen Kopien = Monomorphisierungslast.
- Kleine, heiße Funktionen aus einer anderen Crate ohne `#[inline]` und ohne LTO.

## Vorher/Nachher
```rust
// Bounds Check pro Element
for i in 0..n { out[i] = a[i] + b[i]; }
// Längen einmal festlegen → Prüfungen entfallen, Schleife vektorisierbar
let (a, b, out) = (&a[..n], &b[..n], &mut out[..n]);
for ((o, x), y) in out.iter_mut().zip(a).zip(b) { *o = x + y; }
```
- `assert!(i < v.len())` vor einer Schleife kann nachfolgende Prüfungen entfernen.
- `chunks_exact(8)` statt `chunks(8)` gibt dem Compiler eine feste Breite (Rest über `remainder()`).
- Gleitkomma-Reduktionen (Summe) vektorisiert LLVM nicht automatisch (Assoziativität) →
  mehrere Akkumulatoren manuell oder explizites SIMD.
- Monomorphisierung: generischen Rumpf in eine nicht-generische innere Funktion auslagern:
  ```rust
  pub fn load<P: AsRef<Path>>(p: P) -> io::Result<Data> { fn inner(p: &Path) -> io::Result<Data> { … } inner(p.as_ref()) }
  ```
- `#[inline]` auf kleinen öffentlichen Funktionen einer Library, die in Hotpaths anderer Crates
  laufen; `#[inline(always)]` nur mit Messung.

## Explizites SIMD
`std::simd` (portable SIMD) ist nightly-only → Klasse C. `std::arch` + `is_x86_feature_detected!`
mit Laufzeit-Dispatch ist stabil, aber `unsafe` → Klasse C. Erst Autovektorisierung ausreizen.

## Messung
Criterion/Divan für die Funktion; Gungraun (Linux) für Instruktionszahlen, die rauschfrei sind;
Assembly-Diff vor/nach als Beleg, dass Prüfungen bzw. Vektorisierung wirklich da sind.

## Risiken
`get_unchecked` ist `unsafe` (Klasse C). `#[inline(always)]` überall bläht Code und Build-Zeit.
Explizites SIMD bindet an Architekturen — Fallback-Pfad und Tests auf beiden Pfaden nötig.

## Entscheidung
Iterator-/Slice-Umbau im belegten Hotpath: Klasse A. Inner-Function-Trick bei hohem
`llvm-lines`-Anteil: Klasse A (Build-Zeit/Binary-Größe). SIMD: nur mit Freigabe.

## Tests
Bestehende Tests plus Grenzfälle (Länge 0, 1, nicht durch Chunkgröße teilbar).

## Quellen
- https://nnethercote.github.io/perf-book/bounds-checks.html
- https://nnethercote.github.io/perf-book/inlining.html
- cargo-show-asm: https://github.com/pacak/cargo-show-asm
- cargo-llvm-lines: https://github.com/dtolnay/cargo-llvm-lines
