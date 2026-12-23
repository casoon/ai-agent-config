---
name: casoon-pages
description: GitHub-Pages-Seite mit HTML-Dokumentation für ein CASOON-Open-Source-Projekt anlegen oder pflegen – mit dem gemeinsamen Theme @casoon/pages-theme (site/, docs/, Showcase, Changelog, pages.yml). Nutzen, wenn ein Open-Source-Repo eine Projektseite/Doku bekommen soll oder eine bestehende angepasst, geprüft oder auf eine neue Theme-Version gehoben wird, und um aus dem Bedarf eines Projekts die passenden Theme-Komponenten zu wählen. NICHT für Kundenwebsites oder casoon.de selbst (→ landing-and-site-builder, astro-architecture) und nicht für Änderungen am Theme selbst – die gehören ins Repo ~/GitHub/pages-theme (casoon/pages-theme).
---

# CASOON Pages

Einheitliche Projektseiten: gemeinsamer Rahmen aus dem Theme, projektspezifischer Inhalt.

- Alles in `~/GitHub/pages-theme` (öffentlich `casoon/pages-theme`): Theme (README mit Optionen
  und Komponenten), `starter/` (vollständiges Beispiel-Projekt-Repo), `scripts/init-site.sh`,
  `scripts/rollout.sh`; Ablauf für Release, Rollout und neue Seite in `MAINTAINING.md`.
- Prüfskript: `~/GitHub/pages-theme/scripts/check-site.cjs` (läuft bei jedem Rollout mit).

## Gotchas

- **Theme kommt von npm** (`@casoon/pages-theme`, in `site/package.json` als `"^0.12.x"`,
  festgelegt durch das Lockfile). Im Projekt-Repo nie Theme-Dateien nachbauen oder patchen –
  Änderungen gehören ins Theme, dann neue Version und `scripts/rollout.sh`. Ein altes
  `site/vendor/pages-theme/` ist ein Überbleibsel und wird beim Rollout entfernt.
- **MDX in `docs/` importiert nichts.** `docs/` liegt neben `site/`, Pakete sind von dort nicht
  auflösbar – eine `import`-Zeile bricht den Build. Alle Theme-Komponenten (`Callout`, `Tabs`,
  `Terminal`, `CodeBlock`, `ApiEntry` …) stehen in MDX ohne Import bereit.
- **Links in der Doku relativ** (`../quickstart/`), weil der Basispfad `/<repo>/` pro Projekt
  wechselt. In `.astro`-Dateien `url()` aus `@casoon/pages-theme/lib/url.ts` bzw. die
  Theme-Komponenten nutzen.
- **Starter-Reste:** Beispielwerte aus runemark (Name, Zahlen, Beispiele, Doku, CHANGELOG)
  vollständig ersetzen. `--init` kopiert `docs/`, `examples/`, `CHANGELOG.md`, `pages.yml` nur,
  wenn sie im Projekt fehlen.
- **Echte Zahlen, echte Ausgaben.** Facts, Badges und Showcase nur mit belegbaren Werten; die
  Beispiele mit dem eigenen Paket rendern (Dogfooding) und aus derselben Quelle wie die
  Golden-Tests laden (`import.meta.glob('../../examples/*', { query: '?raw', … })`).
  `ansiToHtml` aus dem Theme ist Ersatz für Projekte ohne eigenen Renderer.
- **CHANGELOG.md** nach dem Skill `keep-a-changelog` (Pflicht): das Theme liest nur
  `## [x.y.z] - YYYY-MM-DD`, `### <Art>` und `- …`; leeres `Unreleased` erscheint nicht.
- **Doku-Struktur:** Ordner in `docs/` = Sidebar-Gruppen, Reihenfolge und Labels über die
  Option `docsGroups`, Seitenreihenfolge über `order` im Frontmatter. `docs/index.md` wird
  `/docs/`.
