# Serialisierung (Nr. 22)

## Problem
JSON/TOML/YAML über Umwege: erst `serde_json::Value`, dann in Structs; Strings, die beim
Deserialisieren kopiert werden; Re-Serialisierung unveränderter Daten; zu großes Format.

## Erkennung
- `serde_json::from_str::<Value>` gefolgt von `from_value`/manuellem Feldzugriff → direkt in Typ.
- `from_reader` auf `File` ohne `BufReader` (sehr langsam), oder `from_reader` wo die Daten schon
  als `&[u8]`/`&str` vorliegen (`from_slice` ist schneller).
- Structs mit `String`-Feldern, die nur gelesen werden → `&'a str`/`Cow<'a, str>` mit
  `#[serde(borrow)]`.
- `to_string_pretty` in Hotpaths (MCP-Antworten, Logs).
- MCP/Tauri-IPC: große Payloads pro Aufruf; dieselben Daten mehrmals übertragen.
- Profil: viel Zeit in `serde_json::de::…`/`ser::…` oder in `Value`-Drop.

## Vorher/Nachher
```rust
// vorher
let v: Value = serde_json::from_str(&s)?;
let name = v["name"].as_str().unwrap().to_string();
// nachher
#[derive(Deserialize)] struct Msg<'a> { #[serde(borrow)] name: Cow<'a, str> }
let m: Msg = serde_json::from_str(&s)?;
```
```rust
// Datei
let cfg: Cfg = serde_json::from_reader(BufReader::new(File::open(p)?))?;
// oder, wenn klein: fs::read + from_slice (meist schneller als from_reader)
```
- Nicht benötigte Felder nicht deklarieren — serde überspringt sie günstig (kein
  `deny_unknown_fields` erzwingen, wenn nicht nötig).
- `#[serde(skip_serializing_if = "Option::is_none")]` verkleinert Ausgaben.
- Interne Caches/IPC zwischen eigenen Komponenten: binäres Format (`postcard`, `bincode`) statt
  JSON — neue Dependency, Klasse B.
- Schnellere JSON-Crates (`simd-json`, `sonic-rs`): Klasse B, oft `unsafe` intern, API weicht ab.

## Messung
Criterion mit realistischen Nutzlasten (klein, typisch, groß); Peak-RSS; bei MCP Latenz pro
Tool-Aufruf.

## Risiken
`#[serde(borrow)]` funktioniert nicht mit `from_reader` (keine geliehenen Daten) und nicht, wenn
der Eingabestring Escapes enthält → `Cow` statt `&str` verwenden. Formatwechsel betrifft
Kompatibilität gespeicherter Daten; JSON-Schemas von MCP-Tools sind öffentliche API.

## Entscheidung
`Value`-Umweg entfernen, `from_slice`, `BufReader`: Klasse A. Borrowing in Typen: Klasse A
(intern) bzw. API-Frage (öffentlich). Formatwechsel, neue Crates: Klasse B.

## Tests
Roundtrip-Tests (serialisieren → deserialisieren → gleich); Escapes in Strings; unbekannte Felder.

## Quellen
- https://serde.rs/lifetimes.html
- https://docs.rs/serde_json
