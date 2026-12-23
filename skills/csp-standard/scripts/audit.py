#!/usr/bin/env python3
"""Prüft ausgelieferte CSP und Cloudflare-Zoneneinstellungen gegen den csp-standard.

  audit.py host [...]                 einzelne Hosts proben
  audit.py --file hosts.txt           Hostliste aus Datei
  audit.py --zones                    Cloudflare-Zoneneinstellungen prüfen
  audit.py --hosts-from-cf            proxied Hostnames aus allen Zonen holen und proben
  audit.py --zones --hosts-from-cf    beides

ERROR = aktiv kaputt oder gefährlich, WARN = entspricht dem Standard noch nicht.
--strict macht aus den Baseline-WARNs Fehler. Exit 1 bei mindestens einem ERROR.

Die Zonen-Modi brauchen CLOUDFLARE_API_TOKEN (Zone:Read, DNS:Read, Zone Settings:Read).
"""

import argparse
import concurrent.futures
import json
import os
import re
import sys
import urllib.error
import urllib.request

UA = "Mozilla/5.0 (Macintosh) CSP-Standard-Audit"
API = "https://api.cloudflare.com/client/v4"

META_RE = re.compile(
    r"""<meta[^>]+http-equiv\s*=\s*['"]?content-security-policy['"]?[^>]*>""", re.I
)
CONTENT_RE = re.compile(r"""content\s*=\s*(?:"([^"]*)"|'([^']*)')""", re.I)

# Direktiven, die als <meta> still verworfen werden
META_IGNORED = ("frame-ancestors", "report-uri", "report-to", "sandbox")
# Baseline nach dem Standard
BASELINE = ("default-src", "base-uri", "form-action", "object-src", "upgrade-insecure-requests")
UNSAFE = ("'unsafe-inline'", "'unsafe-eval'")
SCHEMES = ("https:", "http:", "data:", "*")


def parse_policy(text):
    """CSP-String -> {direktive: [quellen]}; erste Nennung gewinnt (wie im Browser)."""
    out = {}
    for part in text.split(";"):
        bits = part.split()
        if bits:
            out.setdefault(bits[0].lower(), [b.lower() for b in bits[1:]])
    return out


def script_sources(pol):
    """Effektive Quellenliste für Skripte, mit der Direktive, aus der sie kommt."""
    for key in ("script-src-elem", "script-src", "default-src"):
        if key in pol:
            return key, pol[key]
    return None, None


