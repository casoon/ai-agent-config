# Memory-Layout und Cache-Lokalität (Nr. 6, 14)

## Problem
Große Typen kosten bei jedem Move, Clone und jeder Kopie in Collections; verstreute Daten
erzeugen Cache-Misses. Häufigster Fall in Rust: ein Enum ist so groß wie seine größte Variante.

## Erkennung
- Clippy: `large_enum_variant`, `large_types_passed_by_value`, `large_futures` (Async-Variante).
- Größen ausgeben: Test mit `assert!(std::mem::size_of::<Token>() <= 24)` oder
  `RUSTFLAGS=-Zprint-type-sizes cargo +nightly build` (nightly, nur Diagnose).
- Vektoren von Structs, von denen der Hotpath nur ein oder zwei Felder liest (AoS-Kandidat).
- `Vec<Box<T>>` oder verlinkte Strukturen (`LinkedList`, Baum aus `Box`) im Hotpath.

## Typische Ursachen
- Eine seltene Enum-Variante trägt einen großen Payload (z. B. `[u8; 256]`, ganzes Struct).
- `String` (24 Byte) wo `Box<str>` (16) oder ein Index in eine Interner-Tabelle (4) reicht.
- Rust ordnet Felder in `repr(Rust)` selbst um; Padding ist selten das Problem — die Größe der
  Felder ist es. Manuelles Umsortieren bringt nur bei `#[repr(C)]` etwas.

## Vorher/Nachher
```rust
// vorher: jedes Token 280 Byte groß, weil eine Variante groß ist
enum Token { Ident(String), Num(f64), Blob([u8; 256]) }
// nachher: seltene große Variante boxen → Token 24 Byte
enum Token { Ident(String), Num(f64), Blob(Box<[u8; 256]>) }
```
SoA statt AoS, wenn eine Schleife nur ein Feld braucht:
```rust
struct Particles { x: Vec<f32>, y: Vec<f32>, mass: Vec<f32> } // statt Vec<Particle>
```

## Messung
`size_of` vor/nach als Test festschreiben; hyperfine/Criterion für die Laufzeit; Peak-RSS bei
großen Collections. Cache-Misses: unter Linux `perf stat -e cache-misses`, auf macOS nicht direkt
(Instruments „CPU Counters“).

## Risiken
SoA verteilt Invarianten über mehrere Vektoren (gleiche Länge!) und macht Code schwerer lesbar;
nur bei klar belegtem Hotspot. `Box` in Enum fügt eine Allokation für die seltene Variante hinzu.

## Entscheidung
Enum-Größe: Klasse A, wenn die große Variante selten ist. SoA, Interning: Klasse B, nur in
datenintensiven Projekten (Analyse/Backtesting, Parser mit Millionen Elementen).

## Tests
`const _: () = assert!(std::mem::size_of::<Token>() <= 24);` als Regressionsschutz.

## Quellen
- https://nnethercote.github.io/perf-book/type-sizes.html
