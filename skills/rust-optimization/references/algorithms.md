# Algorithmen und Iteratoren (Nr. 9, 12)

## Problem
Quadratische oder schlechtere Laufzeit, die bei Testdaten nicht auffällt; Zwischenergebnisse, die
nur gesammelt werden, um sofort wieder iteriert zu werden.

## Erkennung
- Verschachtelte Schleifen über dieselbe oder zwei wachsende Collections; `contains`, `position`,
  `find`, `retain`, `remove(0)` oder `insert(0, …)` **in** einer Schleife über `Vec`.
- `sort` innerhalb einer Schleife; wiederholtes Neuberechnen derselben Werte.
- String-Aufbau mit `+` oder `insert_str(0, …)` in Schleifen.
- Clippy: `needless_collect`, `iter_overeager_cloned`, `manual_memcpy`, `extend_with_drain`,
  `iter_nth`, `unnecessary_fold`, `manual_retain`.
- `.collect::<Vec<_>>()` gefolgt von `.iter()`, `.len()`, `.is_empty()` oder einem einzigen `for`.
- Skalierungstest: Laufzeit bei Eingabe n, 2n, 4n messen. Faktor ~4 pro Verdopplung = quadratisch.

## Typische Ursachen
Deduplizierung per `Vec::contains`, Join zweier Listen per Doppelschleife, Queue als `Vec` mit
`remove(0)`, lineare Suche, wo sortiert + `binary_search` oder ein Index reicht.

## Vorher/Nachher
```rust
// O(n²)
let mut seen = Vec::new();
for x in input { if !seen.contains(&x) { seen.push(x); } }
// O(n)
let mut seen = HashSet::with_capacity(input.len());
let unique: Vec<_> = input.into_iter().filter(|x| seen.insert(x.clone())).collect();
```
```rust
// vorher
let names: Vec<_> = items.iter().map(|i| &i.name).collect();
let n = names.len();
// nachher
let n = items.len();
```
`Vec` als Queue → `VecDeque`; `remove(i)` ohne Ordnungsbedarf → `swap_remove(i)`.

## Messung
Skalierungsreihe (n, 2n, 4n, 8n) mit Criterion `BenchmarkGroup` oder hyperfine mit
`--parameter-list`. Ein Algorithmuswechsel muss die Steigung ändern, nicht nur den Absolutwert.

## Risiken
Andere Reihenfolge (HashSet statt Vec) kann Ausgaben ändern — Determinismus ist bei CLI-Ausgaben,
Reports und Snapshots oft Anforderung → `IndexSet`/sortieren oder Reihenfolge separat merken.
Bei kleinem n (< ~32) sind lineare Scans oft schneller als Hashing.

## Entscheidung
Komplexitätsreduktion bei realistisch großem n: hoher Nutzen, meist Klasse A/B. Bei garantiert
kleinem n stehen lassen.

## Tests
Property-Test oder Vergleich alt/neu auf zufälligen Eingaben (alte Implementierung als Test-Orakel
behalten, bis die neue verifiziert ist); Reihenfolge explizit prüfen.

## Quellen
- https://nnethercote.github.io/perf-book/iterators.html