def fetch(host):
    req = urllib.request.Request(
        f"https://{host}/", headers={"User-Agent": UA, "Accept": "text/html"}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.headers, r.read(400_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.headers, e.read(400_000).decode("utf-8", "replace")
    except Exception as e:  # DNS, TLS, Timeout
        return None, None, f"{type(e).__name__}: {e}"


def check_host(host):
    """-> (host, status, [(level, text)])"""
    status, headers, body = fetch(host)
    if status is None:
        return host, "ERR", [("WARN", f"nicht erreichbar — {body}")]
    if status >= 400:
        return host, status, [("WARN", f"HTTP {status} — keine Seite geprüft")]

    hdr = headers.get_all("content-security-policy") or []
    hdr_ro = headers.get_all("content-security-policy-report-only") or []
    meta_tag = META_RE.search(body)
    meta = ""
    if meta_tag:
        m = CONTENT_RE.search(meta_tag.group(0))
        if m:
            meta = m.group(1) or m.group(2) or ""

    f = []
    jsd = "challenge-platform" in body
    rocket = "rocket-loader" in body

    # Jede Quelle ist eine eigene Policy. Der Browser erzwingt die Schnittmenge,
    # also wird jede getrennt bewertet — nicht zu einer zusammengeführt.
    sources = []
    for i, h in enumerate(hdr):
        sources.append((f"Header{'' if len(hdr) == 1 else f' #{i + 1}'}", parse_policy(h)))
    if meta:
        sources.append(("<meta>", parse_policy(meta)))

    if not sources:
        f.append(("WARN", "keine CSP ausgeliefert" + (" (nur Report-Only)" if hdr_ro else "")))
        if jsd:
            f.append(("WARN", "Cloudflare JS Detections injiziert — ohne CSP noch unkritisch"))
        if rocket:
            f.append(("WARN", "Rocket Loader injiziert — ohne CSP noch unkritisch"))
        return host, status, f

    hdr_pol = sources[0][1] if hdr else {}
    meta_pol = sources[-1][1] if meta else {}

    if hdr and meta:
        both = sorted(set(hdr_pol) & set(meta_pol))
        if both:
            f.append(("WARN", "Header und <meta> regeln dieselben Direktiven "
                              f"(Schnittmenge gilt): {', '.join(both)}"))
        else:
            f.append(("WARN", "Header und <meta> gleichzeitig (Direktiven disjunkt)"))

    for d in META_IGNORED:
        if d in meta_pol and d not in hdr_pol:
            f.append(("WARN", f"{d} steht nur im <meta> und wird verworfen — in den Header"))

    # Skript-Quellen je Policy
    inline_blocked = False
    constrained = False
    for label, pol in sources:
        where, srcs = script_sources(pol)
        if srcs is None:
            continue  # diese Policy beschränkt Skripte nicht
        constrained = True
        name = f"{label}: {where}" + (" (Fallback)" if where == "default-src" else "")
        for u in UNSAFE:
            if u in srcs:
                f.append(("ERROR", f"{name} erlaubt {u}"))
        for s in SCHEMES:
            if s in srcs:
                f.append(("ERROR", f"{name} erlaubt die Schema-Quelle {s} — jede fremde Domain"))
        if "'unsafe-inline'" not in srcs:
            inline_blocked = True

    if not constrained:
        f.append(("ERROR", "weder script-src noch default-src — Skripte unbeschränkt"))

    if jsd and inline_blocked:
        f.append(("ERROR", "Cloudflare JS Detections injiziert ein Inline-Skript, das die CSP "
                           "blockt — enable_js in der Zone abschalten"))
    if rocket and inline_blocked:
        f.append(("ERROR", "Rocket Loader injiziert ein Inline-Skript, das die CSP blockt"))

    # Baseline: gesetzt zählt, wenn irgendeine Quelle sie trägt
    present = set()
    for _, pol in sources:
        present |= set(pol)
    for d in BASELINE:
        if d not in present:
            f.append(("WARN", f"Baseline-Direktive {d} fehlt"))
    if "frame-ancestors" not in hdr_pol:
        f.append(("WARN", "frame-ancestors fehlt im Header — kein Clickjacking-Schutz"))

    return host, status, f


# ---------------------------------------------------------------- Cloudflare

def cf(path):
    token = os.environ.get("CLOUDFLARE_API_TOKEN")
    if not token:
        sys.exit("CLOUDFLARE_API_TOKEN fehlt — siehe SKILL.md (Abschnitt Prüfen) für den "
                 "Weg über den Cloudflare-MCP-Server.")
    req = urllib.request.Request(API + path, headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode("utf-8", "replace"))


def all_zones():
    zones, page = [], 1
    while True:
        res = cf(f"/zones?per_page=50&page={page}")
        if not res.get("success"):
            sys.exit(f"Zonen-Abfrage fehlgeschlagen: {res.get('errors')}")
        zones += res["result"]
        info = res.get("result_info") or {}
        if page >= (info.get("total_pages") or 1):
            return zones
        page += 1


def check_zones():
    findings = []
    for z in all_zones():
        bm = cf(f"/zones/{z['id']}/bot_management").get("result") or {}
        if bm.get("fight_mode"):
            findings.append(("ERROR", z["name"], "Bot Fight Mode an — erzwingt JS Detections"))
        if bm.get("enable_js"):
            findings.append(("ERROR", z["name"], "JavaScript Detections an — injiziert Inline-Skript"))
        rl = (cf(f"/zones/{z['id']}/settings/rocket_loader").get("result") or {}).get("value")
        if rl == "on":
            findings.append(("ERROR", z["name"], "Rocket Loader an — injiziert Inline-Skript"))
    return findings


def hosts_from_cf():
    hosts = set()
    for z in all_zones():
        page = 1
        while True:
            res = cf(f"/zones/{z['id']}/dns_records?per_page=100&page={page}")
            for r in res.get("result") or []:
                if r.get("proxied") and r["type"] in ("A", "AAAA", "CNAME") and "*" not in r["name"]:
                    hosts.add(r["name"])
            info = res.get("result_info") or {}
            if page >= (info.get("total_pages") or 1):
                break
            page += 1
    return sorted(hosts)


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("hosts", nargs="*")
    ap.add_argument("--file", help="Datei mit einem Hostnamen pro Zeile")
    ap.add_argument("--zones", action="store_true", help="Cloudflare-Zoneneinstellungen prüfen")
    ap.add_argument("--hosts-from-cf", action="store_true", help="Hosts aus den Zonen holen")
    ap.add_argument("--strict", action="store_true", help="Baseline-WARNs als ERROR zählen")
    ap.add_argument("--jobs", type=int, default=12)
    args = ap.parse_args()

    errors = 0
    hosts = list(args.hosts)
    if args.file:
        with open(args.file) as fh:
            hosts += [l.strip() for l in fh if l.strip() and not l.startswith("#")]

    if args.zones:
        print("== Cloudflare-Zoneneinstellungen ==")
        zf = check_zones()
        for level, zone, text in zf:
            print(f"{level}\t{zone}\t{text}")
            errors += 1
        if not zf:
            print("ok\talle Zonen: enable_js, fight_mode und Rocket Loader aus")
        print()

    if args.hosts_from_cf:
        hosts += hosts_from_cf()

    hosts = sorted(set(hosts))
    if not hosts:
        if not args.zones:
            ap.error("keine Hosts angegeben")
        sys.exit(1 if errors else 0)

    print(f"== Ausgelieferte Policies ({len(hosts)} Hosts) ==")
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as ex:
        for host, status, findings in ex.map(check_host, hosts):
            if not findings:
                print(f"ok\t{host}\t[{status}]")
                continue
            print(f"--\t{host}\t[{status}]")
            for level, text in findings:
                if args.strict and level == "WARN":
                    level = "ERROR"
                print(f"  {level}\t{text}")
                if level == "ERROR":
                    errors += 1

    print(f"\n{errors} ERROR")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
