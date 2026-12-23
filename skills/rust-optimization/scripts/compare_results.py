#!/usr/bin/env python3
"""Compare two collect_baseline.py snapshots and print a Markdown table.

Usage: compare_results.py BEFORE.json AFTER.json [--threshold 3]

A change counts only if it exceeds both the threshold (percent) and the combined run-to-run
noise (2·sqrt(sd_a² + sd_b²)) for timings. Exit code 1 on a regression, failing or fewer tests,
or changed command output.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path


def pct(a: float, b: float) -> float:
    return (b - a) / a * 100 if a else 0.0


def verdict(a: float, b: float, threshold: float, noise: float = 0.0) -> str:
    d = pct(a, b)
    if abs(d) < threshold or abs(b - a) <= noise:
        return "Rauschen"
    return "besser" if b < a else "schlechter"


def fmt_ms(s: float) -> str:
    return f"{s * 1000:.1f} ms"


def fmt_mib(b: float) -> str:
    return f"{b / 1048576:.2f} MiB"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before")
    ap.add_argument("after")
    ap.add_argument("--threshold", type=float, default=3.0, help="minimum change in percent (default 3)")
    a = ap.parse_args()
    A, B = (json.loads(Path(p).read_text()) for p in (a.before, a.after))

    rows: list[tuple[str, str, str, str, str]] = []
    problems: list[str] = []
    warnings: list[str] = []

    for key in ("release", "host"):
        if A["rustc"].get(key) != B["rustc"].get(key):
            warnings.append(f"rustc {key} unterschiedlich: {A['rustc'].get(key)} vs {B['rustc'].get(key)}")
    for key in ("os", "arch", "cpus"):
        if A["host"].get(key) != B["host"].get(key):
            warnings.append(f"Host {key} unterschiedlich: {A['host'].get(key)} vs {B['host'].get(key)}")
    if A.get("profile") != B.get("profile") or A.get("features") != B.get("features"):
        warnings.append(f"Profil/Features unterschiedlich: {A.get('profile')}/{A.get('features')} vs {B.get('profile')}/{B.get('features')}")
    for snap in (A, B):
        h = snap["host"]
        loads = [x for x in (h.get("load_1m"), h.get("load_1m_end")) if x is not None]
        if loads and h.get("cpus") and max(loads) > 0.7 * h["cpus"]:
            warnings.append(f"hohe Last in '{snap['label']}' (bis {max(loads)} bei {h['cpus']} CPUs)")

    cmds_b = {c["template"]: c for c in B.get("commands", [])}
    for ca in A.get("commands", []):
        cb = cmds_b.get(ca["template"])
        if not cb:
            warnings.append(f"Befehl fehlt in '{B['label']}': {ca['template']}")
            continue
        noise = 2 * math.hypot(ca["stddev"], cb["stddev"])
        if min(ca["median"], cb["median"]) < 0.010:
            warnings.append(f"unter 10 ms ({ca['template']}): Prozessstart und Cache dominieren — größere Eingabe oder A/A-Test als Rauschreferenz")
        v = verdict(ca["median"], cb["median"], a.threshold, noise)
        rows.append((f"Laufzeit `{ca['template']}` (Median)", fmt_ms(ca["median"]), fmt_ms(cb["median"]), f"{pct(ca['median'], cb['median']):+.1f} %", v))
        if ca.get("peak_rss_bytes") and cb.get("peak_rss_bytes"):
            v = verdict(ca["peak_rss_bytes"], cb["peak_rss_bytes"], a.threshold)
            rows.append((f"Peak-RSS `{ca['template']}`", fmt_mib(ca["peak_rss_bytes"]), fmt_mib(cb["peak_rss_bytes"]), f"{pct(ca['peak_rss_bytes'], cb['peak_rss_bytes']):+.1f} %", v))
        if ca["stdout_sha256"] != cb["stdout_sha256"] or ca["exit_code"] != cb["exit_code"]:
            problems.append(f"Ausgabe oder Exit-Code geändert: {ca['template']} — Korrektheit prüfen, bevor die Zeit zählt")

    for name, size in A.get("binaries", {}).items():
        if name in B.get("binaries", {}):
            nb = B["binaries"][name]
            rows.append((f"Binary `{name}`", fmt_mib(size), fmt_mib(nb), f"{pct(size, nb):+.1f} %", verdict(size, nb, a.threshold / 3)))

    if "build" in A and "build" in B and A["build"].get("profile") != B["build"].get("profile"):
        warnings.append("Build-Zeiten mit unterschiedlichen Profilen gemessen — nicht verglichen")
    elif "build" in A and "build" in B:
        for key, label in (("clean_s", "Build clean"), ("incremental_s", "Build inkrementell")):
            x, y = A["build"].get(key), B["build"].get(key)
            if x and y:
                rows.append((label, f"{x:.1f} s", f"{y:.1f} s", f"{pct(x, y):+.1f} %", verdict(x, y, max(a.threshold, 5))))

    x, y = A.get("packages_total"), B.get("packages_total")
    if x and y:
        rows.append(("Pakete im Graphen", str(x), str(y), f"{y - x:+d}", "besser" if y < x else ("schlechter" if y > x else "gleich")))

    if "tests" in B:
        tb = B["tests"]
        ta = A.get("tests", {})
        rows.append(("Tests bestanden", str(ta.get("passed", "–")), str(tb["passed"]), "", "ok" if tb["ok"] else "FEHLER"))
        if not tb["ok"] or tb["failed"]:
            problems.append(f"Tests schlagen fehl in '{B['label']}' ({tb['failed']} failed)")
        if ta and tb["passed"] < ta.get("passed", 0):
            problems.append(f"weniger bestandene Tests: {ta['passed']} → {tb['passed']}")

    regressions = [r for r in rows if r[4] == "schlechter"]
    print(f"## {A['label']} → {B['label']}\n")
    print(f"git {A['git']['rev']} → {B['git']['rev']}{' (dirty)' if B['git']['dirty'] else ''}; "
          f"rustc {B['rustc']['release']}; {B['host']['os']} {B['host']['arch']}, {B['host']['cpus']} CPUs; "
          f"Schwelle {a.threshold} %\n")
    print("| Kennzahl | Vorher | Nachher | Δ | Bewertung |")
    print("|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(r) + " |")
    for w in warnings:
        print(f"\n> Warnung: {w}")
    for p in problems:
        print(f"\n> **Problem:** {p}")
    if regressions:
        print(f"\n> **Regression** in: {', '.join(r[0] for r in regressions)}")
    sys.exit(1 if problems or regressions else 0)


if __name__ == "__main__":
    main()
