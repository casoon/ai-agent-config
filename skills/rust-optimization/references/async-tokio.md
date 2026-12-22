# Async und Tokio (Nr. 18, 19)

## Problem
Blockierender oder CPU-lastiger Code in einem Future hält einen Worker-Thread fest; alle anderen
Tasks auf ihm warten. Unbegrenztes Spawnen erzeugt Speicherspitzen und überlastet Gegenstellen.

## Erkennung
- Grep in `async fn` und `async`-Blöcken: `std::fs::`, `std::thread::sleep`, `std::net::`,
  `std::process::Command` (statt `tokio::process`), `reqwest::blocking`, synchrone DB-Treiber
  (`rusqlite`, `postgres` ohne `tokio-`), große `serde_json::from_str`/Hashing/Kompression.
- `std::sync::Mutex`-Guard über `.await` gehalten: Clippy `await_holding_lock`; mit
  `tokio::sync::Mutex` ist das erlaubt, aber teuer.
- `tokio::spawn` in einer Schleife über unbegrenzte Eingabe (URLs, Dateien, Anfragen) ohne
  `Semaphore`, `buffer_unordered(n)` oder `JoinSet`-Grenze.
- `spawn_blocking` in einer Schleife: Tokio begrenzt den Blocking-Pool standardmäßig auf 512
  Threads — das ist keine sinnvolle Parallelitätsgrenze.
- Clippy: `unused_async`, `large_futures`.
- Laufzeit: `tokio-console` zeigt Tasks mit langen „busy“-Zeiten ohne Yield und Warnungen
  zu lang laufenden Polls.

## Vorher/Nachher
```rust
// vorher: blockiert einen Worker
async fn load(p: &Path) -> Result<Cfg> { Ok(toml::from_str(&std::fs::read_to_string(p)?)?) }
// nachher
async fn load(p: &Path) -> Result<Cfg> { let s = tokio::fs::read_to_string(p).await?; Ok(toml::from_str(&s)?) }
```
```rust
// CPU-lastig: auslagern, Ergebnis abwarten
let digest = tokio::task::spawn_blocking(move || hash_file(&path)).await??;
```
```rust
// Begrenzte Parallelität
use futures::{stream, StreamExt};
let results: Vec<_> = stream::iter(urls).map(|u| fetch(&client, u)).buffer_unordered(16).collect().await;
```
oder `Arc<Semaphore>` mit `acquire_owned()` pro gespawntem Task.

## Weitere Hebel
- Runtime-Wahl: Ein MCP-Server über stdio braucht selten `multi_thread`; `current_thread`
  spart Threads und Startzeit. Messen, nicht annehmen.
- Ein `reqwest::Client` pro Prozess (Connection-Pool), nicht pro Anfrage.
- `tokio` mit `features = ["full"]` → nur benötigte Features (Build-Zeit, siehe dependencies.md).
- Zeitlimits (`tokio::time::timeout`) verhindern, dass hängende Gegenstellen Tasks ansammeln.

## Messung
Latenz-Perzentile (p50/p95/p99) unter Last statt Mittelwert; Peak-RSS; `tokio-console`
(braucht `console-subscriber` und `RUSTFLAGS="--cfg tokio_unstable"` — nur Diagnose-Build).

## Risiken
`spawn_blocking`-Tasks lassen sich nicht abbrechen. Begrenzung zu niedrig → Durchsatzverlust.
`current_thread` blockiert komplett, sobald irgendwo doch blockiert wird.

## Entscheidung
Blockierendes I/O im Async-Pfad entfernen: Klasse A. Begrenzung einführen: Klasse A/B
(Wert messen). Runtime-Wechsel: Klasse B.

## Tests
Test mit vielen gleichzeitigen Anfragen, der die Begrenzung beweist (Zähler im Mock); Timeout-Test.

## Quellen
- https://docs.rs/tokio/latest/tokio/task/fn.spawn_blocking.html
- https://tokio.rs/tokio/topics/bridging
- https://ryhl.io/blog/async-what-is-blocking/
- tokio-console: https://github.com/tokio-rs/console
