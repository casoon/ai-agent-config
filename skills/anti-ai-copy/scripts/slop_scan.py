#!/usr/bin/env python3
"""Verdachts-Scan auf KI-Verräter in Website-Content (keine KI-Erkennung, nur Priorisierung).

Aufruf: slop_scan.py PFAD... [--ext md,mdx] [--top 20] [--details] [--fail-on-hard]
HART = Hausregel oder typografischer Fehler, immer ersetzen. WEICH = Muster, das erst in Häufung
auffällt; gezählt pro 1000 Wörter. Code-Blöcke, Inline-Code und .astro-Frontmatter werden übersprungen.
Wörterbücher (.ts, .js, .mjs, .json) werden als Schlüssel-Wert-Paare gelesen: geprüft werden nur die
Texte, und Schlüssel wie *.title, *.heading oder *.kicker gelten als Überschrift.
Exit 1 nur mit --fail-on-hard und mindestens einem harten Befund.
"""

import argparse
import re
import sys
from pathlib import Path

SKIP_DIRS = {"node_modules", ".git", "dist", ".astro", ".next", "target", "vendor", ".venv", "build", ".wrangler"}
SKIP_FILES = {"CHANGELOG.md", "LICENSE.md"}

# Harte Befunde: Hausregeln und Fehler, die nie in fertigen Text gehören
HARD = {
    "geviertstrich": re.compile("—"),  # nur in deutschem Text hart, siehe scan_file
    "utm-chatbot": re.compile(r"utm_source=(chatgpt|openai|copilot)|referrer=grok"),
    "chatbot-rest": re.compile(
        r"Ich hoffe, (das|dies) hilft|Gute Frage!|Gerne!|Als KI-Sprachmodell|Lass mich wissen, ob"
        r"|I hope this helps|As an AI language model|Great question!|Let me know if you"
    ),
    "platzhalter": re.compile(r"\[[^\]]*(einfügen|ergänzen|insert|placeholder)[^\]]*\]|\b20\d\d-xx-xx\b|Lorem ipsum dolor", re.I),
    "checkliste": re.compile(r"^\s*[-*] \[[ xX]\] "),
    "emoji-deko": re.compile(r"^(#{1,6}|\s*[-*])\s.*[\U0001F300-\U0001FAFF✅✨❌]"),
}

