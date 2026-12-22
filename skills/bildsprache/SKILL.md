---
name: bildsprache
description: Legt die Bildsprache einer Website fest, dokumentiert sie verbindlich in `docs/designsystem/bildsprache.md` und hält sie ein — welcher Bildtyp welche Aufgabe hat (Screenshot/Foto als Beleg, SVG-Diagramm als Erklärung, KI-Grafik als Einstieg), ein fester Prompt-Rahmen für KI-Bilder, einheitliche Bildcontainer und Vorlagen für OG-/Header-Bilder. Nutzen beim Aufsetzen einer neuen Website oder Landingpage, wenn Bilder auf einer Seite zusammengewürfelt wirken, bevor KI-Bilder für eine Website generiert werden, oder wenn ein Kunde „eine einheitliche Bildwelt" will. NICHT für Bild-Audit einzelner Seiten (→ website-image-audit), Formatkonvertierung (→ image-to-webp), Icons/OG aus Logo (→ web-asset-generator).
---

# Bildsprache für Websites

Ziel: Jedes Bild hat eine erkennbare Aufgabe, und Bilder aus verschiedenen Quellen wirken wie aus einem Guss — ohne dass Belege dabei geschönt werden.

## Gotchas

- **Belegbilder nie einfärben.** Color Grading, Overlays oder Filter gehören auf Fotos und Illustrationen, nicht auf Screenshots, Diagramme oder Referenzbilder. Ein getönter Screenshot zeigt ein Produkt, das es so nicht gibt, und verschlechtert Kontrast und Lesbarkeit. Einheit entsteht bei Belegen über den Container, nicht über die Pixel.
- **KI-Bilder belegen nichts.** Keine KI-Grafik dort, wo der Leser ein echtes Ergebnis, eine echte Person oder einen echten Ort erwartet (Referenzen, Team, Standort, Produkt). Kein KI-„Foto" eines Entwicklers, Büros oder Kunden. Wo kein echtes Foto existiert, ist eine erkennbare Illustration ehrlicher als ein fotorealistisches Bild.
- **Ein Seitenverhältnis für alles passt nicht.** 16:9 bzw. 16:10 für Karten und Header festlegen, aber Mobil-Screens, Hochkant-Fotos und Diagramme dürfen ihr eigenes Format behalten. Ein Mobil-Screenshot im 16:9-Kasten mit Letterboxing wirkt schlechter als ein sauber gerahmtes Hochkantbild.
- **Markenfarben in KI-Bildern sparsam.** Eine Markenfarbe als Akzent, Rest neutral. Signalfarben (Aktion, Preis, Fehler) nie als Bildfarbe — sonst verliert das Signal auf der Seite seine Bedeutung. Farbwerte kommen aus den Brand-Tokens des Projekts, nicht aus dem Gedächtnis.
- **Bildhintergrund ≠ Seitenhintergrund.** Ein Off-White-Bild auf Off-White-Seite verschwindet; einen klar abgesetzten Grund oder einen 1px-Rahmen wählen. Im Dark Mode separat prüfen.
- **Kein Text im KI-Bild.** Bildmodelle erfinden Mikrotext, Logos und Scores. Titel, Labels und Zahlen gehören ins HTML oder in die Vorlage, nicht ins generierte Motiv.
- **Container-Wildwuchs entsteht schleichend.** Typisch: vier Komponenten, vier Varianten von Radius/Rahmen/Schatten. Vor dem Bauen eines neuen Bildcontainers die vorhandenen per `rg` vergleichen und einen wiederverwenden.
- **Konsistenz ist pro Bildtyp gemeint, nicht seitenweit.** Screenshots untereinander gleich, Illustrationen untereinander gleich. Alles auf einen Look zu zwingen (Screenshots im Illustrationsstil, Diagramme als Fotos) zerstört die Unterscheidbarkeit der Aufgaben.

## Die drei Bildtypen

| Typ | Aufgabe | Wo | Form |
|---|---|---|---|
| Screenshot, echtes Foto | Beleg | Referenzen, Case Studies, Tutorials, Profil, Produkt | Original, nur zuschneiden; einheitlicher Container; Markierungen (Nummern, Rahmen) in Markenfarbe, sparsam |
| Diagramm, Schema | Erklärung | Architektur, Abläufe, Vergleiche, Zahlen | SVG mit Farben aus den Tokens (per CSS-Variable, nicht fest eingetragen); Textalternative oder Datentabelle |
| KI-Grafik, Illustration | Einstieg, Stimmung | Header konzeptioneller Seiten, Blog, abstrakte Themen | fester Prompt-Rahmen (unten); dekorativ → `alt=""` |

