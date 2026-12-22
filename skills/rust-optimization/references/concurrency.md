# Nebenläufigkeit und Parallelisierung (Nr. 17, 20)

## Problem
Threads warten aufeinander (Lock-Contention, False Sharing) oder CPU-lastige Arbeit läuft
sequenziell, obwohl die Elemente unabhängig sind.

## Erkennung
- `Mutex<HashMap<…>>`/`RwLock` als globaler Zustand, auf den jeder Request schreibt.
- Lock-Guard lebt über teure Arbeit (I/O, Serialisierung, Logging): Clippy
  `significant_drop_tightening`, `await_holding_lock`.
- Profil: viel Zeit in `parking_lot`/`pthread_mutex`/`futex`, niedrige CPU-Auslastung trotz Last.
- Sequenzielle `for`/`map` über tausende unabhängige Elemente mit spürbarer Arbeit pro Element
  (Parsen, Hashen, Analysieren von Dateien).

## Vorher/Nachher
```rust
// vorher: Lock über die ganze Arbeit
let mut cache = cache.lock().unwrap();
let v = compute(&key);           // teuer, unter Lock
cache.insert(key, v);
// nachher: Lock nur für den Zugriff
let v = compute(&key);
cache.lock().unwrap().insert(key, v);
```
- Lesen ≫ Schreiben: `RwLock` oder Snapshot per `Arc` austauschen (`arc-swap`, Dependency).
- Zähler: `AtomicU64` statt `Mutex<u64>`.
- Sharding: N Maps nach Hash des Schlüssels statt einer.
- Daten-Parallelität mit rayon:
  ```rust
  use rayon::prelude::*;
  let reports: Vec<_> = files.par_iter().map(|f| analyze(f)).collect();
  ```
  Reihenfolge bleibt bei `collect` erhalten.

## Wann sich Parallelisieren lohnt
Arbeit pro Element ≥ einige Mikrosekunden und n groß; sonst übersteigt der Overhead den Gewinn.
Amdahl: Ist nur die Hälfte parallelisierbar, ist 2× die Obergrenze. I/O-gebundene Arbeit gehört
in Async oder einen begrenzten Thread-Pool, nicht in rayon.

## Messung
hyperfine mit `RAYON_NUM_THREADS=1` vs. Standard (zeigt den echten Parallelgewinn);
CPU-Auslastung (`time` user vs. real). Lock-Contention: Profil (samply) unter realistischer Last.

## Risiken
- Nichtdeterministische Ausgaben (Reihenfolge von Logs, `for_each` mit Seiteneffekten).
- rayon in einem Tokio-Worker blockiert diesen → per `spawn_blocking` oder Kanal übergeben.
- Mehr Peak-RAM (alle Elemente gleichzeitig in Arbeit).
- rayon ist eine neue Dependency → Klasse B.

## Entscheidung
Lock-Scope verkleinern: Klasse A. Parallelisierung, Sharding, neue Sync-Crates: Klasse B mit
Messung auf Maschinen mit wenig Kernen (CI, ältere Laptops) und vielen.

## Tests
Ausgaben deterministisch? Test, der Ergebnis seriell und parallel vergleicht. Bei Locks:
Stresstest mit mehreren Threads, `loom` nur für eigene Sync-Primitive.

## Quellen
- https://docs.rs/rayon
- https://marabos.nl/atomics/ (Rust Atomics and Locks)
