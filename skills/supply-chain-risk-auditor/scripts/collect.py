#!/usr/bin/env python3
"""Sammelt Fakten zu den direkten Abhängigkeiten eines pnpm- oder Cargo-Projekts.

Aufruf:
  python3 -I collect.py PROJEKT                  # Markdown-Tabelle auf stdout
  python3 -I collect.py PROJEKT --json out.json  # zusätzlich alle Rohwerte

Nur Python-Standardbibliothek. Liest Versionen aus `pnpm ls` bzw. `cargo metadata`
(also aus dem Lockfile) und fragt npm, crates.io und deps.dev ab. Installiert, baut
und führt nichts aus dem Projekt aus. Ein Wert, der nicht abrufbar war, bleibt leer
und steht in "offen" – er ist kein Befund.
"""
import argparse
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

UA = "supply-chain-risk-auditor (skill script)"
NEW_DAYS = 7          # jünger: Version hat die übliche Schonfrist noch nicht hinter sich
STALE_DAYS = 2 * 365  # älter: letzte Veröffentlichung liegt lange zurück
INSTALL_HOOKS = ("preinstall", "install", "postinstall")


def get(url, retries=2):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json"})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            if attempt == retries:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == retries:
                raise
        time.sleep(1.5 * (attempt + 1))


def safe(fn, *a):
    try:
        return fn(*a), None
    except Exception as e:  # Netz/Format: als offen vermerken, nicht als Befund
        return None, f"{type(e).__name__}"


def days_since(iso):
    if not iso:
        return None
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (datetime.now(timezone.utc) - t).days


# --- Abhängigkeiten aus dem Projekt ------------------------------------------------

