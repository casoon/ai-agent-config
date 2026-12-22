# Ownership und Borrowing (Nr. 1, 2, 7)

## Problem
Kopien, die nur entstehen, weil der Code Besitz verlangt, wo Leihen reichen würde: `clone()`,
`to_owned()`, `to_string()`, `String`/`Vec` in Signaturen, `Arc`/`Rc`/`Box` ohne geteilten Besitz.

## Erkennung
- Clippy: `redundant_clone`, `implicit_clone`, `unnecessary_to_owned`, `inefficient_to_string`,
  `trivially_copy_pass_by_ref`, `large_types_passed_by_value`, `rc_buffer`, `box_collection`,
  `vec_box`, `redundant_allocation`.
- Grep: `rg -n '\.clone\(\)' src | wc -l` pro Datei; Häufungen in Schleifen zuerst.
  `rg -n 'fn \w+\([^)]*: (String|Vec<)' src` — Parameter, die `&str`/`&[T]` sein könnten.
- `rg -n 'Arc<|Rc<' src` und für jede Stelle fragen: Wird der Wert wirklich an mehrere Besitzer
  oder Threads gegeben? `Arc` in einem Single-Thread-Pfad → `Rc` oder Referenz.
- `.clone()` direkt vor einem Move in einen Thread/Task ist oft richtig — nicht blind melden.

## Typische Ursachen
- Borrow-Checker-Fehler mit `clone()` „repariert“.
- Struct hält `String`, obwohl es nur für die Dauer eines Parse-Laufs lebt (→ `&'a str`).
- Funktion gibt immer eine neue `String` zurück, obwohl meist der Input unverändert bleibt
  (→ `Cow<'_, str>`).
- `Box<T>` für kleine Werte „wegen Rekursion“, wo nur ein Feld rekursiv ist.

## Vorher/Nachher
```rust
// vorher: jede Zeile kopiert
fn normalize(s: &str) -> String { s.replace('\t', " ") }
// nachher: Kopie nur, wenn sich etwas ändert
fn normalize(s: &str) -> Cow<'_, str> {
    if s.contains('\t') { Cow::Owned(s.replace('\t', " ")) } else { Cow::Borrowed(s) }
}
```
```rust
// vorher
for item in items.iter() { process(item.name.clone()); }
// nachher: process(&str)
for item in &items { process(&item.name); }
```

## Messung
DHAT (`dhat`-Crate, Feature-Gate) für Allokationszahl und -bytes; hyperfine für den Gesamtlauf.
Eine Clone-Entfernung ohne Hotpath-Bezug ist Lesbarkeit, keine Optimierung — so im Report führen.

## Risiken
- Lebenszeiten in öffentlichen Typen (`Foo<'a>`) sind API-Bruch und machen Typen schwerer
  nutzbar → nur intern oder mit Freigabe.
- `Cow` in Rückgabetypen öffentlicher Funktionen ebenso API-Änderung.
- `Arc` → `Rc` bricht `Send`; Compiler meldet es, aber nur für aktuelle Aufrufer.

## Entscheidung
Umsetzen, wenn die Stelle im Profil auftaucht oder pro Element in einer Schleife kopiert wird.
Einzelne Kopien beim Start (Config, Argumente) nicht anfassen.

## Tests
Bestehende Tests; bei `Cow`-Umbau je ein Test für den Borrowed- und den Owned-Pfad.

## Quellen
- Rust Performance Book, Kapitel „Heap Allocations“: https://nnethercote.github.io/perf-book/heap-allocations.html
- Clippy-Lints: https://rust-lang.github.io/rust-clippy/master/index.html
