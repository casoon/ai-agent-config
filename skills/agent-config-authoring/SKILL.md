---
name: agent-config-authoring
description: Konventionen für die Projekt-Config-Ebene der Coding-Agenten (CLAUDE.md / AGENTS.md / GEMINI.md) — Verhaltens-Baseline, Hierarchie, Token-Effizienz, Multi-Tool-Symlinks. Vor allem: die Entscheidung, was in CLAUDE.md gehört vs. in einen Skill vs. Auto-Memory vs. knowledge-base. Nutzen beim Aufsetzen/Verbessern von Projekt-Config. NICHT für das Schreiben einzelner Skills (→ skill-authoring).
---

# Agent-Config-Authoring

Steuerung verlagert sich von Einzel-Prompts zu **dauerhaft gepflegten Projektdateien**. Behandle `CLAUDE.md` wie `README.md`/`.editorconfig`/CI — Teil des Projekts, versioniert, wiederholbar. Diese Datei = die *immer-aktive* Ebene; Skills/Memory/Wissensbasis sind die *bei-Bedarf*-Ebenen.

## Prüffrage für jede Zeile
**Kann der Agent das selbst im Repo finden — und würde er dort suchen?** Dann gehört es nicht in CLAUDE.md. Ordnerstruktur, Tech-Stack, Scripts aus `package.json`/`Cargo.toml`, Framework-API-Wissen, allgemeine Tugenden („sauberer Code", „semantisches HTML") liest oder kann das Modell selbst. Was bleibt:

- **Nicht ableitbare Entscheidungen:** *warum* etwas so gebaut ist, wenn der Code allein zur „Korrektur" einlädt.
- **Altlasten:** Muster, die im Code noch vorkommen, aber nicht kopiert werden sollen — und was stattdessen gilt.
- **Wiederkehrende Fehler:** erst aufnehmen, wenn der Agent denselben Fehler mehrfach gemacht hat.
- **Konkrete Projektregeln** mit Ort und Befehl (Deploy-Weg, Check vor Commit), nicht als Gesinnung formuliert.

## Was gehört wohin (Kern-Entscheidung)
| Ebene | Inhalt | Merkmal |
|---|---|---|
| **CLAUDE.md / AGENTS.md** | Projektweite, nicht ableitbare Regeln und Entscheidungen | **immer geladen**, ganz → Ziel < 200 Zeilen |
| **`CLAUDE.local.md`** | persönliche Projekt-Vorgaben | gitignored, existiert nur im eigenen Worktree |
| **`~/.claude/CLAUDE.md`** | Arbeitsweise über alle Projekte | global |
| **`.claude/rules/*.md`** | Regeln für einen Bereich (`paths:`-Frontmatter) | lädt erst, wenn passende Datei gelesen/geändert wird; ohne `paths:` immer |
| **Unterordner-`CLAUDE.md`** | Regeln für ein Paket/App im Monorepo | lädt erst beim Zugriff auf den Ordner |
| **Skill** ([[skill-authoring]]) | mehrstufige Abläufe, getriggertes Domänenwissen | lädt nur bei Bedarf |
| **Hook / `permissions.deny`** | was *nie* passieren darf oder *immer* laufen muss | technisch erzwungen |
| **Auto-Memory** (`MEMORY.md`) | gelernte Präferenzen + Feedback | nur erste 200 Zeilen / 25 KB geladen |
| **knowledge-base** ([[knowledge-base]]) | belegte Projekt-/Domänenfakten mit Herkunft | kompiliert, verlinkt, gelintet |

Faustregel: **immer-relevant + nicht ableitbar → CLAUDE.md**; **nur für einen Bereich → rules/ oder Unterordner**; **Ablauf → Skill**; **muss garantiert sein → Hook/Permission**; **Präferenz → Memory**; **belegbarer Fakt → knowledge-base**.

**`@imports` sparen nichts:** importierte Dateien laden zusammen mit der importierenden CLAUDE.md. Aufteilen per Import ist Ordnung, keine Kontext-Ersparnis — dafür `.claude/rules/` mit `paths:` oder Unterordner-CLAUDE.md nehmen.

## CLAUDE.md ist Kontext, keine Durchsetzung
`IMPORTANT`, `NEVER`, `YOU MUST` erhöhen die Gewichtung, garantieren aber nichts. Was nicht passieren darf (Secrets lesen, `git push --force`, Deploy ohne Freigabe) gehört in `permissions.deny` bzw. einen PreToolUse-Hook; was immer passieren muss (Format, Lint nach Edit) in einen PostToolUse-Hook. In CLAUDE.md bleibt höchstens ein Satz, *warum* die Sperre existiert. Sicherheitsrelevante Hooks beim Entschlacken nie mit entfernen.

