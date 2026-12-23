# Collections und Hashing (Nr. 10, 11)

## Problem
Falsche Collection für das Zugriffsmuster; doppelte Lookups; teurer Default-Hasher in
Hotpaths mit vertrauenswürdigen Schlüsseln.

## Erkennung
- Clippy: `map_entry`, `manual_entry` (je nach Version), `or_fun_call`, `iter_kv_map`.
- Grep: `contains_key(` gefolgt von `insert(`/`get(`/`get_mut(` mit gleichem Schlüssel;
  `get(&k).is_some()`; `BTreeMap` ohne geordnete Iteration oder Range-Abfrage;
  `HashMap<String, _>` mit `.get(&s.to_string())` (Lookup allokiert).
- Profil: `core::hash::sip::Hasher` bzw. `hash_one`/`make_hash` mit spürbarem Anteil.

## Auswahl
| Muster | Collection |
|---|---|
| Index-Zugriff, Push am Ende | `Vec` |
| Queue / Push und Pop an beiden Enden | `VecDeque` |
| Lookup nach Schlüssel | `HashMap` |
| Geordnete Iteration, Range | `BTreeMap` |
| Einfügereihenfolge + Lookup | `indexmap` (Dependency) |
| Wenige Elemente (< ~16), selten geändert | sortierter `Vec` + `binary_search` oder linear |
| Dichte kleine Integer-Schlüssel | `Vec<Option<T>>` statt Map |
| Priorität | `BinaryHeap` |

## Vorher/Nachher
```rust
// zwei Lookups
if !map.contains_key(&k) { map.insert(k.clone(), 0); }
*map.get_mut(&k).unwrap() += 1;
// einer
*map.entry(k).or_insert(0) += 1;
```
Lookup ohne Allokation: `HashMap<String, V>` lässt sich mit `&str` abfragen (`map.get(name)`),
kein `to_string()` nötig.

## Hasher
- Std nutzt SipHash-1-3 mit Zufallsschlüssel: HashDoS-resistent, für kurze Schlüssel langsam.
- Alternativen (`rustc-hash`/FxHash, `foldhash`, `ahash`) über `HashMap::with_hasher` bzw.
  Typalias. **Nur** wenn kein Angreifer die Schlüssel bestimmt (siehe SKILL.md-Gotcha). Für
  Netzwerk-, HTTP-, MCP- oder Dateinamen aus Fremdquellen bleibt der Std-Hasher.
- FxHash ist für Integer-Schlüssel sehr schnell, für bestimmte Muster (Vielfache von 2^k) anfällig
  für Kollisionen — mit realistischen Daten messen.

## Messung
Criterion auf dem Hotpath mit realer Schlüsselverteilung; Gesamtlauf mit hyperfine.

## Risiken
Ordnung ändert sich (BTreeMap → HashMap) → Ausgaben/Snapshots; neue Dependency (indexmap, Hasher).

## Entscheidung
Entry-API, Lookup ohne Allokation: Klasse A. Hasher-Wechsel, Collection-Wechsel mit
Ordnungsfolgen: Klasse B mit Sicherheitsabwägung im Report.

## Tests
Bei Ordnungswechsel: Test, der die Ausgabereihenfolge festhält.

## Quellen
- https://nnethercote.github.io/perf-book/hashing.html
- https://doc.rust-lang.org/std/collections/index.html#when-should-you-use-which-collection
