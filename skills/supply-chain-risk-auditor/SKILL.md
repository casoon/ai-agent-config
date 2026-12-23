---
name: supply-chain-risk-auditor
description: Prüft die direkten Abhängigkeiten eines pnpm- oder Cargo-Projekts darauf, wie leicht eine Übernahme des Veröffentlichungswegs bis in Build oder Produktion durchschlägt – Publisher-Wechsel, gesunkenes Vertrauen (Trusted Publishing/Provenance weggefallen), Install-Skripte und build.rs, Advisories, verwaiste Pakete – und ob das Projekt die Schutzschalter von pnpm nutzt. Enthält ein Sammelskript, das alle Zahlen aus npm, crates.io und deps.dev holt. Nutzen vor dem Aufnehmen einer neuen Abhängigkeit, bei periodischer Dependency-Pflege und nach einem bekannt gewordenen Paket-Angriff. NICHT für Lizenzprüfung, nicht für Schwachstellen im eigenen Code und nicht als Ersatz für `pnpm audit`/`cargo audit` über den ganzen Baum.
---

# Supply-Chain-Risiko der direkten Abhängigkeiten

Die Frage ist nicht „ist das Paket gut?", sondern: **Wenn jemand morgen eine bösartige Version
dieses Pakets veröffentlicht – wie wahrscheinlich ist das, und wo läuft der Code dann?** Zwei
Achsen, beide aus Daten:

- **Wirkungsort:** `runtime` (landet im Bundle oder auf dem Server) > `build` (läuft in CI und
  beim Deploy, hat dort Tokens) > `dev`. Unabhängig davon läuft ein **Install-Skript** oder ein
  **build.rs/Proc-Macro** schon beim Installieren bzw. Kompilieren auf jedem Rechner, der das
  Projekt baut – das ist der kürzeste Weg vom Register auf die Maschine.
- **Veröffentlichungsweg:** Wer kann eine neue Version hochladen, und ist das nachweisbar
  gebunden? Trusted Publishing (nur aus einem bestimmten CI-Workflow) > Provenance (signierter
  Build-Nachweis) > persönliches Konto mit Token.

## Gotchas

- **Keine Zahl aus dem Gedächtnis.** Maintainer, Daten, Advisories, Scorecard kommen aus
  `scripts/collect.py`. GitHub-Contributors sind nicht die Leute mit Veröffentlichungsrecht.
- **Leer heißt unbekannt, nicht sauber und nicht riskant.** Was das Skript nicht abrufen konnte,
  steht unter „Offen". Im Bericht so stehen lassen.
- **„Vertrauen gesunken" und „Publisher gewechselt" zuerst ansehen.** Das sind die Spuren der
  bekannten Übernahmen: Eine Version kommt plötzlich von einem anderen Konto oder ohne den
  CI-Nachweis, den die Vorversion hatte. Oft harmlos (Maintainer hat lokal veröffentlicht), aber
  jedes Mal prüfen: Release-Notes, Git-Tag zur Version, Diff der Vorversion.
- **„ein Publisher-Konto" ist bei Trusted Publishing kein Signal** – das Skript unterdrückt es
  dann. npm zeigt bei vielen Org-Paketen nur ein Konto, veröffentlicht wird trotzdem aus CI.
- **build.rs ist in Rust normal** (serde, anyhow). Es ist ein Wirkungsort, kein Befund – relevant
  erst zusammen mit einem anderen Signal.
- **Advisories gelten für die aufgelöste Version.** Vor einer Empfehlung prüfen, ob die Behebung
  ein Patch oder ein Major-Sprung ist, und ob der betroffene Code-Pfad überhaupt genutzt wird.
- **Eigene Pakete zählen mit.** Ein eigenes Paket, das manuell statt per Trusted Publishing
  veröffentlicht wurde, ist derselbe Befund wie bei Fremdpaketen (→ release-integrity).
- **Scope sind direkte Abhängigkeiten.** Transitive über `pnpm why <pkg>` bzw. `cargo tree -i
  <crate>` nur verfolgen, wenn ein Signal dorthin zeigt.

## Ablauf