Reihenfolge beim Entscheiden: Gibt es einen Beleg? → Screenshot/Foto. Lässt sich der Inhalt erklären? → Diagramm. Nur wenn beides nicht greift → Illustration. Kein Bild ist auch eine Option.

## Ablauf für ein Projekt

1. **Bestand erheben.** Alle Bilder nach Typ zählen, vorhandene Container vergleichen:
   ```sh
   rg -n -B6 '<img|<Image|<picture' src --glob '*.{astro,svelte,tsx}' | rg 'aspect-|rounded|border|shadow'
   ```
2. **Bildsprache festschreiben — Pflicht für jede Website.** Datei `docs/designsystem/bildsprache.md` im Repo (bei Monorepos mit „Gilt für `apps/…`“ im Kopf). Existiert sie, zuerst lesen und ihr folgen; fehlt sie, anlegen, bevor Bilder hinzukommen. Den Ist-Stand beschreiben, nicht Wünsche. Abschnitte:
   - **Stand + Geltungsbereich** (Datum, App)
   - **Grundsatz** mit Tabelle Bildtyp → Aufgabe → Einsatz → Quelle (Ordner, Skript, Komponente); ausdrücklich festhalten, ob KI-Grafiken eingesetzt werden
   - **Screenshots und Fotos**: was erlaubt ist (Zuschnitt), Größenvarianten-Skript, Seitenverhältnisse
   - **Bildcontainer**: Tabelle Komponente → Radius → Rahmen → Schatten, dazu die Zielrichtung, falls Varianten auseinanderlaufen
   - **Diagramme**: Werkzeug und Farbquelle
   - **Vorschaubilder (OG)**: Vorlage, Format, Ablage
   - **KI-Bilder** (nur wenn eingesetzt): ausgefüllter Prompt-Rahmen und No-Go-Liste
   Eine `README.md` in `docs/designsystem/` verlinkt darauf.3. **Container vereinheitlichen.** Je Bildtyp eine Komponente oder Klasse: Seitenverhältnis, Radius, Rahmen (`1px`, Token-Farbe), Schatten ja/nein, Hintergrund für Ladezustand. Nur ändern, wenn der Auftrag das umfasst.
4. **Vorlagen für generierte Bilder.** OG- und Header-Bilder aus HTML/CSS rendern (headless Chrome oder Satori), Titel und Bereich als Daten, Motiv austauschbar. Typografie und Position bleiben dadurch identisch. Ergebnis als WebP ins Repo, nicht im Build rendern.
5. **Prüfen** mit `website-image-audit` (alt, Dimensionen, Lazy Loading, OG-Mapping) und visuell in Hell/Dunkel, Mobil/Desktop.

## Prompt-Rahmen für KI-Bilder

Pro Projekt einmal ausfüllen und in der Doku ablegen; je Bild wird nur das Motiv getauscht.

```text
Motiv: {ein konkretes Objekt oder eine Szene, die genau eine Aussage trägt}
Stil: {ein Stil-Anker, z. B. reduzierte technische Illustration | isometrische Papier-Architektur | ruhige Makrofotografie mit geringer Schärfentiefe}
Farben: neutraler Grund {Wert}, ein Akzent {Markenfarbe aus Tokens}, sonst Graustufen
Licht/Komposition: {z. B. weiches seitliches Licht}, ruhiger Freiraum {links/rechts} für Zuschnitt
Format: {16:9}, ohne Text, ohne Logos, ohne Benutzeroberflächen mit Schrift
Vermeiden: {No-Go-Liste}
```

Standard-No-Gos (projektweise ergänzen): leuchtende Gehirne, Roboterhände, glühende Datenströme, Neon-Platinen, Hologramme, Schlösser als Sicherheitssymbol, Handschlag, generische Laptop-Szenen, Fantasietext, Hochglanz-3D-Kunststoff, „epic/ultra detailed".

Mehrere Bilder für dieselbe Website: Stil-Anker und Farben bleiben, Motive variieren. Nach der Generierung prüfen, ob das Modell eigene Defaults eingeschleust hat (Cremepapier, Pflanzen, Neon) — dann Prompt schärfen statt Bild nachbearbeiten.

## Verwandte Skills

- `website-image-audit` — alt-Texte, Dimensionen, Bildunterschriften, OG pro Route
- `image-to-webp` — Konvertierung und Größenvarianten
- `web-asset-generator` — Favicons und Logo-OG
- `alt-text-generator` — Alternativtexte
