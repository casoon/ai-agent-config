# Profiling (Querschnitt)

Ziel: herausfinden, **wo** die Zeit oder der Speicher hingeht, bevor irgendetwas geändert wird.
Optimiert wird nur, was im Profil auftaucht (Schwelle: ≥ 5 % der Samples oder der Allokationen).

## Profil-Build
Profiling braucht Symbole, aber Release-Optimierung:
```toml
[profile.profiling]
inherits = "release"
debug = "line-tables-only"
```
`cargo build --profile profiling`. Profil-Änderungen sind im Repo Klasse A; ohne Auftrag
stattdessen `CARGO_PROFILE_RELEASE_DEBUG=line-tables-only cargo build --release` (Umgebungsvariable,
ändert keine Datei; **eigenes** `--target-dir`, damit das Release-Binary nicht überschrieben wird).

## Werkzeuge nach Plattform
| Zweck | macOS (Apple Silicon) | Linux | Windows |
|---|---|---|---|
| CPU-Sampling | `samply record <bin> …` | `samply`, `perf record -g`, `cargo flamegraph` | `samply` |
| Flamegraph-Datei | `cargo flamegraph` (dtrace, braucht `sudo`/`--root`) | `cargo flamegraph` (perf) | `cargo flamegraph` (Admin, ETW) |
| Heap / Allokationen | `dhat`-Crate, Instruments „Allocations“ | `dhat`-Crate, `valgrind --tool=dhat`, heaptrack | `dhat`-Crate |
| Spitzen-RSS | `/usr/bin/time -l` (Bytes) | `/usr/bin/time -v` (KiB) | hyperfine 2.x / Task-Manager |
| Instruktionen, Cache | Instruments „CPU Counters“ | `perf stat`, Callgrind, Gungraun | WPA |
| Async-Tasks | `tokio-console` | `tokio-console` | `tokio-console` |

samply öffnet das Ergebnis im Firefox Profiler (lokaler Server); `--save-only -o profile.json`
für die Ablage.

## DHAT-Crate (plattformunabhängig)
```toml
[features]
dhat-heap = ["dep:dhat"]
[dependencies]
dhat = { version = "0.3", optional = true }
```
```rust
#[cfg(feature = "dhat-heap")]
#[global_allocator]
static ALLOC: dhat::Alloc = dhat::Alloc;

fn main() {
    #[cfg(feature = "dhat-heap")]
    let _profiler = dhat::Profiler::new_heap();
    // …
}
```
`cargo run --profile profiling --features dhat-heap -- …` schreibt `dhat-heap.json`; ansehen im
DHAT-Viewer (`dh_view.html`, Link in der dhat-Doku). Die Dependency ist optional und nur Diagnose —
trotzdem eine Manifest-Änderung, also mit dem Nutzer abstimmen oder auf einem Wegwerf-Branch.

## tokio-console
Braucht `console-subscriber` im Binary und `RUSTFLAGS="--cfg tokio_unstable"`; nur in einem
Diagnose-Build, nie im Release.

## Gotchas
- Inlining verschmiert Zeit in Aufrufer; bei Unklarheit `debug = true` statt line-tables-only.
- Kurze Läufe (< 1 s) liefern zu wenige Samples — Eingabe vergrößern oder wiederholen.
- Im Profil erscheinen auch Startkosten (Config lesen, Logger); für Server die Lastphase isolieren.
- Profile enthalten Pfade und ggf. Argumente — nicht ungefragt teilen.

## Quellen
- https://nnethercote.github.io/perf-book/profiling.html
- samply: https://github.com/mstange/samply
- flamegraph: https://github.com/flamegraph-rs/flamegraph
- dhat: https://docs.rs/dhat
