---
name: web-asset-generator
description: Generiert Favicons/App-Icons (PWA-Manifest) und Open-Graph-Bilder aus einem Quell-Logo via sharp — folgt der bestehenden Namenskonvention aus manifest.json. Nutzen beim Aufsetzen eines neuen Projekts/Landingpage oder wenn manifest.json auf fehlende Icon-Dateien verweist. Nicht für Blog-Teaser-Bilder oder allgemeine Bildoptimierung/Responsive-Images (siehe image-to-webp).
---

# Web Asset Generator

Erzeugt Icon-Set und Open-Graph-Bild aus einem einzelnen Quell-Logo (SVG/PNG/WebP), ohne neue Abhängigkeit — nutzt das `sharp` des Zielprojekts. Die Skripte lösen `sharp` vom Arbeitsverzeichnis aus auf, also im Projekt-Root bzw. App-Verzeichnis starten. Fehlt `sharp` dort, nicht ungefragt installieren.

## Gotchas

- **Dateinamen folgen der CASOON-Konvention.** Das Skript schreibt `apple_touch_icon_180.png`, `icon-192.png`, `icon-512.png`, `icon-512-maskable.png` (Unterstrich bei `apple_touch_icon_180.png`!) — keine Standard-PWA-Defaults. Vorher `manifest.json` bzw. `<link rel="icon">` des Zielprojekts prüfen; weichen die Namen ab, die erzeugten Dateien umbenennen statt das Manifest anzupassen.
- **Apple-Touch-Icon muss opak sein.** iOS ignoriert Alpha und kann Transparenz schwarz rendern — das Skript flatten't deshalb auf `--bg` (Default `#ffffff`).
- **Maskable Icon braucht eine Safe-Zone.** Das OS legt eine runde/eckige Maske über `icon-512-maskable.png`. Inhalt sitzt deshalb zentriert auf ~80 % Fläche vor solidem Hintergrund, nicht randabschneidend wie bei `icon-512.png`.
- **OG-Bild ist WebP, 1200×630.** `og:image:width`/`og:image:height` im Layout des Projekts passend setzen.
- **Zielordner `public/og/`** — in CASOON-Repos per `.gitignore` als „Generated OG images" vorgesehen. Im Zielprojekt prüfen, ob generierte Bilder committet oder ignoriert werden.
- **Kein Text-Wrapping.** `generate-og-image.mjs` rendert `--title` einzeilig per SVG-Overlay. Lange Titel (>~40 Zeichen) laufen über den Rand — kurze Taglines verwenden, sonst Logo ohne Titel generieren und Text separat im Design-Tool ergänzen.
- **Keine `.ico`-Generierung.** Bewusst weggelassen, da moderne Browser `<link rel="icon" type="image/png">` unterstützen und `favicon.svg` bereits als Fallback existiert — keine zusätzliche ico-Library nötig.

## Verwendung

```bash
# Icon-Set (apple_touch_icon_180.png, icon-192.png, icon-512.png, icon-512-maskable.png)
node ~/.claude/skills/web-asset-generator/scripts/generate-icons.mjs <logo.svg|png> <public-dir> --bg="#f3efee"

# Open-Graph-Bild (1200x630 WebP)
node ~/.claude/skills/web-asset-generator/scripts/generate-og-image.mjs <logo.svg|png> <public-dir>/og/<name>.webp \
  --title="Kurzer Claim" --bg="#1e293b" --textColor="#ffffff"

# OG-Bild ohne Logo, nur Text
node ~/.claude/skills/web-asset-generator/scripts/generate-og-image.mjs - <public-dir>/og/<name>.webp --title="..." --bg="#1e293b"
```

`--bg` sollte aus `manifest.json` → `theme_color`/`background_color` übernommen werden, damit Icon-Hintergrund und PWA-Theme konsistent bleiben.

Nach dem Generieren: erzeugte Dateien gegen `manifest.json` des Zielprojekts abgleichen (Pfade/Größen müssen exakt matchen) und `og:image`/`twitter:image` in der Layout-Komponente des Projekts auf das neue Bild zeigen lassen, falls abweichend vom Default.
