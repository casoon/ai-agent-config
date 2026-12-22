#!/usr/bin/env python3
"""Audit the dependency graph of a Rust workspace for build-time, size and redundancy costs.

Usage: dependency_audit.py [--manifest-path P] [--all-features | --features F] [--json] [--machete] [--udeps] [--top 15]

Reports (dev-dependencies excluded): package count, direct dependencies with the number of
packages only they pull in ("exclusive"), duplicate versions, build scripts, proc macros,
std-replaceable crates and broad feature sets. --machete / --udeps run those tools if installed.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cargo_metadata  # noqa: E402

STD_REPLACEMENTS = {
    "lazy_static": "std::sync::LazyLock (1.80+)",
    "once_cell": "std::sync::{OnceLock, LazyLock} / std::cell::OnceCell",
    "num_cpus": "std::thread::available_parallelism",
    "atty": "std::io::IsTerminal (1.70+)",
    "is-terminal": "std::io::IsTerminal (1.70+)",
    "memoffset": "core::mem::offset_of! (1.77+)",
    "structopt": "clap mit derive",
    "matches": "matches! (std)",
    "static_assertions": "const _: () = assert!(…) (const assert, std)",
}
BROAD_FEATURES = {("tokio", "full"), ("futures", "default"), ("serde_json", "arbitrary_precision")}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest-path")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--machete", action="store_true")
    ap.add_argument("--udeps", action="store_true")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--all-features", action="store_true", help="resolve with all features (default: default features)")
    ap.add_argument("--features")
    a = ap.parse_args()

    extra = ("--all-features",) if a.all_features else (("--features", a.features) if a.features else ())
    meta = cargo_metadata(a.manifest_path, extra=extra)
    pkgs = {p["id"]: p for p in meta["packages"]}
    members = set(meta["workspace_members"])
    nodes = {n["id"]: n for n in meta["resolve"]["nodes"]}

    def edges(pid: str):
        for d in nodes[pid]["deps"]:
            if any(k.get("kind") != "dev" for k in d["dep_kinds"]):
                yield d["pkg"]

    def closure(start: str) -> set[str]:
        seen, stack = set(), [start]
        while stack:
            cur = stack.pop()
            if cur in seen or cur in members:
                continue
            seen.add(cur)
            stack.extend(edges(cur))
        return seen

    direct = sorted({d for m in members for d in edges(m) if d not in members})
    closures = {d: closure(d) for d in direct}
    reachable = set().union(*closures.values()) if closures else set()
    count_in = defaultdict(int)
    for c in closures.values():
        for p in c:
            count_in[p] += 1
    heavy = sorted(
        ({"name": pkgs[d]["name"], "version": pkgs[d]["version"], "transitive": len(c),
          "exclusive": sum(1 for p in c if count_in[p] == 1)} for d, c in closures.items()),
        key=lambda x: (-x["exclusive"], -x["transitive"]))

    by_name = defaultdict(set)
    for p in reachable:
        by_name[pkgs[p]["name"]].add(pkgs[p]["version"])
    duplicates = {n: sorted(v) for n, v in sorted(by_name.items()) if len(v) > 1}

    kinds = lambda p: {k for t in pkgs[p]["targets"] for k in t["kind"]}
    build_scripts = sorted(pkgs[p]["name"] for p in reachable if "custom-build" in kinds(p))
    proc_macros = sorted(pkgs[p]["name"] for p in reachable if "proc-macro" in kinds(p))

    std_hits, feature_hits = [], []
    for m in members:
        for dep in pkgs[m]["dependencies"]:
            if dep.get("kind") == "dev":
                continue
            if dep["name"] in STD_REPLACEMENTS:
                std_hits.append({"member": pkgs[m]["name"], "crate": dep["name"], "replacement": STD_REPLACEMENTS[dep["name"]]})
            for f in dep.get("features", []):
                if (dep["name"], f) in BROAD_FEATURES:
                    feature_hits.append({"member": pkgs[m]["name"], "crate": dep["name"], "feature": f})

    report = {
        "workspace_root": meta["workspace_root"],
        "packages_total": len(reachable),
        "direct": len(direct),
        "heavy_direct": heavy[: a.top],
        "duplicates": duplicates,
        "build_scripts": build_scripts,
        "proc_macros": proc_macros,
        "std_replaceable": std_hits,
        "broad_features": feature_hits,
    }

    root = Path(meta["workspace_root"])
    if a.machete:
        if shutil.which("cargo-machete"):
            p = subprocess.run(["cargo", "machete"], cwd=root, text=True, capture_output=True)
            report["machete"] = {"unused_found": p.returncode == 1, "output": p.stdout.strip()}
        else:
            report["machete"] = {"error": "cargo-machete nicht installiert (cargo install --locked cargo-machete)"}
    if a.udeps:
        if shutil.which("cargo-udeps"):
            p = subprocess.run(["cargo", "+nightly", "udeps", "--workspace", "--all-targets"], cwd=root, text=True, capture_output=True)
            report["udeps"] = {"exit": p.returncode, "output": (p.stdout + p.stderr).strip()[-4000:]}
        else:
            report["udeps"] = {"error": "cargo-udeps nicht installiert (cargo install --locked cargo-udeps, braucht nightly)"}

    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    feats = "alle Features" if a.all_features else (a.features or "Default-Features")
    print(f"Abhängigkeiten (ohne dev, {feats}): {report['packages_total']} Pakete, {report['direct']} direkt\n")
    print("Schwerste direkte Dependencies (exklusiv = nur über diese Crate im Graphen):")
    print(f"  {'Crate':<28}{'transitiv':>10}{'exklusiv':>10}")
    for h in report["heavy_direct"]:
        print(f"  {h['name'] + ' ' + h['version']:<28}{h['transitive']:>10}{h['exclusive']:>10}")
    print(f"\nDuplikate ({len(duplicates)}):" + ("" if duplicates else " keine"))
    for n, v in duplicates.items():
        print(f"  {n}: {', '.join(v)}   → cargo tree -i {n}@{v[0]} -e normal")
    print(f"\nBuild-Skripte ({len(build_scripts)}): {', '.join(build_scripts) or '–'}")
    print(f"Proc-Macro-Crates ({len(proc_macros)}): {', '.join(proc_macros) or '–'}")
    if std_hits:
        print("\nDurch Std ersetzbar:")
        for s in std_hits:
            print(f"  {s['member']}: {s['crate']} → {s['replacement']}")
    if feature_hits:
        print("\nBreite Features:")
        for f in feature_hits:
            print(f"  {f['member']}: {f['crate']} features=[\"{f['feature']}\"] → nur benötigte Features")
    for tool in ("machete", "udeps"):
        if tool in report:
            r = report[tool]
            print(f"\n{tool}: " + (r.get("error") or ("\n" + r["output"] if r.get("output") else "keine Funde")))
    if "machete" in report and report["machete"].get("unused_found"):
        print("  ↳ Fehlalarme möglich: vor dem Entfernen check mit --all-features und --no-default-features.")


if __name__ == "__main__":
    main()
