#!/usr/bin/env python3
"""Zieht prüfbare Behauptungen aus einem Markdown/MDX-Artikel und ordnet ihnen die Belege zu.

Aufruf:
  extract_claims.py DATEI [--format markdown|json]
  extract_claims.py DATEI --check-hash SHA256      # ist die Datei noch die geprüfte Fassung?

Das Script prüft nichts gegen das Netz. Es liefert die Arbeitsliste für den Quellenabgleich
(siehe SKILL.md): Behauptungen mit Zeile, Beleg-Links im selben Satz oder Absatz, fehlende
Zeitbezüge, Zahlen aus Titel/Subtitle, die im Text nicht vorkommen, und Zählungen, die nicht
zur folgenden Liste passen. Dazu den SHA256 der Datei, an den der Prüfbericht gebunden wird.

Exit: 0 Liste ausgegeben, 1 --check-hash passt nicht, 2 Datei nicht lesbar.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

OWN_HOSTS = ("casoon.de", "casoon.dev")

NUMBER = r"\d{1,3}(?:[.  ]\d{3})+(?:,\d+)?|\d+(?:[.,]\d+)?"
CLAIM_PATTERNS = {
    "prozent": re.compile(rf"(?:{NUMBER})\s?(?:%|Prozent\b|Prozentpunkte\b)"),
    "geld": re.compile(
        rf"(?:{NUMBER})\s?(?:Mio\.?|Mrd\.?|Millionen|Milliarden|Tsd\.?)?\s?(?:€|Euro\b|\$|US-Dollar|Dollar\b|USD\b|EUR\b)"
        rf"|(?:€|\$|US\$)\s?(?:{NUMBER})"
    ),
    "menge": re.compile(rf"(?:{NUMBER})\s?(?:Mio\.?|Mrd\.?|Millionen|Milliarden|Tausend)\b"),
    "faktor": re.compile(rf"\b(?:{NUMBER})\s?(?:x|×|-fach|fach)\b|\b(?:doppelt|dreimal|viermal|zehnmal) so\b"),
    "messwert": re.compile(rf"\b(?:{NUMBER})\s?(?:ms|s|GB|TB|MB|KB|Token|Tokens|Nutzer|Downloads|Sterne|Requests)\b"),
}
ATTRIBUTION = re.compile(
    r"\blaut\b|\bzufolge\b|\bnach (?:eigenen )?Angaben\b|\bStudie\b|\bUmfrage\b|\bBericht\b|\bBenchmark|\bErhebung\b"
    r"|\bAnalyse von\b|\baccording to\b|\bsurvey\b|\bstudy\b",
    re.I,
)
VOLATILE = re.compile(
    r"\bkostet\b|\bPreis|\bpro Monat\b|/Monat\b|\bmonatlich\b|\bVersion\s?\d|\bv\d+\.\d|\bBeta\b|\bPreview\b|\bGA\b"
    r"|\bStage \d\b|\bNutzerzahl|\baktuell\b|\bderzeit\b|\bmittlerweile\b",
)
STAND = re.compile(
    r"\bStand\b|\b(?:Januar|Februar|März|April|Mai|Juni|Juli|August|September|Oktober|November|Dezember)\s+20\d\d\b"
    r"|\b(?:Anfang|Mitte|Ende|Q[1-4])\s+20\d\d\b|\b20\d\d-\d\d(?:-\d\d)?\b|\b20\d\d\b"
)
VENDOR = re.compile(r"\b(?:laut|nach) eigenen Angaben\b|\blaut (?:Hersteller|Anbieter)\b|\bwirbt mit\b|\bverspricht\b")
QUOTE = re.compile(r"„[^“]{20,}“")
SPEECH = re.compile(r"\b(?:sagt|sagte|schreibt|schrieb|erklärt|erklärte|betont|betonte|nennt|nannte|zitiert|heißt es|so [A-ZÄÖÜ]\w+)\b")
COUNT_WORDS = {"zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6, "sieben": 7, "acht": 8, "neun": 9, "zehn": 10}
COUNT = re.compile(r"\b(" + "|".join(COUNT_WORDS) + r")\s+([A-ZÄÖÜ][a-zäöüß]+)", re.I)
LINK = re.compile(r"\[([^\]]+)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)|href=[\"']([^\"']+)[\"']")
SENTENCE_END = re.compile(r"(?<=[.!?…])\s+(?=[„\"(A-ZÄÖÜ0-9])")


def split_frontmatter(text):
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[3:end], text[end + 4 :], text[: end + 4].count("\n")
    return "", text, 0


def frontmatter_value(fm, key):
    m = re.search(rf"^{key}:\s*(.*)$", fm, re.M)
    if not m:
        return ""
    value = m.group(1).strip()
    if value in (">-", ">", "|", "|-"):
        lines = []
        for line in fm[m.end() :].splitlines()[1:]:
            if line.startswith("  "):
                lines.append(line.strip())
            else:
                break
        value = " ".join(lines)
    return value.strip("'\"")


def body_paragraphs(body, offset):
    """Absätze als (Startzeile, Text, ist_listeneintrag). Code, Imports und JSX-Tags fallen weg."""
    paragraphs, buf, start, in_fence, in_jsx = [], [], 0, False, False

    def flush():
        if buf:
            paragraphs.append((start, " ".join(buf), bool(re.match(r"([-*]|\d+\.)\s", buf[0]))))
            buf.clear()

    for i, raw in enumerate(body.splitlines(), start=offset + 1):
        line = raw.rstrip()
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            flush()
            continue
        if in_fence or line.startswith(("import ", "export ")):
            continue
        if in_jsx or re.match(r"\s*<[A-Z]", line):  # MDX-Komponente mit Props: keine Behauptungen im Fließtext
            flush()
            in_jsx = not re.search(r"/?>\s*$", line)
            continue
        stripped = line.strip()
        if stripped.startswith("|"):
            flush()
            if not re.fullmatch(r"[|:\- ]+", stripped):
                paragraphs.append((i, re.sub(r"\s*\|\s*", " · ", stripped).strip(" ·"), False))
            continue
        is_item = bool(re.match(r"^([-*]|\d+\.)\s", stripped))
        if not stripped or stripped.startswith("#") or is_item:
            flush()
        if stripped.startswith("#"):
            paragraphs.append((i, stripped.lstrip("# "), None))  # None = Überschrift
            continue
        if not stripped:
            continue
        if not buf:
            start = i
        text = re.sub(r"`[^`]*`", "", stripped)
        text = re.sub(r"<[^>]+>", " ", text)
        if text.strip():
            buf.append(text)
        if is_item:
            flush()
    flush()
    return paragraphs


def to_float(fragment):
    """Erste Zahl im Fragment, deutsch geschrieben (1.234,5). Einheit Mio./Mrd. bleibt außen vor."""
    m = re.search(NUMBER, fragment)
    if not m:
        return None
    raw = m.group(0).replace("\u202f", "").replace(" ", "")
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", raw):
        raw = raw.replace(".", "")
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return None


def links_in(text):
    out = []
    for m in LINK.finditer(text):
        url = m.group(2) or m.group(3)
        if not url.startswith("http"):
            continue
        host = urlparse(url).hostname or ""
        if any(host == h or host.endswith("." + h) for h in OWN_HOSTS):
            continue
        out.append(url)
    return out


def plain(text):
    return re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)


def analyze(path):
    text = path.read_text(encoding="utf-8")
    fm, body, offset = split_frontmatter(text)
    paragraphs = body_paragraphs(body, offset)
    claims = []
    body_numbers = []

    prev_links = []
    for idx, (line, para, kind) in enumerate(paragraphs):
        if kind is None:
            prev_links = []
            continue
        para_links = links_in(para)
        for sentence in SENTENCE_END.split(para):
            p = plain(sentence)
            types = [name for name, rx in CLAIM_PATTERNS.items() if rx.search(p)]
            body_numbers.extend(to_float(m.group(0)) for m in re.finditer(NUMBER, p))
            if ATTRIBUTION.search(p):
                types.append("zuschreibung")
            if QUOTE.search(p) and (SPEECH.search(p) or ATTRIBUTION.search(p)):
                types.append("zitat")
            if not types:
                continue
            sent_links = links_in(sentence)
            if sent_links:
                scope, links = "satz", sent_links
            elif para_links:
                scope, links = "absatz", para_links
            elif prev_links:
                scope, links = "vorabsatz", prev_links
            else:
                scope, links = "keiner", []
            needs_stand = bool(VOLATILE.search(p) or "geld" in types)
            claims.append(
                {
                    "id": len(claims) + 1,
                    "line": line,
                    "types": sorted(set(types)),
                    "text": p.strip()[:400],
                    "links": links,
                    "link_scope": scope,
                    "stand_fehlt": needs_stand and not STAND.search(para),
                    "herstellerangabe": bool(VENDOR.search(p)),
                }
            )
        prev_links = para_links or prev_links

    hints = []
    for field in ("title", "subtitle", "description"):
        value = frontmatter_value(fm, field)
        seen = set()
        for rx in CLAIM_PATTERNS.values():
            for m in rx.finditer(value):
                n = to_float(m.group(0))
                if n is None or n in seen:
                    continue
                seen.add(n)
                if not any(b and abs(b - n) <= max(abs(n) * 0.01, 0.05) for b in body_numbers):
                    hints.append(f"{field}: „{m.group(0)}“ kommt im Text nicht vor (auch nicht gerundet)")

    for idx, (line, para, kind) in enumerate(paragraphs):
        if kind is None:
            continue
        for m in COUNT.finditer(plain(para)):
            items, j = 0, idx + 1
            while j < len(paragraphs) and paragraphs[j][2] is True:
                items, j = items + 1, j + 1
            expected = COUNT_WORDS[m.group(1).lower()]
            if items and items != expected:
                hints.append(f"Zeile {line}: „{m.group(0)}“, die folgende Liste hat {items} Einträge")

    urls = {}
    for c in claims:
        for url in c["links"]:
            urls.setdefault(url, []).append(c["id"])

    return {
        "file": str(path),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "date": frontmatter_value(fm, "date"),
        "lastmod": frontmatter_value(fm, "lastmod"),
        "draft": frontmatter_value(fm, "draft") == "true",
        "claims": claims,
        "urls": [{"url": u, "claims": ids} for u, ids in urls.items()],
        "hints": hints,
    }


def to_markdown(r):
    out = [
        f"# Behauptungen: {r['file']}",
        "",
        f"SHA256 `{r['sha256']}` · date {r['date'] or '–'} · lastmod {r['lastmod'] or '–'}"
        + (" · Draft" if r["draft"] else ""),
        "",
        f"{len(r['claims'])} Behauptungen, {len(r['urls'])} externe Quellen, "
        f"{sum(1 for c in r['claims'] if c['link_scope'] == 'keiner')} ohne Beleg",
        "",
        "| # | Zeile | Typ | Beleg | Hinweise | Text |",
        "|---|---|---|---|---|---|",
    ]
    for c in r["claims"]:
        notes = []
        if c["stand_fehlt"]:
            notes.append("Stand fehlt")
        if c["herstellerangabe"]:
            notes.append("Herstellerangabe")
        text = c["text"].replace("|", "\\|")
        out.append(
            f"| {c['id']} | {c['line']} | {', '.join(c['types'])} | {c['link_scope']} | {', '.join(notes)} | {text[:160]} |"
        )
    if r["urls"]:
        out += ["", "## Quellen", ""]
        out += [f"- {u['url']} → #{', #'.join(map(str, u['claims']))}" for u in r["urls"]]
    if r["hints"]:
        out += ["", "## Strukturhinweise", ""]
        out += [f"- {h}" for h in r["hints"]]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file")
    ap.add_argument("--format", choices=["markdown", "json"], default="markdown")
    ap.add_argument("--check-hash")
    args = ap.parse_args()
    path = Path(args.file)
    try:
        result = analyze(path)
    except (OSError, UnicodeDecodeError) as e:
        print(f"Fehler: {e}", file=sys.stderr)
        sys.exit(2)
    if args.check_hash:
        same = result["sha256"] == args.check_hash
        print("unverändert" if same else f"geändert: aktuell {result['sha256']}")
        sys.exit(0 if same else 1)
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.format == "json" else to_markdown(result))


if __name__ == "__main__":
    main()
