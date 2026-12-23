---
name: motion-system
description: Fertiges Scroll- und Zeiger-Motion-System für Astro-Seiten ohne GSAP — Reveals, gestaffelte Kinder, Wort-Split, gezeichnete Striche, Zähler, Parallax/Scrub über CSS-Scroll-Timeline, Kartenstapel, magnetische Buttons, Spotlight. Markup über data-Attribute, eine Runtime (~1,3 KB gz), ein CSS (~1,4 KB gz). Nutzen, wenn eine Seite „smooth wie visuality.eu / GSAP-Seiten" wirken soll, wenn Section-eigene IntersectionObserver zu einem System zusammengeführt werden sollen oder GSAP-Effekte (ScrollTrigger, SplitText, DrawSVG) lizenzfrei nachgebaut werden sollen. Nicht für einzelne Hover-/Button-Zustände oder Motion-Grundprinzipien (→ motion-design), nicht für Canvas/generative Grafik.
---

# Motion-System

Kopierbare Bausteine in `assets/`, Prüfskript in `scripts/`. Grundprinzipien
(Tokens, Dauern, reduced-motion als Pflicht) stehen in `motion-design`; dieser
Skill ist die Umsetzung für Scroll und Zeiger.

**Herkunft:** Analyse von visuality.eu (WordPress, GSAP 3.11). Deren Glätte
kommt aus Disziplin, nicht aus Technik: nativer Scroll ohne Smooth-Scroll-
Library, kein Scrub auf sichtbaren Effekten, jede Animation per Klasse
**einmal** ausgelöst, Bewegung in CSS (`transform`/`opacity`), Trigger erst
anlegen, wenn das Layout steht, zwei, drei Bewegungsmuster für die ganze Seite.
Das System übernimmt genau das, ohne Library.

## Gotchas (vor allem anderen lesen)

- **Touch + „verstecken, per Observer zeigen" = leere Flächen.** iOS liefert
  IntersectionObserver-Callbacks beim schnellen Scrollen verzögert; man sieht
  nur Hintergrund. Deshalb zwei Wege mit denselben Keyframes: Maus →
  zeitbasiert per `.is-in`; Touch → `animation-timeline: view()` (Compositor).
  Ohne Scroll-Timeline-Support wird auf Touch nichts versteckt.
- **Observer meldet nur Wechsel.** Springt ein Anker oder Reload über eine
  Section hinweg, gibt es für sie kein Ereignis — sie bliebe ewig unsichtbar.
  Fix in der Runtime: `rootMargin: '100000px 0px -12% 0px'` (alles oberhalb
  zählt als gesehen). Nicht „vereinfachen".
- **Wort-Split in Verlaufstext macht ihn unsichtbar.** `inline-block`-Kinder
  in einem Element mit `background-clip: text` verlieren den Verlauf. Die
  Runtime behandelt solche Spans als ein Wort. Neue Text-Effekte am Verlaufs-
  Headline-Fall testen. `MotionMark` (positioniert) nie in Verlaufstext
  setzen: Safari malt positionierte Kinder nicht in den Clip, der Text
  verschwindet und nur der Strich bleibt.
- **`animation`-Shorthand setzt `animation-play-state` zurück.** Pausieren
  deshalb immer nach der Shorthand bzw. in derselben Regel; `[data-play]`
  braucht `!important`, weil Komponenten-Loops als Shorthand stehen.
- **Einzel-Properties statt `transform`.** Keyframes nutzen `translate` /
  `scale`, damit Hover-`transform` der Komponenten weiter greift. Ein Element
  trägt trotzdem nur einen Effekt dieses Systems (reveal ODER parallax ODER
  scrub) — sie teilen sich `animation`.
- **Head-Snippet ist Pflicht.** Ohne `<Motion head />` blitzt Inhalt erst auf
  und verschwindet dann (Klasse kommt nach dem ersten Paint). Der Snippet
  nimmt `m-on` nach 3 s wieder weg, falls die Runtime nie ankommt.
- **ClientRouter:** Runtime ist `is:inline data-astro-rerun`; `<html>`-Klassen
  werden beim Seitentausch ersetzt, die Runtime setzt sie neu und räumt bei
  `astro:before-swap` ab (Folgeseite ohne Motion hat keine Runtime).
- **Kartenstapel nur ab 1024 px.** Darunter sind Karten oft höher als der
  Viewport, die nächste verdeckt ungelesenen Text. Karten brauchen eine
  deckende Fläche, sonst scheint die vorige durch.
