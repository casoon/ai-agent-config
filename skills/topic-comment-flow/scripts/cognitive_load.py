#!/usr/bin/env python3
"""Kognitive Last pro H2-Abschnitt in deutschen Markdown/MDX-Artikeln (Leseliste, kein Urteil).

Aufruf:
  cognitive_load.py DATEI [--format markdown|json]
  cognitive_load.py VERZEICHNIS [--top 20]         # Artikel nach höchster Abschnittslast
  cognitive_load.py VERZEICHNIS --calibrate        # Perzentile des Bestands für die Schwellen

Signale pro H2-Abschnitt:
  neue_begriffe   Fachbegriffe, die im Artikel hier zum ersten Mal auftauchen, pro 100 Wörter.
                  Deutsch schreibt jedes Substantiv groß, Großschreibung taugt also nicht als
                  Signal. Gezählt werden Akronyme (LCP, GSC), Binnenmajuskeln (TypeScript),
                  Begriffe mit Ziffern (S-1, GPT-5) und Inline-Code.
  zahlen          Zahlen pro 100 Wörter, Jahreszahlen ausgenommen.
  verschachtelung Nebensatz-Einleitungen pro Satz (dass, weil, wenn, obwohl, ", der/die/das" …).
  satzlaenge      Wörter pro Satz im Mittel.
  vorgriffe       „dazu später“, „weiter unten“, „im nächsten Abschnitt“ …

Jedes Signal gibt 0 (unauffällig), 10 (erhöht) oder 25 (hoch). Last 50+ oder zwei hohe Signale:
überladen, 25+: erhöht. Die Schwellen sind die 75. und 90. Perzentile von rund 950 Blogartikeln
(Abschnitte ab 80 Wörtern, November 2026); bei anderem Bestand mit --calibrate neu bestimmen.
Abschnitte unter 80 Wörtern werden nicht eingestuft. Code-Blöcke, Tabellen, Imports und JSX-Tags werden übersprungen.
"""

import argparse
import json
import re
import statistics
import sys
from pathlib import Path

# (erhöht ab, hoch ab) — aus --calibrate über einen Blogbestand, 2026-11
THRESHOLDS = {
    "neue_begriffe": (2.2, 3.8),
    "zahlen": (1.7, 3.8),
    "verschachtelung": (0.6, 0.83),
    "satzlaenge": (19.8, 24.6),
    "vorgriffe": (1, 2),  # im Bestand fast nie, daher feste Schwelle statt Perzentil
}

MIN_WORDS = 80