# Weiche Befunde: erst die Dichte ist ein Signal
SOFT = {
    "korrektive-rahmung": re.compile(
        r"\bnicht einfach\b|\bzu verstehen, nicht\b|\bist kein[e]? [^.,;]{1,40}, sondern\b|\beher [^.,;]{1,40} als\b"
        r"|\bbedeutet nicht, dass\b|\bnot just\b|\bisn't (just|about)\b|\brather than\b",
        re.I,
    ),
    "nicht-nur-sondern": re.compile(r"\bnicht nur\b[^.!?]{0,80}\bsondern\b|\bnot only\b[^.!?]{0,80}\bbut\b", re.I),
    "mehr-als-ein": re.compile(r"\bmehr als (ein|eine|einen|nur)\b|\bmore than (just )?a\b", re.I),
    "wichtigkeit": re.compile(
        r"\b(ist|sind|wird) (so |besonders )?(wichtig|entscheidend|zentral), (weil|denn)\b|\bDas zählt\b"
        r"|\bWarum das (wichtig ist|zählt)\b|\bmacht den Unterschied\b|\bthis matters\b|\bwhy (this|it) matters\b"
        r"|\bes ist wichtig zu beachten\b|\bit'?s (important|worth) (to note|noting)\b",
        re.I,
    ),
    "signposting": re.compile(
        r"\bTauchen wir\b|\bWerfen wir einen Blick\b|\bLass(t)? uns\b|\bStellen Sie sich vor\b|\bStell dir vor\b"
        r"|\blet'?s (dive|delve|take a look)\b|\bdelve\b",
        re.I,
    ),
    "aufblaehung": re.compile(
        r"\b(Meilenstein|Wendepunkt|Paradigmenwechsel|Game-?Changer|bahnbrechend\w*|revolutionär\w*|nahtlos\w*"
        r"|ganzheitlich\w*|vielschichtig\w*|facettenreich\w*|entfesseln|unterstreicht|im Herzen (von|der|des)"
        r"|Reise durch|testament to|tapestry|pivotal|seamless\w*|groundbreaking)\b",
        re.I,
    ),
    "zusammenfassung": re.compile(
        r"\bZusammenfassend\b|\bKurz gesagt\b|\bAbschließend lässt sich\b|\bIn summary\b|\bIn short\b", re.I
    ),
    "fett-inline-header": re.compile(r"^\s*[-*] \*\*[^*]{1,40}:\*\*"),  # einmal pro Liste gezählt
}
# Überschriften: geprüft wird nur der Überschriftentext (Markdown-Heading, title/subtitle im Frontmatter,
# <h1>–<h6> in .astro/.html, Wörterbuch-Schlüssel auf HEADING_KEY)
COUNT = (
    r"\d+|\{\w+\}|zwei|drei|vier|fünf|sechs|sieben|acht|neun|zehn|elf|zwölf|dreizehn|vierzehn|fünfzehn"
    r"|sechzehn|siebzehn|achtzehn|neunzehn|zwanzig|dreißig|hundert|two|three|four|five|six|seven|eight|nine"
    r"|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|hundred"
)
COUNT_START = re.compile(rf"^[\s„\"']*(?:{COUNT})(?!\w)", re.I)
BRAND_SUFFIX = re.compile(r"\s+[—–|·]\s+[^—–|·]+$")  # „Seitentitel — Marke“
SENTENCE_BREAK = re.compile(r"[.!?]\s+\S")
PARTICIPLE_DE = re.compile(r"\b\w*ge\w{2,}(?:t|en)\b|\b\w{3,}iert\b", re.I)
HEADING_HARD = {
    "fazit-heading": re.compile(r"^(Fazit|In conclusion|Conclusion)\b", re.I),
    "was-wirklich-heading": re.compile(r"\bWas\b.*\b(wirklich|bedeutet|verändert|zeigt)\b"),
}
HEADING_KEY = re.compile(r"(^|[._-])(title|heading|headline|kicker|eyebrow|tagline|h[1-6])$", re.I)
SERIES_LIMIT = 3  # so viele Zahl-Überschriften auf einer Seite sind ein Muster, kein Zufall


def heading_findings(heading, lang):
    """Befunde zu einem Überschriftentext: (Name, hart?)."""
    text = BRAND_SUFFIX.sub("", heading.strip()).rstrip("\"“”'")
    # Eine echte Frage („Was zeigt die Kugel?“) ist kein „Was X wirklich bedeutet“-Titel
    found = [(name, True) for name, pattern in HEADING_HARD.items()
             if pattern.search(text) and not (name == "was-wirklich-heading" and text.endswith("?"))]
    sentences = bool(SENTENCE_BREAK.search(text)) or text.endswith(".")
    if COUNT_START.match(text) and sentences:
        found.append(("zahl-pointe", True))  # „Fünf Arten, an einer Seite zu scheitern.“
    elif SENTENCE_BREAK.search(text) and len(text) < 100:
        found.append(("stakkato-ueberschrift", False))  # „Klein anfangen. Groß denken.“
    if lang == "de" and "," in text and not sentences and len(PARTICIPLE_DE.findall(text)) >= 2:
        found.append(("telegramm", False))  # „Vierzehn Barrieren eingebaut, ein Werkzeug darübergeschickt“
    return found


DASH = re.compile(" – ")  # Halbgeviert ist korrekt, nur die Dichte wird separat ausgewiesen
DASH_LIMIT = 8  # pro 1000 Wörter; darüber ersetzt der Strich Komma, Doppelpunkt und Klammer

FENCE = re.compile(r"^\s*(```|~~~)")
FRONTMATTER_KEY = re.compile(r"^(\w+)\s*:")
TEXT_KEYS = {"title", "subtitle", "description", "excerpt", "summary", "lead", "teaser", "intro"}
INLINE_CODE = re.compile(r"(`+).+?\1")
WORD = re.compile(r"[A-Za-zÄÖÜäöüß]{2,}")
DE_WORDS = {"und", "der", "die", "das", "nicht", "ist", "mit", "auch", "sich", "ein", "eine", "für"}
EN_WORDS = {"the", "and", "is", "of", "to", "with", "that", "for", "this", "are", "not", "it"}


