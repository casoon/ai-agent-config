# Abhängigkeiten und Features (Nr. 28, 29)

## Problem
Ungenutzte Crates, zu breite Features (`tokio/full`, Default-Features ganzer Ökosysteme),
mehrere Versionen derselben Crate, schwere Crates für kleine Aufgaben. Kostet Build-Zeit,
Binary-Größe, Angriffsfläche.

## Erkennung
- `scripts/dependency_audit.py` (mit `--machete`, bei Nightly-Toolchain optional `--udeps`):
  Paketzahl, Duplikate, exklusiver Anteil jeder direkten Dependency am Graphen, Build-Skripte,
  Proc-Macros, `tokio/full`.
- `cargo tree -d -e normal` — Duplikate mit Herkunft; `cargo tree -i <crate> -e features` —
  wer welches Feature einschaltet.
- `cargo tree -e no-dev --prefix depth | wc -l` als Kennzahl vorher/nachher.

## Typische Ursachen
- Crate wurde für ein inzwischen entferntes Feature hinzugefügt.
- Default-Features nie abgeschaltet (`reqwest` mit TLS-Backend, das nicht gebraucht wird; `chrono`
  mit `clock`/`oldtime`; `regex` mit Unicode-Tabellen, wo ASCII reicht).
- Kleine Hilfscrates, die Std inzwischen abdeckt: `lazy_static`/`once_cell` → `std::sync::LazyLock`
  / `OnceLock`; `itertools` für ein einziges Adapter-Paar; `num_cpus` →
  `std::thread::available_parallelism`.
- Duplikate durch veraltete Versionsanforderung in einer eigenen oder fremden Crate.

## Vorher/Nachher
```toml
# vorher
tokio = { version = "1", features = ["full"] }
# nachher: nur, was gebraucht wird
tokio = { version = "1", features = ["rt-multi-thread", "macros", "io-std", "sync", "time"] }
```
```toml
reqwest = { version = "0.12", default-features = false, features = ["rustls-tls", "json"] }
```
(Versionen und Feature-Namen vor dem Eintrag in der aktuellen Doku der Crate prüfen.)

## Messung
Anzahl Pakete (`dependency_audit.py`), Clean-Build-Zeit und Binary-Größe
(`collect_baseline.py --build-time`).

## Risiken
- Default-Features abschalten kann Verhalten ändern (TLS-Wurzelzertifikate, Zeitzonen, Unicode).
- Features einer Library sind öffentliche API: Nutzer verlassen sich auf Re-Exports.
- Duplikate auflösen per `cargo update -p` ändert das Lockfile — eigener Commit, Tests.
- Machete-Fehlalarme siehe SKILL.md.

## Entscheidung
Ungenutzte Crate entfernen, Std-Ersatz, Feature-Reduktion ohne Verhaltensänderung: Klasse A.
Crate-Austausch (andere Implementierung): Klasse B. Veröffentlichungsweg und Advisories neuer Crates:
Skill supply-chain-risk-auditor.

## Tests
`cargo check --workspace --all-targets` mit `--all-features`, `--no-default-features` und
Standard; Tests; bei TLS/Netz ein echter Verbindungsaufbau im Integrationstest.

## Quellen
- https://doc.rust-lang.org/cargo/commands/cargo-tree.html
- https://github.com/bnjbvr/cargo-machete
- https://github.com/est31/cargo-udeps