- **`docs/` ist die Quelle der Seite, keine zweite Doku.** Das Theme liest `../docs`
  (`docsCollection` in `site/src/content.config.ts`); gepflegt wird Markdown, gelesen wird
  die HTML-Seite. `docs/` zu entfernen heißt, die Doku der Seite zu entfernen. Sobald eine
  Pages-Seite existiert, gehört aber **keine weitere Doku-Datei ins Wurzelverzeichnis**
  (`NODE_API.md`, `ARCHITECTURE.md`, API-Kapitel im README …): Inhalt nach `docs/<gruppe>/`,
  und die Dateien, die GitHub selbst verlinkt (`README.md`, `SECURITY.md`,
  `CONTRIBUTING.md`), bleiben kurz und verweisen auf die Seite, statt den Text zu
  wiederholen. Ein Punkt, an dem Doku steht – alles andere ist doppelte Pflege.
- **Keine externen Ressourcen**, kein Tracking. Erlaubt sind nur die zwei
  Inline-Skripte des Themes plus JSON-LD – das Prüfskript zählt nach. Einzige Ausnahme: die
  `Demo`-Bühne (siehe unten).
- **Live-Demo statt Showcase** für Projekte, deren Punkt erst in Bewegung sichtbar wird:
  Option `demo: '<Label>'` setzt den Header-Eintrag, die Seite schreibt das Projekt selbst als
  `site/src/pages/demo.astro` (das Theme legt keine Route an) und packt die laufende Instanz
  in die Komponente `Demo`. Deren Bühne trägt `data-demo` – nur dort dürfen eigene Skripte
  liegen (`<script is:inline>` im Default-Slot, sonst hebt Astro es in den Head), und nur dort
  nimmt das Prüfskript axe zurück, weil eine Demo absichtlich zeigt, was das Projekt meldet.
  Die Herkunftsregel bleibt: eine Demo, die ein CDN braucht, kann hier nicht laufen.
- **Seite für ein Browser-Modul des Projekts** (z. B. Interaktivität auf normalem Inhalt):
  kein `Demo`, weil die Bühne den Inhalt aus axe nimmt. Ein eigenes Skript ist dann erlaubt,
  wenn das Prüfskript die Seite ausdrücklich freigibt: `--allow-script <pfad>` (relativ zur
  Basis, z. B. `interactive/`, wiederholbar) – das Flag als Kommentar am Skript der Seite notieren.
- **Tool in Aktion als Video** (Chat mit echten Tool-Aufrufen, stumm, in der Doku): Skill
  `tool-demo-video`.
- **Terminal-Szenen mit castwright** (`~/GitHub/castwright`, npm `@casoon/castwright`) statt
  statischem `Terminal`-Block, wenn ein getippter Befehl mit Ausgabe gezeigt werden soll – für
  Hero, `BuildOutput` und README. Eine `*.terminal.yaml` neben der Quelle, gebaut mit
  `npx -y -p @casoon/castwright@<version> -p shiki castwright build <datei> --format svg -o .`:
  animiertes SVG ohne Skript, beachtet `prefers-reduced-motion`, läuft im README wie auf der
  Seite. Einbinden per `import url from '…/demo.svg?url'` und `<img>` mit `width`/`height`
  aus der `viewBox` und einem `alt`, der Befehl und Ausgabe wiedergibt – dann besteht das
  Prüfskript ohne Ausnahme. Fallen: `{…}` in `output:` ist Farb-Markup (Rust-`Debug`-Ausgabe
  bricht ab) – Ausgabe als Datei mit `show: <datei>` und `lang: text` einspielen;
  höchstens ~64 Spalten, sonst wird die Schrift im Hero auf Mobil unlesbar (lange Zeilen
  bricht der Export um wie ein echtes Terminal). Lässt sich der Inhalt nicht auf ~64 Spalten bringen, eine zweite,
  schmale Szene (~46–54 Spalten) für Mobil bauen und per `<picture>` mit
  `<source media="(max-width: 640px)">` einbinden (Muster: judge, typstgen) – unter ~10 px
  Schrift auf 390 px ist eine Szene unlesbar. Die xterm.js-Wiedergabe
  (`<TerminalDemo>`) braucht Skript und gehört deshalb nur auf die `Demo`-Bühne.
