---
name: keep-a-changelog
description: Pflichtformat für `CHANGELOG.md` in allen CASOON-Projekten — Keep a Changelog 1.1 mit SemVer, Bereich fett vor jedem Eintrag, Details in der Doku statt im Changelog, Release-Schritt von `[Unreleased]` zur Version. Enthält ein Prüfskript. Nutzen bei jedem Anlegen oder Ändern von `CHANGELOG.md`, beim Vorbereiten eines Releases, beim Aufsetzen eines neuen Repos und beim Überarbeiten eines gewachsenen Changelogs. NICHT für README oder Projektseite (die beschreiben den Ist-Stand in der Gegenwart, kein „Neu“), nicht für Commit-Messages und nicht für die lebende Projektdoku (→ living-docs).
---

# Keep a Changelog

Jedes Projekt führt `CHANGELOG.md` im Repo-Wurzelverzeichnis nach
[Keep a Changelog 1.1](https://keepachangelog.com/de/1.1.0/) mit
[Semantic Versioning](https://semver.org/lang/de/). Der Changelog ist der **einzige** Ort für
„was hat sich geändert“; README und Projektseite beschreiben den aktuellen Stand.

## Gotchas

- **Das Pages-Theme liest nur ein Teilformat** (`@casoon/pages-theme`, `lib/changelog.ts`):
  `## [x.y.z] - YYYY-MM-DD` bzw. `## [Unreleased]`, `### <Art>`, `- Eintrag` (Folgezeilen werden
  angehängt) und darin `` `code` ``, `**fett**`, `[Text](URL)`. Alles andere fällt auf der Seite
  weg oder bricht: `####`-Überschriften erscheinen nicht, verschachtelte Listen werden flach,
  Absätze zwischen Einträgen gehen verloren. Gliederung deshalb über die Reihenfolge und einen
  fetten Bereich am Anfang jedes Eintrags, nie über Unterüberschriften.
- **`### <Art>` wird zum Badge.** Nur diese Arten verwenden, genau so geschrieben:
  `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`. Bei 0.x-Projekten, die eine
  inkompatible Änderung hervorheben wollen, zusätzlich `Breaking` (vor den anderen Arten).
- **Leeres `[Unreleased]`** erscheint auf der Seite nicht; die Überschrift trotzdem stehen lassen.
- **Links relativ zum Repo** (`docs/…`) funktionieren auf GitHub, aber nicht auf der Projektseite
  (andere Basis). In den Changelog **absolute URLs** auf die Pages-Doku schreiben
  (`https://casoon.github.io/<repo>/docs/…/#anker`) und die Anker prüfen.
- **Changelog wächst zur Spezifikation**, wenn Grenzwerte, alle Fehlercodes, Pixelwerte oder
  Regel-Listen hineingeschrieben werden. Der Eintrag sagt, *was* man jetzt kann bzw. was
  repariert ist; das *Wie genau* steht in der Doku und wird verlinkt.
- **Fremde Produkt- oder Wettbewerbsnamen** gelten auch hier, wo ein Projekt sie ausschließt
  (z. B. chartlet: keine anderen Chart-Bibliotheken außerhalb von `plan/`).

## Format

```markdown
# Changelog

All notable changes to <project> are listed here. <project> follows
[Semantic Versioning](https://semver.org/): <eine Zeile zur 0.x-Regel, falls zutreffend>.

## [Unreleased]

### Added

- **CLI:** `--watch` renders again whenever the specification changes.

## [0.2.0] - 2026-10-12

### Added

- **Architecture diagrams:** views on one model (`views`, `--view`); example `shop-views`.
  Details: [Views](https://casoon.github.io/<repo>/docs/guides/chart-types/#views-on-one-model).

### Fixed

- **Trees:** a short row in the distance matrix is refused with `invalid_matrix` instead of
  stopping the render.
```

Regeln:

1. **Ein Eintrag = eine Änderung**, ein bis zwei Sätze, Vergangenheits- oder Ergebnisform wie im
   Projekt üblich (Sprache wie das Projekt, meist Englisch). Felder, Optionen, Befehle in
   `` `code` ``, Beispiel- oder Seitennamen nennen, Details verlinken.
2. **Bereich fett voran**: `**Bereich:**` aus einem kleinen, im Projekt festen Vokabular
   (z. B. `**CLI:**`, `**npm:**`, `**MCP:**`, `**Schema:**`, je Typ/Modul ein Name). Innerhalb
   einer Art nach Bereich sortieren; Mitwirkenden-Themen (Tests, CI, Doku-Werkzeuge) als
   `**Contributors:**` unter `Changed`, zuletzt.
3. **Art korrekt wählen**: neu → `Added`; geändertes Verhalten → `Changed` (bei 0.x zusätzlich
   `Breaking`, wenn bestehende Eingaben anders oder gar nicht mehr funktionieren); Fehler → `Fixed`.
4. **Reihenfolge**: neueste Version oben, `[Unreleased]` ganz oben; Arten in der Reihenfolge
   `Breaking`, `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed`, `Security`.
5. **Datum** ISO `YYYY-MM-DD`, Version ohne `v`.

## Ablauf

- **Bei jeder nutzerseitigen Änderung**: Eintrag unter `## [Unreleased]` im selben Commit.
  ✔ `git diff` des Commits enthält Code- und Changelog-Änderung zusammen.
- **Release**: `## [Unreleased]` → `## [x.y.z] - <heute>`, darüber ein neues leeres
  `## [Unreleased]`; Einträge vorher straffen und nach Bereich sortieren. Version im Manifest
  gleichziehen. ✔ `scripts/check_changelog.py --release x.y.z` ohne Fehler.
- **Überarbeiten eines gewachsenen Changelogs**: vorher eine Liste aller alten Einträge anlegen
  und jeden Fakt einem neuen Eintrag oder einem verlinkten Doku-Abschnitt zuordnen.
  ✔ Liste ohne offene Zeile; Prüfskript sauber; bei Projekten mit Pages-Seite die gebaute
  `dist/changelog/index.html` ohne wörtliche `**`/`####` und mit allen Versionen.

## Prüfen

```bash
python3 ~/.claude/skills/keep-a-changelog/scripts/check_changelog.py [CHANGELOG.md] [--release x.y.z] [--require-area]
```

Meldet `ERROR` (Format bricht Theme oder Keep a Changelog) und `WARN` (Empfehlung, z. B. fehlender
fetter Bereich, sehr lange Einträge). Exit-Code 1 bei mindestens einem `ERROR`; mit
`--require-area` wird der fehlende Bereich zum Fehler.