## Bestehende CLAUDE.md entschlacken
1. Jede Zeile gegen die Prüffrage halten. Ableitbares streichen, Bereichsspezifisches nach `.claude/rules/` oder in die Unterordner-CLAUDE.md, Abläufe in einen Skill, harte Verbote in Settings/Hooks.
2. Alles streichen, was ein Skill schon trägt (Framework-Breaking-Changes, a11y-Regeln, Script-Muster) — ein Verweis „→ `<skill>` Skill" genügt, oft nicht einmal der.
3. Veraltetes und Falsches prüfen: Pfade, Befehle, Versionen gegen das Repo abgleichen. Template-Kopien (Kopf „… Template – Project Guidelines" in einem Kundenprojekt) sind ein sicheres Zeichen.
4. Mit `/doctor prompt-audit [path]` (Claude Code ≥ 2.1.283) gegenprüfen; `/context all` zeigt, was tatsächlich geladen ist. Der `InstructionsLoaded`-Hook protokolliert, wann welche Datei nachgeladen wird.
5. Ältere Regeln regelmäßig hinterfragen: was ein schwächeres Modell brauchte, braucht das aktuelle oft nicht mehr.

## Verhaltens-Baseline (Karpathy)
Fünf Regeln als Einstieg für nahezu jedes Projekt — knapp, ausführbar formuliert:
1. Erst nachdenken, dann programmieren.
2. Bei Unklarheit nachfragen statt raten.
3. Nur den nötigen Code schreiben.
4. Nur die angeforderten Stellen ändern.
5. Vorab definieren, wann eine Aufgabe „fertig" ist.
Effekt: weniger Halluzination, weniger unnötige Refactorings, präzisere Änderungen — etwas langsamer, deutlich zuverlässiger.

## Hierarchie
**global** (`~/.claude/CLAUDE.md`) → **projekt** (Repo-Root + `CLAUDE.local.md`, beide beim Start) → **ordnerspezifisch** (erst beim Zugriff auf den Ordner). Übergeordnete Verzeichnisse bis zum Root laden beim Start mit. Generell oben, spezifisch unten; Ordner-Config nur, wo sich Regeln wirklich unterscheiden.

## Multi-Tool per Symlink
Eine Quelle, auf `CLAUDE.md` + `AGENTS.md` + `GEMINI.md` verlinkt → einmal ändern, überall aktiv. (Genau das Muster dieses Repos: eine `GLOBAL.md` als Quelle.) Ideal, wenn man zwischen Claude/Codex/Gemini wechselt.

## Token-Effizienz-Modus (optional)
Füllfloskeln unterbinden: „Gute Frage…", Wiederholung der Anfrage, Höflichkeits-Schluss. Bringt spürbar kürzere Antworten (Benchmarks: bis ~60% weniger Wörter, ~12% weniger Output-Tokens). **Trade-off:** die Config-Datei selbst kostet Input-Tokens — lohnt sich bei Automatisierung, vielen Reviews, Pipelines; bei gelegentlichen Einzelanfragen kaum.

## MCP-Server: Kontextbudget
Seit Claude Code 2.1 werden MCP-Tools **deferred** geladen — vorab nur die Tool-Namen, Schemas erst bei Nutzung. Die alte Faustregel „~55k Tokens pro Server" gilt nur noch hinter einem eigenen API-Gateway (eigene Base-URL) oder bei `alwaysLoad`-Servern. Trotzdem: ungenutzte Server pro Projekt per `/mcp` abschalten, CLIs (`gh`, `wrangler`) MCP vorziehen, Kosten mit `/context` bzw. `/usage` prüfen.

## Skill-/Plugin-Scoping pro Projekt
Die **Beschreibungen aller verfügbaren Skills** stehen in jeder Session im Kontext — bei ~90 eigenen Skills plus Plugins spürbar (~30k Zeichen allein für die eigenen). Ein Router-Skill, der zur Laufzeit „entscheidet, welche Skills passen", spart nichts: die Liste ist dann trotzdem geladen, und das Matching über Beschreibungen macht das Modell ohnehin. Sparen lässt sich nur, indem irrelevante Skills **gar nicht erst gelistet** werden — einmalig beim Projekt-Setup:

- Stack aus `package.json`/Config ablesen, Skills gegen den Stack abgleichen.
- Irrelevante eigene Skills in `.claude/settings.local.json` ausblenden: `"skillOverrides": { "<skill>": "off" }`. Werte: `on` (Default), `name-only` (nur Name gelistet), `user-invocable-only` (nicht gelistet, `/name` geht noch), `off` (ganz weg). **Nicht** `hidden` — wird von der Settings-Validierung abgelehnt.
- Irrelevante Plugins pro Projekt abschalten: `"enabledPlugins": { "<plugin>@<marketplace>": false }`. Cowork-Plugins aus der Desktop-App kommen aus dem Marketplace `knowledge-work-plugins` (z.B. `finance@knowledge-work-plugins`).
- `settings.local.json` statt `settings.json`: persönliche Auswahl, global gitignored, landet nicht im Repo.
- Skills, die nur auf ausdrücklichen Aufruf laufen sollen (handoff, new-project), bekommen `disable-model-invocation: true` im Frontmatter (→ [[skill-authoring]]).
- Wirkt erst in einer **neuen Session**; mit `/context` prüfen.

## Gotchas
- **CLAUDE.md kurz halten** — sie ist immer und vollständig geladen; Doku-Ziel < 200 Zeilen pro Datei, längere Dateien senken die Befolgung.
- **Keine Projektbeschreibung:** Stack-Listen, Verzeichnisbäume und Befehlstabellen, die in `package.json`/README stehen, sind der häufigste Ballast.
- **Regeln ausführbar formulieren:** „bei Unklarheit nachfragen", nicht „sei schlau". Vgl. die Retrospektive-Disziplin in [[conversation-retrospective]].
- **Keine Secrets / Maschinen-Config** in getrackte CLAUDE.md (→ gitignore).
- **Nicht duplizieren:** was ein Skill/Memory schon trägt, nicht zusätzlich in CLAUDE.md wiederholen.
- Die Varianten (Karpathy / Token-effizient / Multi-Tool / Memory-Bank) **schließen sich nicht aus** — kombinieren.
