# Benchmarking (Querschnitt)

## Welche Ebene
| Ebene | Werkzeug | Wofür |
|---|---|---|
| Gesamtprogramm (CLI) | hyperfine (`collect_baseline.py --cmd`) | Ergebnis, das Nutzer spüren — **immer** |
| Funktion, statistisch | Criterion | Hotspot-Iteration mit Konfidenzintervallen |
| Funktion, leichtgewichtig | Divan | schnelle Benches, Allokationszählung, generische Parameter |
| Instruktionszahl | Gungraun (früher iai-callgrind) | rauscharm, CI-tauglich; nur Linux (Valgrind) |
| Server-Latenz | eigenes Lastskript, `oha`/`wrk` | p50/p95/p99 unter Last |

Vergleiche gegen Konkurrenzprodukte und Zahlen für README/Doku: Skill cli-benchmark.

## Criterion
```toml
[dev-dependencies]
criterion = "0.5"   # Version vor dem Eintrag prüfen
[[bench]]
name = "parse"
harness = false
```
```rust
use criterion::{criterion_group, criterion_main, Criterion};
use std::hint::black_box;
fn bench(c: &mut Criterion) {
    let input = include_str!("../tests/fixtures/large.json");
    c.bench_function("parse_large", |b| b.iter(|| parse(black_box(input))));
}
criterion_group!(benches, bench);
criterion_main!(benches);
```
Vorher/Nachher: `cargo bench --bench parse -- --save-baseline before`, ändern,
`cargo bench --bench parse -- --baseline before`.

## Divan
```rust
fn main() { divan::main(); }
#[divan::bench(args = [100, 10_000])]
fn parse(n: usize) -> Data { parse(&make_input(n)) }
```
`[[bench]] harness = false` wie bei Criterion. Mit `divan::AllocProfiler` als Global-Allocator im
Bench zählt Divan Allokationen.

## Gungraun (Linux)
Library `gungraun` als Dev-Dependency, Runner `gungraun-runner` per `cargo install` in **derselben
Version**; braucht Valgrind. Auf macOS nicht lauffähig — dort Criterion/Divan nutzen.

## Messdisziplin
- `std::hint::black_box` um Eingaben und Ergebnisse, sonst optimiert der Compiler die Arbeit weg.
- Realistische Eingaben aus Fixtures, mehrere Größen (klein/typisch/groß).
- Gleiche Maschine, Netzteil an, keine anderen schweren Prozesse (`uptime`); Vergleiche nur
  zwischen Läufen derselben Sitzung.
- Ergebnis: Median und Streuung; Unterschied innerhalb der Streuung = kein Unterschied.
- Bench-Code gehört ins Repo, wenn er die Optimierung schützt (Regressionstest); sonst auf einem
  Wegwerf-Branch. Neue Dev-Dependency → mit dem Nutzer abstimmen.
- Benchmarks nicht in CI privater Repos (ci-budget); Gungraun-Instruktionszahlen wären die
  Ausnahme, wenn ausdrücklich gewünscht.

## Quellen
- https://bheisler.github.io/criterion.rs/book/
- https://github.com/nvzqz/divan
- https://github.com/gungraun/gungraun
- https://github.com/sharkdp/hyperfine
- https://microsoft.github.io/rust-guidelines/guidelines/performance/
