# Speicherallokationen (Nr. 3, 4, 5, 8)

## Problem
Viele kleine Heap-Allokationen: wachsende `Vec`/`String` ohne Kapazität, pro Iteration neu
angelegte Puffer, `format!` in Schleifen, Heap für Werte mit fester kleiner Größe.

## Erkennung
- Clippy: `slow_vector_initialization`, `format_push_string`, `format_collect`,
  `large_stack_arrays` (Gegenrichtung), `vec_init_then_push`.
- Grep: `Vec::new()`/`String::new()` vor einer Schleife mit bekannter Länge;
  `let mut buf = Vec::new()` / `String::new()` **innerhalb** einer Schleife;
  `format!(` und `.to_string()` in Schleifen; `collect::<Vec<_>>()` nur zum Weiterreichen.
- DHAT: „total blocks“ und Hotspots nach Allokationsstelle; Kurzlebige Blöcke mit hoher Anzahl
  sind die Kandidaten.

## Typische Ursachen
- Länge bekannt (`iter.len()`, `size_hint`, Dateigröße), aber nicht genutzt.
- Hilfsfunktion gibt `String` zurück statt in einen übergebenen `&mut String` zu schreiben.
- Kleine Vektoren (meist ≤ 8 Elemente) auf dem Heap.

## Vorher/Nachher
```rust
// vorher: neuer Puffer pro Zeile
for line in lines { let mut out = String::new(); render(line, &mut out); sink.write_all(out.as_bytes())?; }
// nachher: ein Puffer, geleert und wiederverwendet
let mut out = String::with_capacity(256);
for line in lines { out.clear(); render(line, &mut out); sink.write_all(out.as_bytes())?; }
```
```rust
// format! in Schleife → write! in bestehenden Puffer
use std::fmt::Write as _;
write!(out, "{key}={value};").unwrap();
```
- Feste kleine Größe: Array `[T; N]` oder `smallvec`/`arrayvec` (neue Dependency → Klasse B).

## Allocatoren (Nr. 8)
mimalloc oder jemalloc (`tikv-jemallocator`) per `#[global_allocator]` bringt bei
allokationslastigen, mehrthreadigen Programmen oft zweistellige Prozente, sonst wenig.
- Nur in Binaries setzen, nie in einer Library.
- Beide bauen C-Code (Build-Zeit, Cross-Compile, Toolchain auf Windows prüfen); jemalloc
  unterstützt MSVC nicht.
- Erst die Allokationen selbst reduzieren, dann Allocator messen; Klasse B.

## Messung
DHAT-Vergleich (Blöcke, Bytes, Peak), Spitzen-RSS (`collect_baseline.py`), hyperfine.
Allocator: A/B auf mehreren realistischen Eingaben, auch Peak-RSS (mimalloc kann ihn erhöhen).

## Risiken
- Zu große `with_capacity`-Schätzung erhöht Peak-RAM; obere Grenze setzen.
- Wiederverwendete Puffer behalten ihre Maximalgröße; bei langlebigen Servern ggf. `shrink_to`.
- Stack-Arrays über einige KiB → Stacküberlauf in Threads mit kleinem Stack (Tokio-Worker 2 MiB).

## Entscheidung
`with_capacity` und Puffer-Wiederverwendung im Hotpath: Klasse A, umsetzen und messen.
Neue Crates (smallvec, Allocator): nur mit Messung, die mindestens ~5 % End-to-End zeigt.

## Tests
Bestehende Tests; bei Puffer-Wiederverwendung prüfen, dass kein Rest aus der Vorrunde stehen bleibt
(Test mit zwei Durchläufen unterschiedlicher Länge).

## Quellen
- https://nnethercote.github.io/perf-book/heap-allocations.html
- https://nnethercote.github.io/perf-book/build-configuration.html#alternative-allocators
- dhat-Crate: https://docs.rs/dhat