- **Startseite stellt sachlich vor, was das Tool tut – kein Marketing, keine Doku-Vorschau**
  (eine Werbezeile beschreibt das Tool nicht). `index.astro` ist lang genug, um *alles* vorzustellen, was das
  Projekt kann – jede große Fähigkeit eine eigene Sektion mit einem echten Beleg daneben:
  Screenshot der Oberfläche (GUI/Studio/Client immer zeigen, wenn es eine gibt), echte
  gerenderte Ausgabe, Vorher/Nachher, kurze echte Terminal-Szene.
  **Ton:** Hero-Titel und Überschriften sagen nüchtern, was das Tool ist und tut (Gegenstand +
  Tätigkeit, z. B. „robots.txt, sitemap.xml, llms.txt und mehr, erzeugt beim astro build“),
  nicht, wie toll es ist. Keine Slogans, keine Superlative, keine Nutzenversprechen ohne
  Gegenstand („fehlerfrei“, „viel mehr als …“, „einrichten und vergessen“), keine Anrede-Floskeln.
  Der Lead sagt in ein bis zwei Sätzen: was für ein Werkzeug, was es liest, was es erzeugt.
  Für wen und welches Problem darf vorkommen, aber als Feststellung. Jede Aussage im Repo belegbar.
  Raus bleiben Flag-Listen, Config-Blöcke, API-Tabellen, Schemas, Interna, lange
  Hilfe-Ausgaben → `docs/`. Mehrere kurze, visuelle Belege sind erwünscht; die alte Regel
  „höchstens ein Code-Block“ gilt nicht mehr. Logo/Bildzeichen prominent im Hero, nicht nur
  klein im Header. Vorbilder für den Aufbau: auditmysite, typedlm, score, auditmyvisitors.
- **Deutsche Startseite** (Theme ≥ 0.23): `site/src/pages/de/index.astro` mit
  `<Base lang="de" alternates={…}>`, gleiche `alternates` auf der englischen Seite; `lang="de"`
  an `Hero`, `StatBand`, `Quickstart`, `ReleaseHighlights`, `Faq`, an `Install`/`FileSet` das
  `label`. Zahlen und Beispiele in ein gemeinsames Modul (z. B. `site/src/start-page.ts`), damit
  beide Sprachen dieselbe Quelle lesen. Doku bleibt englisch; Links dorthin mit „(englisch)“.
  Ton im Deutschen sachlich-unpersönlich wie im Englischen.
- **Der erste Eindruck entscheidet.** Der Einstieg (Hero und die ersten zwei Bildschirmhöhen) muss
  visuell überzeugen – Doku gelingt fast von allein, der Einstieg nicht. Vor dem Abschluss immer
  Screenshots bei 1440 px und 390 px, hell und dunkel, ansehen und nachbessern: starkes Hero-Motiv
  (castwright-Szene, echter Screenshot oder Diagramm) vollständig und lesbar, kein unschöner
  Umbruch, Text und Bild im Gleichgewicht, keine leeren oder gedrängten Flächen.
- **Immer die neueste Theme-Version.** Jede Seite, die angefasst wird, kommt auf die neueste
  npm-Version (`~/GitHub/pages-theme/scripts/rollout.sh <repo>`) – nie auf einer älteren
  Version stehen lassen.
- **Eigene Werkzeuge einsetzen, wo sie passen:** castwright (unten) für Terminal-Szenen, chartlet
  (`~/GitHub/chartlet`, npm `@casoon/chartlet`) für Diagramme und Diagramme aus echten Zahlen –
  auf der Startseite ein einfaches „So funktioniert's“ (Flow/Architektur), Details in der Doku.
  Zur Build-Zeit gerendert, hell und dunkel je einmal, CSS zeigt die passende Variante; Muster:
  `typedlm/site/src/diagrams.ts` + `site/diagrams/`, mit MDX-Komponente
  `auditmyvisitors/site/src/components/Diagram.astro`. Inhalt aus dem Code ableiten, nicht
  erfinden; zu breite Architekturdiagramme lieber als Flow mit Bahnen.