def iter_files(paths, exts):
    for raw in paths:
        path = Path(raw)
        if path.is_file():
            yield path
            continue
        for file in path.rglob("*"):
            if file.is_file() and file.suffix.lstrip(".") in exts and file.name not in SKIP_FILES:
                if not SKIP_DIRS.intersection(file.parts):
                    yield file


DICT_SUFFIXES = {".ts", ".js", ".mjs", ".cjs", ".json"}
DICT_ENTRY = re.compile(
    r"""(?:(['"])([\w.\-]+)\1|\b([A-Za-z_]\w*))\s*:\s*(['"`])((?:\\.|(?!\4)[^\\])*)\4""", re.S
)
MD_HEADING = re.compile(r"^#{1,6}\s+(.*)")
FRONTMATTER_HEADING = re.compile(r"^(?:title|subtitle):\s*['\"]?(.*?)['\"]?\s*$")
HTML_HEADING = re.compile(r"<h[1-6][^>]*>(.*?)</h[1-6]>", re.I)
TAG = re.compile(r"<[^>]+>|\{[^}]*\(.*?\)[^}]*\}")


def dict_entries(path):
    """Texte eines Wörterbuchs als (Zeilennummer, Text, Überschrift oder None, Seite).

    Die Seite ist das erste Glied des Schlüssels (`home.scan.title` → `home`), damit eine Serie
    von Zahl-Überschriften nur innerhalb einer Seite zählt und nicht über das ganze Wörterbuch."""
    source = path.read_text(encoding="utf-8", errors="replace")
    for match in DICT_ENTRY.finditer(source):
        key, value = match.group(2) or match.group(3), match.group(5)
        if not re.search(r"[A-Za-zÄÖÜäöüß]{2,}\s+\S", value):
            continue  # Pfade, Kennungen, einzelne Wörter
        value = value.replace("\\'", "'").replace('\\"', '"').replace("\\n", " ")
        number = source.count("\n", 0, match.start(5)) + 1
        yield number, value, value if HEADING_KEY.search(key) else None, key.split(".")[0]


def units(path):
    """Prüfeinheiten einer Datei als (Zeilennummer, Text, Überschrift oder None, Seite)."""
    if path.suffix in DICT_SUFFIXES:
        yield from dict_entries(path)
        return
    for number, text, in_frontmatter in prose_lines(path):
        heading = None
        if in_frontmatter:
            match = FRONTMATTER_HEADING.match(text)
            heading = match.group(1) if match else None
        elif MD_HEADING.match(text):
            heading = MD_HEADING.match(text).group(1)
        elif HTML_HEADING.search(text):
            heading = TAG.sub("", HTML_HEADING.search(text).group(1)).strip() or None
        yield number, text, heading, None


def prose_lines(path):
    """Liefert (Zeilennummer, Text, ist_frontmatter) ohne Code-Blöcke und Inline-Code."""
    lines = path.read_text(encoding="utf-8", errors="replace").split("\n")
    is_astro = path.suffix == ".astro"
    markers, in_code, in_script = 0, False, False
    key = None
    for number, line in enumerate(lines, 1):
        if line.strip() == "---" and markers < 2 and (number == 1 or markers == 1):
            markers += 1
            continue
        in_frontmatter = markers == 1
        if in_frontmatter:
            # Nur Textfelder (auch mehrzeilig eingerückt) prüfen, keine Pfade, Tags oder Daten
            match = FRONTMATTER_KEY.match(line)
            if match:
                key = match.group(1)
            if is_astro or key not in TEXT_KEYS:
                continue
        if re.match(r"^\s*<(script|style)\b", line):
            in_script = True
        if in_script:
            in_script = not re.search(r"</(script|style)>", line)
            continue
        if not in_frontmatter and FENCE.match(line):
            in_code = not in_code
            continue
        if in_code:
            continue
        yield number, INLINE_CODE.sub("", line), in_frontmatter


def language(words):
    lowered = [w.lower() for w in words]
    de = sum(w in DE_WORDS for w in lowered)
    en = sum(w in EN_WORDS for w in lowered)
    return "de" if de >= en else "en"


