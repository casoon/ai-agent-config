#!/usr/bin/env python3
"""Prüft GitHub-Actions-Workflows gegen die ci-budget-Konventionen.

  audit.py <repo-dir> [...]      lokale Checkouts
  audit.py --owner <login>       alle nicht archivierten Repos über die API
"""

import argparse
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("PyYAML fehlt: pip3 install pyyaml")

COSTLY = re.compile(r"macos|windows", re.I)
DEPLOY = re.compile(r"deploy|pages|publish|release", re.I)


def gh(*args):
    out = subprocess.run(["gh", *args], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def triggers(doc):
    on = doc.get(True, doc.get("on"))
    if isinstance(on, str):
        return {on: {}}
    if isinstance(on, list):
        return {t: {} for t in on}
    return {k: (v or {}) for k, v in (on or {}).items()}


def runners(doc):
    found = set()
    for job in (doc.get("jobs") or {}).values():
        runs_on = job.get("runs-on", "")
        matrix = (job.get("strategy") or {}).get("matrix") or {}
        values = runs_on if isinstance(runs_on, list) else [runs_on]
        for v in values:
            if isinstance(v, str) and "matrix." not in v:
                found.add(v)
        if isinstance(matrix, dict):
            for key, v in matrix.items():
                if isinstance(v, list) and key != "include":
                    found.update(x for x in v if isinstance(x, str) and COSTLY.search(x))
            for inc in matrix.get("include") or []:
                if isinstance(inc, dict):
                    found.update(str(x) for x in inc.values() if COSTLY.search(str(x)))
    return found


def pushes_commits(doc):
    for job in (doc.get("jobs") or {}).values():
        for step in job.get("steps") or []:
            if re.search(r"\bgit push\b", str(step.get("run", ""))):
                return True
    return False


def audit_workflow(name, text, private):
    findings = []

    def add(level, msg):
        findings.append((level, name, msg))

    try:
        doc = yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        add("ERROR", f"YAML nicht lesbar: {e}")
        return findings

    trig = triggers(doc)
    push = trig.get("push")
    on_pr = "pull_request" in trig or "pull_request_target" in trig
    branch_push = push is not None and not (set(push) <= {"tags", "tags-ignore"} and push)
    tag_only = push is not None and not branch_push
    event_driven = on_pr or branch_push
    kind = "deploy" if DEPLOY.search(name + str(doc.get("name", ""))) else "ci"
    costly = sorted(r for r in runners(doc) if COSTLY.search(r))
    jobs = doc.get("jobs") or {}

    for expr in [c.get("cron", "") for c in trig.get("schedule") or [] if isinstance(c, dict)]:
        minute, hour = (expr.split() + ["", ""])[:2]
        if not (minute.isdigit() and hour.isdigit()):
            add("WARN", f"schedule '{expr}' läuft öfter als täglich")

    if private:
        if event_driven and pushes_commits(doc):
            add("ERROR", "committet per Bot bei jedem Push — als lokales Script führen, Workflow entfernen")
        elif event_driven and kind == "ci":
            filtered = all((trig.get(t) or {}).get("paths") for t in ("push", "pull_request") if t in trig and (t != "push" or branch_push))
            add("WARN" if filtered else "ERROR",
                "CI läuft auf pull_request/Branch-Push" + (" (paths-gefiltert)" if filtered else "") + " — nur push: tags + workflow_dispatch")
        elif event_driven and kind == "deploy":
            if on_pr:
                add("WARN", "Deploy auch auf pull_request (Preview) — kostet pro PR-Commit")
            if branch_push and not push.get("paths"):
                add("WARN", "Deploy auf Branch-Push ohne paths-Filter")
        if event_driven and costly:
            add("ERROR", f"{', '.join(costly)} auf PR/Push — nur bei Tag/Dispatch")
        if event_driven and "concurrency" not in doc:
            add("WARN", "keine concurrency-Gruppe")
        missing = [j for j, v in jobs.items() if "timeout-minutes" not in (v or {})]
        if missing and "timeout-minutes" not in str(doc.get("defaults", "")):
            add("WARN", f"ohne timeout-minutes: {', '.join(missing)}")
    else:
        if push is not None and not push and on_pr:
            add("WARN", "push ohne branches-Filter plus pull_request — PR-Commits laufen doppelt")
        conc = doc.get("concurrency") or {}
        if kind == "ci" and on_pr and not (isinstance(conc, dict) and conc.get("cancel-in-progress")):
            add("WARN", "keine concurrency mit cancel-in-progress")

    if private and kind == "ci" and tag_only and "workflow_dispatch" not in trig:
        add("WARN", "kein workflow_dispatch — CI nicht manuell startbar")
    return findings


def audit_repo(label, files, private, has_verify):
    findings = []
    for name, text in sorted(files.items()):
        findings += audit_workflow(name, text, private)
    ci_like = any(DEPLOY.search(n) is None for n in files)
    if private and ci_like and has_verify is False:
        findings.append(("WARN", "-", "kein lokales verify-Script (package.json, scripts/verify.sh oder check.sh)"))
    return findings


def local_repo(path):
    path = Path(path).expanduser()
    wf = path / ".github" / "workflows"
    files = {p.name: p.read_text() for p in sorted(wf.glob("*.y*ml"))} if wf.is_dir() else {}
    remote = subprocess.run(["git", "-C", str(path), "remote", "get-url", "origin"],
                            capture_output=True, text=True).stdout.strip()
    view = gh("repo", "view", remote, "--json", "visibility", "-q", ".visibility") if remote else None
    private = (view or "").strip() != "PUBLIC"
    pkg = path / "package.json"
    scripts = json.loads(pkg.read_text()).get("scripts", {}) if pkg.exists() else {}
    has_verify = "verify" in scripts or any((path / f).exists() for f in ("scripts/verify.sh", "check.sh"))
    return path.name, files, private, has_verify


def remote_repos(owner):
    listing = json.loads(gh("repo", "list", owner, "--limit", "500", "--no-archived",
                            "--json", "name,visibility,isFork") or "[]")
    for repo in listing:
        if repo["isFork"]:
            continue
        names = gh("api", f"repos/{owner}/{repo['name']}/contents/.github/workflows",
                   "--jq", ".[].name")
        if not names:
            continue
        files = {}
        for n in names.split():
            if not n.endswith((".yml", ".yaml")):
                continue
            raw = gh("api", f"repos/{owner}/{repo['name']}/contents/.github/workflows/{n}", "--jq", ".content")
            files[n] = base64.b64decode(raw or "").decode(errors="replace")
        yield repo["name"], files, repo["visibility"] != "PUBLIC", None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("repos", nargs="*")
    ap.add_argument("--owner")
    args = ap.parse_args()
    if not args.repos and not args.owner:
        ap.error("Repo-Pfade oder --owner angeben")

    sources = remote_repos(args.owner) if args.owner else map(local_repo, args.repos)
    errors = 0
    for label, files, private, has_verify in sources:
        findings = audit_repo(label, files, private, has_verify)
        if not findings:
            continue
        print(f"\n{label} ({'privat' if private else 'öffentlich'})")
        for level, wf, msg in findings:
            errors += level == "ERROR"
            print(f"  {level:5}  {wf:28}  {msg}")
    print(f"\n{errors} ERROR")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