- **Eigene `accent`-Farbe** braucht 4.5:1 auf `#f6f6f5` (hell) und `#101010` (dunkel).
- **Root-`package.json` mit `packageManager`** (z. B. pnpm 9): in `pages.yml` bei
  `pnpm/action-setup` `package_json_file: site/package.json` setzen und bei `actions/setup-node`
  kein `cache: pnpm` – sonst scheitert der Post-Step am Store-Pfad und der Lauf ist rot.
- **Bestehende Living Docs in `docs/`** (project-state.md usw., deutsch, für die Entwicklung)
  nicht auf die Seite: in `site/src/content.config.ts` eine eigene Collection mit
  `glob({ pattern: ['index.md', '*/**/*.{md,mdx}'], base: '../docs' })` und `docsSchema`.
- **`fetch-depth: 0` in `pages.yml`** (Theme ≥ 0.27): Das Theme datiert Docs-Seiten aus Git
  (`<lastmod>` in der Sitemap, `dateModified`). Ein flacher Checkout – Standard von
  `actions/checkout` – liefert keine Daten; ältere Workflows beim Anfassen nachziehen.
- **`website` und das Website-Feld des Repos** nur mit einer Adresse, die live mit 200 antwortet
  (`curl -sIL`); ohne eigene Landingpage im Repo-„About“ die Pages-URL eintragen.
- **GitHub:** *Settings → Pages → Source* einmalig auf „GitHub Actions“. `site/` und `docs/`
  aus dem veröffentlichten Crate/npm-Paket ausschließen.
- **Wurzel `casoon.github.io`** kommt aus dem Repo `~/GitHub/casoon.github.io`: Übersicht
  (`index.html`), die einzige `robots.txt`, die Crawler für die Domain lesen (listet jede
  Projekt-Sitemap), und die Search-Console-Verifizierung. Beide Listen sind handgepflegt.
  Dort nie eine eigene Domain setzen (GitHub leitet sonst alle Projektseiten mit um), und nichts
  Internes ablegen – das ganze Repo wird veröffentlicht.
- **Search Console:** eine URL-Präfix-Property `https://casoon.github.io/` deckt alle
  Projektseiten ab; keine Property pro Projekt anlegen, nur die Sitemap einreichen. Das ist das
  Google-Konto des Projektinhabers – ihm den Schritt nennen, nicht selbst versuchen.
- **Kein Downgrade beim Theme-Update:** `scripts/rollout.sh` nimmt die neueste npm-Version;
  mit `THEME_VERSION` gesetzt nie unter den Stand auf `origin` gehen (`rollout.sh --status`).

## Seite planen: vom Bedarf zu den Komponenten

Das Theme bringt einen Katalog seiner Komponenten mit: `ELEMENTS.md` im Paket
(`site/node_modules/@casoon/pages-theme/ELEMENTS.md`; im Theme-Repo erzeugt aus
`lib/elements.ts`, live unter `/elements/` der Theme-eigenen Seite). Je Komponente: was sie
tut, wann sie passt, wann nicht, eine Bewertung und ein Beispiel. Immer die Datei der
installierten Version lesen, nicht aus dem Gedächtnis wählen.

1. **Bedarf sammeln** aus README, Code und Gespräch: Was tut das Projekt, für wen, gibt es
   echte Ausgabe (CLI, Renderer, Generator), mehrere Pakete, Messwerte, Alternativen,
   Integrationen, Fragen aus Issues?
2. **Jeden Bedarf einer Komponente zuordnen** über die Tabelle „By need“; `Use` und `Avoid`
   prüfen. Beispiele: echte Ausgabe → `Terminal` oder `Transform` (Eingabe wird zu etwas
   anderem); mehrere Pakete → `Bento` oder ab vier `PackageCatalog`; Ablauf → `Tour` oder
   `Flow`; belegte Zahlen → `StatBand`; Abgrenzung → `Tradeoffs`, `Compare`.