def scan_file(path):
    entries = list(units(path))
    words = [w for _, text, _, _ in entries for w in WORD.findall(text)]
    lang = language(words)
    hard, soft = [], []
    dashes = 0
    previous_line = -1
    counted = {}
    for number, text, heading, page in entries:
        dashes += len(DASH.findall(text))
        if heading:
            for name, is_hard in heading_findings(heading, lang):
                (hard if is_hard else soft).append((number, name, heading))
            if COUNT_START.match(heading.strip()):
                counted.setdefault(page, []).append((number, heading))
        for name, pattern in HARD.items():
            for _ in pattern.finditer(text):
                if name == "geviertstrich" and lang == "en":
                    soft.append((number, "geviertstrich-en", text))
                else:
                    hard.append((number, name, text))
        for name, pattern in SOFT.items():
            matches = len(pattern.findall(text))
            if name == "fett-inline-header":
                if matches and number != previous_line + 1:
                    soft.append((number, name, text))
                if matches:
                    previous_line = number
                continue
            soft.extend((number, name, text) for _ in range(matches))
    for series in counted.values():
        if len(series) >= SERIES_LIMIT:
            # Dieselbe Form über mehrere Überschriften: jede für sich harmlos, zusammen ein Schema
            hard.append((series[0][0], "zahl-serie", " / ".join(h for _, h in series)))
    per_k = len(soft) / max(len(words), 1) * 1000
    dash_k = dashes / max(len(words), 1) * 1000
    return {"path": path, "lang": lang, "words": len(words), "hard": hard, "soft": soft, "per_k": per_k, "dash_k": dash_k}


HARD_NAMES = set(HARD) | set(HEADING_HARD) | {"zahl-pointe", "zahl-serie"}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--ext", default="md,mdx", help="Dateiendungen, kommagetrennt (z. B. md,mdx,astro)")
    parser.add_argument("--top", type=int, default=20, help="so viele auffälligste Dateien listen")
    parser.add_argument("--min-words", type=int, default=150, help="kürzere Dateien nicht ranken")
    parser.add_argument("--details", action="store_true", help="jeden Befund mit Zeilennummer ausgeben")
    parser.add_argument("--fail-on-hard", action="store_true")
    options = parser.parse_args(argv)

    exts = set(options.ext.split(","))
    results = [scan_file(f) for f in iter_files(options.paths, exts)]

    if options.details:
        for result in results:
            print(f"{result['path']} ({result['lang']}, {result['words']} W, {result['per_k']:.1f} weich/1000, "
                  f"{result['dash_k']:.1f} –/1000)")
            for kind, hits in (("HART", result["hard"]), ("WEICH", result["soft"])):
                for number, name, text in sorted(hits):
                    print(f"  {kind:5} {number:>5} {name:20} {text.strip()[:110]}")
        return 1 if options.fail_on_hard and any(r["hard"] for r in results) else 0

    if not results:
        print("Keine Dateien gefunden.")
        return 0

    totals = {}
    for result in results:
        for _, name, _ in result["hard"] + result["soft"]:
            kind = "HART " if name in HARD_NAMES and not (name == "geviertstrich" and result["lang"] == "en") else "WEICH"
            totals[(kind, name)] = totals.get((kind, name), 0) + 1
    words = sum(r["words"] for r in results)
    langs = {lang: sum(r["lang"] == lang for r in results) for lang in ("de", "en")}
    print(f"{len(results)} Dateien ({langs['de']} de, {langs['en']} en), {words} Wörter Fließtext")
    print(f"Dateien mit harten Befunden: {sum(bool(r['hard']) for r in results)}")
    for (kind, name), count in sorted(totals.items(), key=lambda item: (item[0][0], -item[1])):
        print(f"  {kind} {name:22} {count}")

    ranked = [r for r in results if r["words"] >= options.min_words]
    ranked.sort(key=lambda r: (len(r["hard"]) / max(r["words"], 1) * 1000 + r["per_k"]), reverse=True)
    dash_files = sum(r["dash_k"] >= DASH_LIMIT for r in ranked)
    print(f"Dateien mit mehr als {DASH_LIMIT} Halbgeviertstrichen pro 1000 Wörter: {dash_files}")
    print(f"\nAuffälligste {min(options.top, len(ranked))} Dateien (hart + weich pro 1000 Wörter):")
    for result in ranked[: options.top]:
        print(f"  {len(result['hard']):>4} hart  {result['per_k']:>5.1f} weich/1000  {result['dash_k']:>5.1f} –/1000"
              f"  {result['words']:>6} W  {result['path']}")

    has_hard = any(r["hard"] for r in results)
    return 1 if options.fail_on_hard and has_hard else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