- **Testen in versteckter Browser-Ansicht schlägt fehl:** ohne gerenderte
  Frames feuert kein Observer, alles bleibt auf opacity 0. Mit
  `scripts/check-motion.mjs` (headless) prüfen, nicht im ausgeblendeten Pane.

## Einbau

1. `assets/motion.css` → `src/styles/`, im Layout importieren. `--m-accent`
   auf die Projektfarbe setzen. *Fertig, wenn* die Datei geladen ist und
   ohne `html.m-page` nichts verändert.
2. `assets/Motion.astro` → `src/components/`. Im Layout: Prop `motion`,
   `{motion && <Motion head />}` in den `<head>`-Slot,
   `{motion && <Motion />}` ans Ende von `<body>`. *Fertig, wenn* auf einer
   Seite mit `motion` `<html class="m-page m-on">` (Desktop) steht und auf
   Seiten ohne die Prop keine Klasse.
3. Zeiger-Effekte: lädt das Projekt `prop-for-that` (`pointer-local`), nichts
   weiter tun. Sonst `assets/motion-pointer.js` als zweites Inline-Script —
   schreibt dieselben Variablen.
4. Sections auszeichnen (API unten). Bestehende Section-Observer, die nur
   ein- oder ausblenden, **ersetzen**, nicht danebenstellen. *Fertig, wenn*
   `grep -n IntersectionObserver` in den Section-Komponenten nur noch
   Spezialfälle zeigt (Scrollspy, Canvas-Renderer).
5. `scripts/check-motion.mjs <url>` → Exit 0 in allen drei Modi.

## Markup-API

| Attribut | Wirkung | Weg |
|---|---|---|
| `data-reveal="up\|fade\|scale\|left\|right\|blur\|clip"` | blendet einmal ein | Runtime (Maus) / Timeline (Touch) |
| `data-stagger="…"` | direkte Kinder nacheinander (Canvas/Script ausgenommen) | dto. |
| `data-split` | Überschrift wortweise | dto., Split per Runtime |
| `data-draw` + `pathLength="1"` | SVG-Strich zeichnet sich; fertig: `MotionMark.astro` | dto. |
| `data-count="400"` | zählt hoch, Endwert steht serverseitig im Text | Runtime |
| `data-play` | CSS-Loops darin laufen nur im Sichtfeld | Runtime |
| `data-magnetic` + `data-props-for="pointer-local"` | folgt dem Zeiger (`--m-pull`, Default 16 %) | nur CSS |
| `data-spotlight` + `data-props-for="pointer-local"` | Lichtkegel folgt dem Zeiger | nur CSS |
| `data-parallax` (`--m-speed`) | gegenläufige Verschiebung | Scroll-Timeline |
| `data-scrub="clip\|scale"` | Fläche öffnet sich / wächst mit dem Scroll | Scroll-Timeline |
| `.m-stack` + Kinder mit `--m-i`/`--m-n` | Kartenstapel, vorige tritt zurück | Sticky + Timeline |
| `style="--m-delay: 200ms"` | zusätzliche Verzögerung | — |

Dosierung: Split auf Section-Überschriften, Stagger auf Listen/Grids, höchstens
ein Strich und ein Stapel pro Seite, magnetisch nur Primär-CTAs. Fließtext
nicht splitten (60 Wörter × 45 ms = 2,7 s).

## GSAP → System

| GSAP | hier |
|---|---|
| ScrollTrigger `toggleClass` + `once` | `data-reveal` / `data-stagger` |
| ScrollTrigger `scrub` | `animation-timeline: view()` (`data-parallax`, `data-scrub`) |
| ScrollTrigger `pin` | `position: sticky` (`.m-stack`) |
| SplitText | `data-split` (Wörter, nicht Zeichen — Screenreader lesen den Satz normal) |
| DrawSVGPlugin | `pathLength="1"` + `stroke-dashoffset` (`data-draw`) |
| `quickTo` / Magnet | `data-magnetic` über Pointer-Variablen |
| ScrollSmoother / Lenis | bewusst weggelassen: nativer Scroll ist der Kern der Glätte |
| Timelines/Springs in Islands | `motion` (motion.dev), lazy importiert |

## Budget

`motion.css` ≈ 1,4 KB, Runtime ≈ 1,3 KB (min+gz; inline unminifiziert ≈ 2,4 KB
gz). Keine Dependency. Neue Effekte gehören als Keyframe + Attribut in
`motion.css`; eine zweite Runtime oder eine Library für Reveals ist ein
Rückschritt.