3. **Seitengerüst vorschlagen**, bevor Code entsteht: die Abschnitte der Startseite in
   Reihenfolge, je Abschnitt Komponente und welcher Beleg aus dem Repo sie füllt. Dem Nutzer
   zeigen, bei Wahlmöglichkeiten fragen.
4. **Regeln beim Bauen:** *Recommended* zuerst; *Use sparingly* höchstens einmal pro Seite;
   was im Katalog _in a Section_ heißt, steht in einer `Section` (oder `Split`), damit die
   Inhaltsbreite gilt. Für einen Bedarf ohne passende Komponente nichts im Projekt nachbauen:
   als Wunsch fürs Theme notieren (neue Komponente samt Eintrag in `lib/elements.ts`).

✔ Jeder Abschnitt der Startseite nennt seine Komponente und seinen Beleg; keine Komponente
gegen ihr `Avoid`.

## Inhalte für Suche

Gefunden werden Projektseiten über konkrete Fragen und Aufgaben, nicht über Meta-Tags. Der
Starter legt dafür drei Bausteine an, jeweils mit `TODO(content)` markiert; der Build warnt,
solange ein Marker übrig ist. Jeden Baustein füllen oder bewusst entfernen.

- **FAQ auf der Startseite** (`<Faq>`, erzeugt `FAQPage`-JSON-LD): 3–6 Fragen, die wirklich
  gestellt werden – aus Issues, Discussions, Search Console (Property
  `https://casoon.github.io/`, Leistung → Suchanfragen), Foren. Antwort zwei bis drei Sätze,
  sachlich wie die übrige Startseite. Keine erfundenen Fragen, die nur Keywords tragen.
- **Guides** (`docs/guides/`): eine Seite pro Aufgabe, die das Projekt löst, betitelt wie
  danach gesucht wird („Publish CI test output as a page“, nicht „CI integration“). Echte
  Befehle, das Ergebnis, und wo der Weg aufhört.
- **Alternativen** (`docs/guides/alternatives.mdx`): Abgrenzung nach Ansatz und nachprüfbaren
  Eigenschaften, mit Stand-Datum, und wann das Projekt *nicht* passt. Entfernen, wenn es keine
  echten Alternativen gibt.

**Rechtliche Leitplanken** (keine Rechtsberatung; im Zweifel weglassen oder fragen):

- **Vergleiche** nur mit wesentlichen, nachprüfbaren Eigenschaften und Stand-Datum; keine
  Herabsetzung, keine Pauschalurteile („besser“, „langsam“), keine Bewertung fremder Qualität
  (vergleichende Werbung, § 6 UWG). Lieber Ansätze vergleichen (Screenshot, Player, Log) als
  Produkte.
- **Fremde Produkt- und Markennamen** nur beschreibend und nur, wo nötig; keine fremden Logos,
  kein Anschein von Partnerschaft oder Empfehlung. Projekte, die fremde Namen ganz ausschließen
  (z. B. chartlet), respektieren.
- **Keine Leistungsversprechen ohne Beleg** im Repo: Benchmarks nur mit Methode, Version und
  Datum.
- **„DSGVO-konform“, „BFSG-konform“, „barrierefrei“, „sicher“** nie als Garantie; als
  überprüfbare Eigenschaft formulieren („setzt keine Cookies“, „prüft WCAG 2.2 AA mit axe“).
- **Screenshots und Zitate fremder Inhalte** nur, wo für die Aussage nötig, kurz und mit Quelle.

## Ablauf: neues Projekt

Jeder Schritt endet mit der Bedingung, die erfüllt sein muss.

1. **Einrichten:** `~/GitHub/pages-theme/scripts/init-site.sh <repo>` (bricht ab,
   wenn `site/` schon existiert). ✔ `site/` (Abhängigkeit `@casoon/pages-theme` mit
   npm-Version) und `.github/workflows/pages.yml` liegen im Repo.