def pnpm_deps(root):
    out = subprocess.run(["pnpm", "ls", "-r", "--depth", "0", "--json"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    deps = {}
    for proj in json.loads(out):
        for field, kind in (("dependencies", "runtime"), ("optionalDependencies", "runtime"),
                            ("devDependencies", "dev")):
            for name, info in (proj.get(field) or {}).items():
                v = info.get("version", "")
                if v.startswith(("link:", "file:", "workspace:")) or "registry.npmjs.org" not in info.get("resolved", "registry.npmjs.org"):
                    continue
                d = deps.setdefault(name, {"name": name, "system": "npm", "version": v, "kind": kind, "used_in": []})
                if kind == "runtime":
                    d["kind"] = "runtime"
                d["used_in"].append(Path(proj["path"]).name)
    return list(deps.values())


def cargo_deps(root):
    out = subprocess.run(["cargo", "metadata", "--format-version", "1"], cwd=root,
                         capture_output=True, text=True, check=True).stdout
    meta = json.loads(out)
    pkgs = {p["id"]: p for p in meta["packages"]}
    members = set(meta["workspace_members"])
    deps = {}
    for node in meta["resolve"]["nodes"]:
        if node["id"] not in members:
            continue
        for dep in node["deps"]:
            p = pkgs[dep["pkg"]]
            if not (p.get("source") or "").startswith("registry+https://github.com/rust-lang/crates.io-index"):
                continue
            kinds = {k["kind"] for k in dep["dep_kinds"]}
            kind = "runtime" if None in kinds else ("build" if "build" in kinds else "dev")
            tk = {k for t in p["targets"] for k in t["kind"]}
            d = deps.setdefault(p["name"], {"name": p["name"], "system": "cargo", "version": p["version"],
                                            "kind": kind, "used_in": [],
                                            "build_rs": "custom-build" in tk, "proc_macro": "proc-macro" in tk})
            if kind == "runtime":
                d["kind"] = "runtime"
            d["used_in"].append(pkgs[node["id"]]["name"])
    return list(deps.values())


# --- Registerdaten ------------------------------------------------------------------

def q(name):
    return urllib.parse.quote(name, safe="")


def depsdev(system, name, version):
    base = f"https://api.deps.dev/v3/systems/{system}/packages/{q(name)}"
    pkg = get(base) or {}
    ver = get(f"{base}/versions/{q(version)}") or {}
    stable = [v for v in pkg.get("versions", []) if v.get("publishedAt") and "-" not in v["versionKey"]["version"]]
    stable.sort(key=lambda v: v["publishedAt"])
    order = [v["versionKey"]["version"] for v in stable]
    prev = order[order.index(version) - 1] if version in order and order.index(version) > 0 else None
    latest = stable[-1]["publishedAt"] if stable else None
    this = next((v["publishedAt"] for v in pkg.get("versions", []) if v["versionKey"]["version"] == version), None)
    repo = next((p["projectKey"]["id"] for p in ver.get("relatedProjects", [])
                 if p.get("relationType") == "SOURCE_REPO"), None)
    score = maintained = None
    if repo:
        proj = get(f"https://api.deps.dev/v3/projects/{q(repo)}") or {}
        sc = proj.get("scorecard") or {}
        score = sc.get("overallScore")
        maintained = next((c.get("score") for c in sc.get("checks", []) if c.get("name") == "Maintained"), None)
    return {"advisories": len(ver.get("advisoryKeys", [])), "published": this, "latest_published": latest,
            "previous": prev, "repo": repo, "scorecard": score, "maintained": maintained}


def npm_version(name, version):
    doc = get(f"https://registry.npmjs.org/{name.replace('/', '%2f')}/{q(version)}") or {}
    user = doc.get("_npmUser") or {}
    hooks = sorted(h for h in INSTALL_HOOKS if h in (doc.get("scripts") or {}))
    return {"publisher": user.get("name"), "trusted": bool(user.get("trustedPublisher")),
            "provenance": bool((doc.get("dist") or {}).get("attestations")),
            "maintainers": len(doc.get("maintainers") or []) or None, "install_hooks": hooks}


_crates_lock = time.monotonic()


def crates(path):
    global _crates_lock  # crates.io erlaubt etwa eine Anfrage pro Sekunde
    wait = _crates_lock + 1.0 - time.monotonic()
    if wait > 0:
        time.sleep(wait)
    _crates_lock = time.monotonic()
    return get(f"https://crates.io/api/v1/crates/{path}")


def crate_version(name, version):
    v = (crates(f"{q(name)}/{q(version)}") or {}).get("version") or {}
    by = v.get("published_by") or {}
    return {"publisher": by.get("login"), "trusted": bool(v.get("trustpub_data")), "provenance": None}


def crate_owners(name):
    users = (crates(f"{q(name)}/owners") or {}).get("users", [])
    return {"maintainers": sum(1 for u in users if u.get("kind") == "user") or None,
            "teams": sum(1 for u in users if u.get("kind") == "team")}


def assess(dep):
    open_ = []
    dd, err = safe(depsdev, dep["system"], dep["name"], dep["version"])
    if err:
        open_.append(f"deps.dev: {err}")
    dep.update(dd or {})
    reg = npm_version if dep["system"] == "npm" else crate_version
    cur, err = safe(reg, dep["name"], dep["version"])
    if err:
        open_.append(f"Register: {err}")
    dep.update(cur or {})
    if dep["system"] == "cargo":
        own, err = safe(crate_owners, dep["name"])
        if err:
            open_.append(f"Owner: {err}")
        dep.update(own or {})
    if dep.get("previous") and cur:
        prev, err = safe(reg, dep["name"], dep["previous"])
        if err:
            open_.append(f"Vorversion: {err}")
        elif prev:
            dep["publisher_changed"] = bool(prev["publisher"] and cur["publisher"] and prev["publisher"] != cur["publisher"]
                                         and not cur["trusted"])
            dep["trust_dropped"] = (prev["trusted"] and not cur["trusted"]) or (bool(prev["provenance"]) and cur["provenance"] is False)
    dep["open"] = open_
    dep["signals"] = signals(dep)
    return dep


def signals(d):
    s = []
    if d.get("advisories"):
        s.append(f"{d['advisories']} Advisory")
    if d.get("trust_dropped"):
        s.append("Vertrauen gesunken")
    if d.get("publisher_changed"):
        s.append("Publisher gewechselt")
    if d.get("install_hooks"):
        s.append("Install-Skript: " + ",".join(d["install_hooks"]))
    if d.get("build_rs"):
        s.append("build.rs")
    if d.get("proc_macro"):
        s.append("Proc-Macro")
    age = days_since(d.get("published"))
    if age is not None and age < NEW_DAYS:
        s.append(f"Version {age} Tage alt")
    last = days_since(d.get("latest_published"))
    if last is not None and last > STALE_DAYS:
        s.append(f"letzte Version vor {last // 365} J.")
    if d.get("maintainers") == 1 and not d.get("teams") and not d.get("trusted"):
        s.append("ein Publisher-Konto")
    if d.get("maintained") is not None and d["maintained"] <= 2:
        s.append(f"Scorecard Maintained {d['maintained']}")
    return s


# --- Projekt-Einstellungen ------------------------------------------------------------

def pnpm_settings(root):
    ws = root / "pnpm-workspace.yaml"
    text = ws.read_text() if ws.exists() else ""
    def val(key):
        m = re.search(rf"^{key}:\s*(.*)$", text, re.M)
        return m.group(1).strip() or "gesetzt" if m else None
    return {"minimumReleaseAge": val("minimumReleaseAge"), "trustPolicy": val("trustPolicy"),
            "allowBuilds": val("allowBuilds"), "strictDepBuilds": val("strictDepBuilds"),
            "dangerouslyAllowAllBuilds": val("dangerouslyAllowAllBuilds")}


def render(deps, settings):
    rank = {"runtime": 0, "build": 1, "dev": 2}
    deps.sort(key=lambda d: (-len(d["signals"]), rank[d["kind"]], d["name"]))
    out = ["| Paket | Version | Art | Signale | Publish | Scorecard |", "|---|---|---|---|---|---|"]
    for d in deps:
        pub = "Trusted Publishing" if d.get("trusted") else ("Provenance" if d.get("provenance") else (d.get("publisher") or "–"))
        sc = "–" if d.get("scorecard") is None else f"{d['scorecard']:.1f}"
        out.append(f"| {d['name']} | {d['version']} | {d['kind']} | {'; '.join(d['signals']) or '–'} | {pub} | {sc} |")
    offen = [f"- {d['name']}: {', '.join(d['open'])}" for d in deps if d["open"]]
    if offen:
        out += ["", "**Offen (nicht abrufbar, kein Befund):**", *offen]
    if settings:
        out += ["", "**pnpm-Einstellungen:** " + ", ".join(f"{k}={v or 'nicht gesetzt'}" for k, v in settings.items())]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--json")
    args = ap.parse_args()
    root = Path(args.project).resolve()
    deps, settings = [], None
    if (root / "package.json").exists():
        deps += pnpm_deps(root)
        settings = pnpm_settings(root)
    if (root / "Cargo.toml").exists():
        deps += cargo_deps(root)
    if not deps:
        sys.exit("Keine direkten Abhängigkeiten gefunden (package.json mit pnpm oder Cargo.toml).")
    npm = [d for d in deps if d["system"] == "npm"]
    cargo = [d for d in deps if d["system"] == "cargo"]
    with ThreadPoolExecutor(8) as pool:
        npm = list(pool.map(assess, npm))
    cargo = [assess(d) for d in cargo]  # crates.io: nacheinander
    deps = npm + cargo
    if all(d["open"] for d in deps):
        sys.exit("Keine Abhängigkeit konnte abgefragt werden – Netz prüfen, kein Bericht.")
    if args.json:
        Path(args.json).write_text(json.dumps({"project": str(root), "date": datetime.now().isoformat(timespec="minutes"),
                                               "settings": settings, "deps": deps}, indent=1, ensure_ascii=False))
    print(render(deps, settings))


if __name__ == "__main__":
    main()