1. Sammeln – das Skript liest die aufgelösten Versionen aus `pnpm ls` bzw. `cargo metadata`,
   installiert und baut nichts:

   ```sh
   python3 -I ~/.claude/skills/supply-chain-risk-auditor/scripts/collect.py <projekt> \
     --json /tmp/scra.json > /tmp/scra.md
   ```

   Etwa 30 Sekunden für 40 npm-Pakete; crates.io erlaubt eine Anfrage pro Sekunde, Cargo-Projekte
   brauchen pro Crate gut zwei Sekunden. Bricht es ab, die Meldung weitergeben, nicht umgehen.
2. Sortieren: Zeilen mit Signal, Wirkungsort `runtime`/`build` oder Install-Skript zuerst. Eine
   `dev`-Abhängigkeit, die im Build- oder Deploy-Pfad läuft (`wrangler`, Adapter, Bundler),
   wie `build` behandeln.
3. Jede auffällige Zeile einer Maßnahme zuordnen (unten). Ersatzpakete nur nennen, wenn sie im
   Register existieren und selbst durch das Skript gelaufen sind.
4. Projekt-Schutzschalter prüfen (Zeile „pnpm-Einstellungen").
5. Bericht schreiben.

## Maßnahmen

| Lage | Maßnahme |
|---|---|
| Vertrauen gesunken / Publisher gewechselt | Version nicht übernehmen, bis Tag, Release-Notes und Diff passen; bis dahin auf die Vorversion pinnen |
| Advisory | Behebende Version nennen (Patch/Minor/Major); bei Major Aufwand angeben |
| Install-Skript, nicht nötig | aus `allowBuilds` herausnehmen bzw. `false` setzen |
| Install-Skript, nötig (esbuild, sharp, workerd) | in `allowBuilds` mit Version festnageln, Updates bewusst prüfen |
| Verwaist (letzte Version lange her, Scorecard Maintained niedrig) und Laufzeit | Plattformfunktion statt Paket prüfen (→ native-html-ui, lean-web-effects), sonst gepflegten Nachfolger |
| Verwaist, aber klein und fertig (clsx, gray-matter) | behalten, im Bericht als bewusst akzeptiert führen |
| Ein persönliches Konto, Laufzeit, kein Nachweis | Version pinnen, Updates nur nach Diff |

## pnpm-Schutzschalter (pnpm 11)

Gehören in `pnpm-workspace.yaml`. Das Skript meldet, was gesetzt ist.

- `minimumReleaseAge` – Minuten, die eine Version alt sein muss, bevor pnpm sie installiert.
  Standard in pnpm 11 ist 1440 (ein Tag); nicht auf 0 setzen. 10080 (eine Woche) für Projekte
  ohne Eile.
- `trustPolicy: no-downgrade` – Installation schlägt fehl, wenn eine Version schwächer belegt ist
  als eine frühere (Trusted Publishing → nur Provenance → nichts). Genau das Signal „Vertrauen
  gesunken", nur automatisch. Ausnahmen per `trustPolicyExclude: [paket@version]`.
- `allowBuilds` – Liste der Pakete, deren Install-Skripte laufen dürfen; alles andere ist
  gesperrt, `strictDepBuilds` (Standard an) lässt die Installation dann fehlschlagen.
  `onlyBuiltDependencies` gibt es seit pnpm 11 nicht mehr. `dangerouslyAllowAllBuilds` nie.

Cargo hat keine Entsprechung: `Cargo.lock` committen, in CI mit `--locked` bauen, neue Crates
mit build.rs oder Proc-Macro vor dem Aufnehmen lesen.

## Bericht

Kurz, Fakten zuerst, in dieser Reihenfolge:

1. **Kopf:** Datum, Projekt, Anzahl geprüfter Abhängigkeiten je Ökosystem.
2. **Handeln:** Tabelle nur der Zeilen mit Maßnahme – Paket, Version, Wirkungsort, Signal mit
   Wert aus dem Skript, Maßnahme.
3. **Bewusst akzeptiert:** auffällige Zeilen, die bleiben, mit einem Satz Begründung.
4. **Schutzschalter:** was fehlt, als Zeilen für `pnpm-workspace.yaml`.
5. **Offen:** was nicht abrufbar war.

Zahlen so übernehmen, wie das Skript sie liefert. Keine Zeile ohne Signal in „Handeln".