2. **Installieren:** in `site/` `pnpm install`. ✔ läuft ohne Fehler, `pnpm-lock.yaml` entstanden.
3. **Konfiguration** in `site/astro.config.mjs`: `site`, `base: '/<repo>/'`, `casoonPages({
   name, description, repo, version, license, packages, docsGroups, tagline, website, catalog })`.
   `tagline`: wenige Wörter für `<title>` und OG-Bild. `website`: die Landingpage, nur wenn sie
   live mit 200 antwortet. `catalog`: Slug des Eintrags auf casoon.dev (Standard: Repo-Name),
   `false`, solange es keinen gibt.
   ✔ `grep -rn runemark site/ docs/` findet nichts mehr (außer im runemark-Repo selbst).
4. **Inhalte:** zuerst das Seitengerüst nach „Seite planen“, dann
   `site/src/pages/index.astro` (sachlich: Hero mit echter Ausgabe, wofür und für
   wen, Install für alle Ökosysteme, 3–5 belegte Kernpunkte, einfaches chartlet-Diagramm, kurzer
   Quickstart, FAQ), `site/src/showcase.ts`, `docs/`
   (Einstieg, Guides, Alternativen, Konzepte, Referenz-Überblick mit Link auf docs.rs/npm);
   siehe „Inhalte für Suche“.
   ✔ Jede Zahl und jedes Beispiel auf der Seite ist im Repo belegbar; `pnpm build` meldet kein
   `TODO(content)` mehr.
5. **Workflow:** Projekt-Build vor dem Site-Build eintragen, falls der Showcase das
   Binary/Binding braucht; `site/` samt `site/pnpm-lock.yaml` committen. ✔ Workflow-Datei referenziert alle
   benötigten Build-Schritte.
6. **Prüfen:** in `site/` `pnpm build && pnpm astro check`, dann
   `node ~/GitHub/pages-theme/scripts/check-site.cjs dist` (startet selbst einen Server; Seiten mit
   eigenem Skript in `site/package.json` unter `casoonPagesCheck.allowScript`).
   ✔ Ausgabe endet mit `all clean` (axe WCAG 2.2 AA hell und dunkel, keine toten oder
   basisfremden Links, keine externen Requests, nur erlaubte Skripte).
7. **Theme-Liste:** nichts einzutragen – `rollout.sh` findet jedes nicht archivierte casoon-Repo,
   dessen `site/package.json` das Theme nutzt. ✔ `scripts/rollout.sh --status` listet das Repo.
8. **Katalog auf casoon.dev:** Eintrag mit Link auf `https://casoon.github.io/<repo>/`, dazu
   GitHub, Landingpage, `crates`/`npm` und die englische Beschreibung.
   ✔ `https://casoon.dev/#projekt-<slug>` existiert live, `<slug>` = `catalog`.
9. **Veröffentlichen:** Push auf den Deploy-Branch. ✔ Pages-Lauf grün,
   `https://casoon.github.io/<repo>/sitemap.xml` antwortet 200.
10. **Wurzel:** in `~/GitHub/casoon.github.io` die Zeile
    `Sitemap: https://casoon.github.io/<repo>/sitemap.xml` in `robots.txt` und einen Eintrag in
    `index.html` ergänzen, pushen. ✔ Beides live unter `https://casoon.github.io/`.
11. **Search Console:** dem Nutzer sagen, `<repo>/sitemap.xml` in der Property
    `https://casoon.github.io/` einzureichen. ✔ Im Abschluss genannt.

## Ablauf: bestehende Seite pflegen

- Theme-Update: `~/GitHub/pages-theme/scripts/rollout.sh [--push] <repo>` (ohne Repo: alle).
  ✔ Ergebniszeile `committed`/`pushed`, danach `rollout.sh --status` mit der neuen Version und
  grünem Pages-Lauf.
- Neue Doku-Seite: Datei in `docs/<gruppe>/`, Frontmatter `title`, `description`, `order`.
  ✔ Seite erscheint in der Sidebar an der erwarteten Stelle, Schritt 6 sauber.
- Neues Beispiel: Fixture in `examples/`, Eintrag in `site/src/showcase.ts`.
