# Release-Profil, LTO, Codegen-Units, Zielarchitektur (Nr. 23, 24, 25)

## Problem
Das Release-Profil steht auf Standard oder wurde aus einem Blog kopiert, ohne dass jemand
gemessen hat, was es Laufzeit, Binary-Größe und Build-Zeit kostet.

## Standardwerte `release` (Cargo)
`opt-level = 3`, `debug = false`, `lto = false` (= Thin-LTO nur innerhalb einer Crate),
`codegen-units = 16`, `incremental = false`, `panic = "unwind"`,
`strip = "debuginfo"` (seit Cargo 1.77, wenn `debug` aus ist).

## Erkennung
`scripts/build_audit.py` liest Root-Profile, Member-Profile (wirkungslos), `.cargo/config.toml`
und `RUSTFLAGS`. Zusätzlich: Gibt es ein eigenes Distributionsprofil (`[profile.dist]`) und nutzt
die Release-Pipeline es (`cargo build --profile dist`, cargo-dist, Tauri-Build)?

## Kandidaten (je einzeln messen)
| Einstellung | Wirkung | Kosten |
|---|---|---|
| `lto = "thin"` | oft 0–10 % Laufzeit, kleineres Binary | moderat mehr Build-Zeit |
| `lto = "fat"` (`true`) | oft etwas mehr als thin | deutlich mehr Build-Zeit, viel RAM beim Linken |
| `codegen-units = 1` | bessere Optimierung, kleineres Binary | Release-Build serialisiert, langsamer |
| `opt-level = "s"`/`"z"` | kleineres Binary | Laufzeit meist schlechter |
| `panic = "abort"` | kleiner, minimal schneller | kein Unwinding — Verhaltensänderung (Klasse C) |
| `strip = "symbols"` | kleiner | keine Symbole in Backtraces (Klasse C bei Fehlerberichten von Nutzern) |
| `debug = "line-tables-only"` | Backtraces mit Zeilen | größeres Binary, nur für Profiling-Profil |

Muster: Laufzeit- und Größenprofil vom Alltagsbuild trennen.
```toml
[profile.release]          # bleibt schnell zu bauen für lokale Arbeit
[profile.dist]             # das, was ausgeliefert wird
inherits = "release"
lto = "thin"
codegen-units = 1
[profile.profiling]        # für samply/flamegraph
inherits = "release"
debug = "line-tables-only"
```

## target-cpu (Nr. 25)
- `-C target-cpu=native` nur für Binaries, die auf genau dieser Maschine laufen (eigene Tools,
  lokale Analysen). Für Releases höchstens eine bewusst gewählte Mindest-CPU
  (`x86-64-v2`/`-v3`) mit dokumentierter Anforderung — oder Laufzeit-Dispatch
  (`is_x86_feature_detected!`). Klasse C.
- Profitiert nur Code, den LLVM vektorisieren kann; erst prüfen, ob der Hotpath überhaupt
  vektorisierbar ist (cpu-and-simd.md).

## Messung
Für jede Variante: `collect_baseline.py --label lto-thin --profile <p> --build-time --cmd …`,
dann `compare_results.py`. Zusammen bewerten: Laufzeit, Binary-Größe, **Clean- und
Release-Build-Zeit**. Eine Einstellung, die 2 % Laufzeit bringt und die Release-Build-Zeit
verdoppelt, ist für ein Tool mit täglichen Releases ein schlechter Tausch.

## Risiken
Profile in Member-Manifests werden ignoriert. Profile aus Dependencies gelten nie.
`[profile.release.package."*"]` wirkt nur auf Dependencies. `panic = "abort"` gilt nicht für
`cargo test`-Builds der Tests selbst; Verhaltensunterschiede tauchen erst im Release auf.

## Entscheidung
`lto`/`codegen-units` in einem Distributionsprofil: Klasse A, wenn gemessen. `panic`, `strip`,
`target-cpu`, `opt-level` z/s: Klasse C, nur mit Begründung und Freigabe.

## Tests
`cargo test --profile <p>` falls Optimierungsstufe Verhalten berührt (Floating-Point-Snapshots,
Overflow-Checks: `overflow-checks` ist in Release aus).

## Quellen
- https://doc.rust-lang.org/cargo/reference/profiles.html
- https://nnethercote.github.io/perf-book/build-configuration.html
