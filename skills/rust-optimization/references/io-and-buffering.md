# I/O: Puffern, Bündeln, Streamen (Nr. 21)

## Problem
Ein Systemaufruf pro kleinem Lese-/Schreibvorgang, ganze Dateien im Speicher, Einzelabfragen
gegen Datenbank oder Netz, wo Batches gingen.

## Erkennung
- `File::open` ohne `BufReader`, `File::create` ohne `BufWriter`, `stdout()` in Schleifen
  (jeder `println!` sperrt stdout und ist bei Pipes zeilengepuffert).
- `read_to_string` / `fs::read` auf Dateien beliebiger Größe; `lines()` mit neuer `String` pro
  Zeile (→ `read_line` in einen wiederverwendeten Puffer).
- SQL in Schleifen (N+1), Inserts ohne Transaktion, ein HTTP-Client pro Anfrage.
- `strace -c` (Linux) bzw. `dtruss` (macOS, SIP-abhängig) zeigt Syscall-Zahlen.

## Vorher/Nachher
```rust
// vorher: println! pro Zeile
for r in &rows { println!("{r}"); }
// nachher: einmal sperren, gepuffert schreiben
let mut out = BufWriter::new(std::io::stdout().lock());
for r in &rows { writeln!(out, "{r}")?; }
out.flush()?;
```
```rust
// Zeilen ohne Allokation pro Zeile
let mut reader = BufReader::new(File::open(p)?);
let mut line = String::new();
while reader.read_line(&mut line)? != 0 { handle(&line); line.clear(); }
```
- Datenbank: Batch-Insert / `COPY` (Postgres) / eine Transaktion um viele Inserts (SQLite: oft
  100× schneller); Connection-Pool statt Verbindungsaufbau pro Abfrage; Streaming
  (`fetch` statt `fetch_all`) bei großen Ergebnissen.
- Dateibäume: `ignore`/`walkdir` einmal laufen lassen, Ergebnisse cachen statt mehrfach scannen.
- `mmap` (memmap2) für große Dateien mit Zufallszugriff: `unsafe`-API → Klasse C.

## Messung
hyperfine auf realen Datenmengen; Peak-RSS beim Wechsel auf Streaming; Syscall-Zählung.
Bei DB: Abfragen pro Vorgang zählen (Log der Treiber) vor/nach.

## Risiken
`BufWriter` ohne `flush()` verliert Fehler beim Drop (Fehler werden verschluckt) → explizit flushen.
Batches ändern Fehlergranularität (ein fehlerhafter Datensatz bricht den Batch). Pufferung von
stdout bei interaktiven Programmen verzögert Ausgaben.

## Entscheidung
Puffern und stdout-Lock: Klasse A. Batch/Transaktion: Klasse A/B je nach Fehlerverhalten.
Streaming statt Vollladen: Klasse B, wenn sich Signaturen ändern.

## Tests
Ausgabe vor/nach byte-identisch (Hash); Fehlerpfad (Schreibfehler, abgebrochener Batch).

## Quellen
- https://nnethercote.github.io/perf-book/io.html
