---
name: lean-web-effects
description: Disziplin für hochwertige Web-Effekte mit minimalem JavaScript — Effekte zuerst in CSS und nativem HTML lösen, JS-Bibliotheken nur mit Begründung. Nutzen beim Bauen oder Nachbauen von Landingpages, Scroll-, Hover- und Reveal-Effekten, Akkordeons, Dropdowns, Marquees, Count-ups, Glow-Rahmen, Floating-Elementen — und immer dann, wenn gsap, framer-motion, lenis, aos, swiper, lottie, alpine oder jQuery als Abhängigkeit erwogen wird. Auch beim Analysieren einer fremden Seite („wie funktionieren die Effekte“). Ergänzt motion-design (Tokens, Performance) um die Frage, ob überhaupt JS nötig ist.
---

# Lean Web Effects

Vorbild: hypercitations.com — keine einzige JS-Bibliothek, Effekte aus CSS, nativem HTML und ein paar Dutzend Zeilen Inline-JS. Hochwertig heißt nicht schwer.

## Regel

Jeder Effekt durchläuft die Leiter von oben nach unten und stoppt bei der ersten Stufe, die reicht:

1. **Natives HTML** — `<details>`, `<dialog>`, `popover`, `:target`, `<button aria-expanded>`.
2. **CSS** — Transitions, `@keyframes`, `@property`, `animation-timeline`, Container Queries.
3. **Kleines eigenes JS** — `IntersectionObserver`, `requestAnimationFrame`, wenige Zeilen, ohne Abhängigkeit, in einer Datei.
4. **Bibliothek** — nur wenn 1–3 nachweislich nicht reichen (z. B. Pfadmorphing, Physik, komplexe Timelines). Begründung nennen, Größe nennen, Alternative nennen.

Neue Dependency ohne diese Begründung: nein.

## Rezepte (CSS/HTML zuerst)

| Effekt | Mittel |
|---|---|
| Scroll-Reveal | `IntersectionObserver`, einmalig `.is-in` setzen, Transition auf `opacity` + `transform` (~0,77 s ease-in-out, Trigger bei ~20 % Sichtbarkeit via `rootMargin`) |
| Roll-Hover am Button | Label mit `text-shadow: 0 var(--roll) 0 currentColor`, bei Hover `translateY(-var(--roll))`, Spring-`cubic-bezier` |
| Rotierender Glow-Rand | `conic-gradient` auf großem Pseudo-Element, `animation: rotate`; Variante mit `@property --angle` |
| Floating-Chips | `@keyframes` `translateY` ±10 px, verschiedene Dauern (z. B. 2,1 s / 2,6 s) |
| Marquee | Track doppelt, `translateX(-50%)` linear endlos; Geschwindigkeit über Dauer |
| Orbit | rotierender Container, Kinder per Gegenrotation aufrecht |
| Akkordeon | `<details>`; Animation über `::details-content` + `interpolate-size` (mit Fallback ohne Animation) |
| Zustandswechsel-Demo (Schalter, Status) | zwei überlagerte Zustände, `@keyframes` blendet im Wechsel |
| Linien-Reveal im Chart | `clip-path: inset(0 100% 0 0)` → `inset(0)` (robuster als `stroke-dashoffset` mit `non-scaling-stroke`) |
| Count-up | Endwert steht im HTML (`data-count`), JS zählt nur hoch; ohne JS bleibt der Endwert sichtbar |
| Wort-für-Wort-Highlight | Wörter in Spans, Klasse nach Scrollfortschritt |
| Glas-Chip | `backdrop-filter: blur()` + halbtransparente Fläche |
| Dropdown | Hover nur bei `(hover: hover)`, dazu Chevron-Button, Esc, Klick außerhalb |

## Verbindlich

- **Progressive Enhancement:** Ohne JS ist alles sichtbar und bedienbar. Reveal-Zustände (`opacity: 0`) nur setzen, wenn JS läuft (Klasse `js-motion` auf `<html>`).
- **`prefers-reduced-motion: reduce`:** Animationen und Transitions aus, Endzustand sofort zeigen.
- **Nur kompositierte Eigenschaften** animieren (`transform`, `opacity`, `clip-path`), nie Layout.
- **Natives Scrollen** als Standard. Smooth-Scroll-Libraries (Lenis o. ä.) nur, wenn der Effekt am Scrollweg hängt und eine Entscheidung dafür dokumentiert ist.
- **Ein Skript, keine Plugins:** Effekt-JS als kleine ES-Module pro Seite oder geteilt (`shared/reveal.js`), keine Framework-Hydration für statische Seiten.
- **Design Tokens statt Magic Numbers:** Dauern, Easings und Abstände als Custom Properties.

## Fremde Seite analysieren

1. HTML abrufen, `<script src>` und `import`/`modulepreload` auflisten — meist ist die Antwort „keine Libs“.
2. CSS nach `@keyframes`, `animation-timeline`, `@property`, `::details-content`, `backdrop-filter`, `@container` durchsuchen.
3. Inline-Skripte lesen (oft nur `IntersectionObserver`).
4. Erst dann nachbauen: eigener Code, keine Fremd-Assets, Marken-Icons und Schriften nicht kopieren.

## Kontrolle vor Abschluss

- `grep` auf Abhängigkeiten in `package.json`: nur Dependencies, die der Leiter standhalten.
- Seite ohne JS öffnen: alles lesbar?
- Reduced Motion in den DevTools testen.
- Build-Größe notieren (JS-Anteil der Seite).