ACRONYM = r"\b[A-ZÄÖÜ]{2,}[a-z]?\d*\b"
CAMEL = r"\b[A-Za-z]+[a-z][A-Z][A-Za-z]*\b"
WITH_DIGIT = r"\b[A-Za-z]+-?\d+(?:\.\d+)?[a-z]?\b"
TERM = re.compile(f"{ACRONYM}|{CAMEL}|{WITH_DIGIT}")
COMMON_ACRONYMS = {"KI", "IT", "EU", "USA", "UND", "ODER", "API", "URL", "HTML", "CSS", "PDF", "CEO", "FAQ"}
NUMBER = re.compile(r"(?<![\w-])\d+(?:[.,]\d+)*(?![\w-])")
YEAR = re.compile(r"^(19|20)\d\d$")
SUBORDINATE = re.compile(
    r"\b(?:dass|weil|wenn|obwohl|während|nachdem|bevor|sodass|damit|ob|falls|indem|wobei|wodurch|womit|sofern|solange|sobald)\b"
    r"|,\s(?:der|die|das|dem|den|deren|dessen|denen|welche[rsnm]?|wo|was)\b",
    re.I,
)
FORWARD = re.compile(
    r"\bdazu (?:später|gleich|unten|mehr)\b|\bweiter unten\b|\bspäter (?:mehr|im Artikel|genauer)\b"
    r"|\bim (?:nächsten|folgenden|letzten) Abschnitt\b|\bwie wir (?:noch|später) sehen\b|\bkommen wir (?:noch|später)\b",
    re.I,
)
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+(?=[„\"(A-ZÄÖÜ0-9])")
SKIP_DIRS = {"node_modules", ".git", "dist", ".astro"}


def sections(path):
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        text = text[end + 4 :] if end != -1 else text
    out, title, buf, fence = [], "(Einleitung)", [], False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith(("```", "~~~")):
            fence = not fence
            continue
        if fence or s.startswith(("|", "import ", "export ")):
            continue
        if s.startswith("## "):
            out.append((title, buf))
            title, buf = s[3:].strip(), []
            continue
        if s.startswith("#"):
            continue
        if re.match(r"([-*]|\d+\.)\s", s) and not s.endswith((".", "!", "?", ":")):
            s += "."  # Listeneintrag ist eine eigene Einheit, kein Teil eines Endlossatzes
        buf.append(s)
    out.append((title, buf))
    return [(t, " ".join(b)) for t, b in out if " ".join(b).strip()]


def measure(title, raw, seen):
    code_terms = re.findall(r"`([^`]+)`", raw)
    text = re.sub(r"`[^`]*`", " ", raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    words = re.findall(r"\b\w[\w-]*\b", text)
    n = max(len(words), 1)
    sentences = [s for s in SENTENCE_END.split(text) if re.search(r"\w", s)] or [text]

    new = 0
    for term in [t.strip() for t in code_terms] + TERM.findall(text):
        key = term.lower()
        if term.upper() in COMMON_ACRONYMS or YEAR.match(term) or key in seen:
            continue
        seen.add(key)
        new += 1
    numbers = [m for m in NUMBER.findall(text) if not YEAR.match(m)]
    values = {
        "neue_begriffe": round(new / n * 100, 1),
        "zahlen": round(len(numbers) / n * 100, 1),
        "verschachtelung": round(sum(len(SUBORDINATE.findall(s)) for s in sentences) / len(sentences), 2),
        "satzlaenge": round(n / len(sentences), 1),
        "vorgriffe": len(FORWARD.findall(text)),
    }
    score, high = 0, []
    for key, value in values.items():
        mid, top = THRESHOLDS[key]
        if value >= top:
            score += 25
            high.append(key)
        elif value >= mid:
            score += 10
    level = "überladen" if score >= 50 or len(high) >= 2 else ("erhöht" if score >= 25 else "unauffällig")
    if n < MIN_WORDS:  # Dichten pro 100 Wörter kippen bei kurzen Abschnitten
        score, high, level = 0, [], "zu kurz"
    return {"abschnitt": title, "woerter": n, **values, "last": score, "hoch": high, "einstufung": level}


def analyze(path):
    seen = set()
    rows = [measure(t, body, seen) for t, body in sections(path)]
    total = sum(r["woerter"] for r in rows) or 1
    mean = round(sum(r["last"] * r["woerter"] for r in rows) / total)
    return {"file": str(path), "last_gewichtet": mean, "max": max((r["last"] for r in rows), default=0), "abschnitte": rows}


def files_in(root):
    for p in sorted(root.rglob("*")):
        if p.suffix in (".md", ".mdx") and not SKIP_DIRS.intersection(p.parts):
            yield p


def to_markdown(r):
    out = [f"# Kognitive Last: {r['file']}", "", f"Gewichtete Last {r['last_gewichtet']}, höchster Abschnitt {r['max']}", ""]
    out.append("| Abschnitt | Wörter | neue Begriffe | Zahlen | Nebensätze/Satz | Wörter/Satz | Vorgriffe | Last | Einstufung |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for s in r["abschnitte"]:
        mark = lambda k: f"**{s[k]}**" if k in s["hoch"] else str(s[k])
        out.append(
            f"| {s['abschnitt'][:60]} | {s['woerter']} | {mark('neue_begriffe')} | {mark('zahlen')} | "
            f"{mark('verschachtelung')} | {mark('satzlaenge')} | {mark('vorgriffe')} | {s['last']} | {s['einstufung']} |"
        )
    return "\n".join(out)


def calibrate(root):
    vals = {k: [] for k in THRESHOLDS}
    for p in files_in(root):
        for s in analyze(p)["abschnitte"]:
            if s["woerter"] >= MIN_WORDS:
                for k in vals:
                    vals[k].append(s[k])
    for k, v in vals.items():
        q = statistics.quantiles(v, n=20)
        print(f"{k:16} p50 {q[9]:6}  p75 {q[14]:6}  p90 {q[17]:6}  (n={len(v)})")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--top", type=int, default=20)
    ap.add_argument("--calibrate", action="store_true")
    args = ap.parse_args()
    path = Path(args.path)
    if not path.exists():
        print(f"Fehler: {path} nicht gefunden", file=sys.stderr)
        sys.exit(2)
    if path.is_dir():
        if args.calibrate:
            calibrate(path)
            return
        results = sorted((analyze(p) for p in files_in(path)), key=lambda r: (r["max"], r["last_gewichtet"]), reverse=True)
        if args.format == "json":
            print(json.dumps(results[: args.top], ensure_ascii=False, indent=2))
        else:
            for r in results[: args.top]:
                worst = max(r["abschnitte"], key=lambda s: s["last"])
                print(f"{r['max']:3} {r['last_gewichtet']:3}  {r['file']}  → {worst['abschnitt'][:50]}")
        return
    r = analyze(path)
    print(json.dumps(r, ensure_ascii=False, indent=2) if args.format == "json" else to_markdown(r))


if __name__ == "__main__":
    main()
