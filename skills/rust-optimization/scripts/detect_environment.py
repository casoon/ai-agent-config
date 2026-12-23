#!/usr/bin/env python3
"""Detect host, toolchain, available tools and the Rust project type(s).

Usage: detect_environment.py [--manifest-path Cargo.toml] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cargo_metadata, cargo_subcommand_installed, host_info, rustc_info, tool_version  # noqa: E402

# (name, how to detect, platform note)
TOOLS = [
    ("hyperfine", lambda: tool_version(["hyperfine", "--version"]), "alle"),
    ("cargo-machete", lambda: cargo_subcommand_installed("machete"), "alle"),
    ("cargo-udeps", lambda: cargo_subcommand_installed("udeps"), "alle, braucht nightly"),
    ("cargo-bloat", lambda: cargo_subcommand_installed("bloat"), "alle"),
    ("cargo-llvm-lines", lambda: cargo_subcommand_installed("llvm-lines"), "alle"),
    ("cargo-asm (cargo-show-asm)", lambda: cargo_subcommand_installed("asm"), "alle"),
    ("samply", lambda: tool_version(["samply", "--version"]), "alle"),
    ("cargo-flamegraph", lambda: cargo_subcommand_installed("flamegraph"), "Linux perf, macOS dtrace+sudo, Windows Admin"),
    ("cargo-pgo", lambda: cargo_subcommand_installed("pgo"), "alle, braucht llvm-tools-preview"),
    ("tokio-console", lambda: tool_version(["tokio-console", "--version"]), "alle"),
    ("sccache", lambda: tool_version(["sccache", "--version"]), "alle"),
    ("valgrind", lambda: tool_version(["valgrind", "--version"]), "nur Linux (Gungraun, Callgrind, DHAT-Tool)"),
    ("perf", lambda: tool_version(["perf", "--version"]), "nur Linux"),
    ("mold", lambda: tool_version(["mold", "--version"]), "Linux"),
    ("cargo-nextest", lambda: cargo_subcommand_installed("nextest"), "alle"),
    ("nightly toolchain", lambda: tool_version(["rustup", "run", "nightly", "rustc", "--version"]) if shutil.which("rustup") else None, "für udeps/-Z-Flags"),
]

# project type -> (direct dependency names that indicate it, references to load first)
TYPES = {
    "tauri": ({"tauri"}, ["binary-size", "async-tokio", "serialization", "build-performance"]),
    "mcp-server": ({"rmcp", "rust-mcp-sdk", "mcp-server", "mcp-sdk", "mcpr", "turbomcp"}, ["async-tokio", "serialization", "concurrency"]),
    "database": ({"sqlx", "diesel", "sea-orm", "rusqlite", "postgres", "tokio-postgres", "mysql_async", "deadpool-postgres", "refinery", "libsql"}, ["io-and-buffering", "async-tokio", "memory-allocations"]),
    "crawler": ({"scraper", "html5ever", "lol_html", "spider", "select", "kuchikiki", "tl"}, ["async-tokio", "io-and-buffering", "ownership-and-borrowing", "concurrency"]),
    "data-analysis": ({"polars", "ndarray", "arrow", "nalgebra", "datafusion", "statrs"}, ["algorithms", "memory-layout", "cpu-and-simd", "collections"]),
    "server": ({"axum", "actix-web", "hyper", "warp", "poem", "rocket", "salvo"}, ["async-tokio", "concurrency", "serialization"]),
}
CLI_DEPS = {"clap", "argh", "lexopt", "pico-args", "bpaf", "gumdrop"}


def detect_types(meta: dict) -> list[dict]:
    members = set(meta["workspace_members"])
    pkgs = [p for p in meta["packages"] if p["id"] in members]
    direct = {d["name"] for p in pkgs for d in p["dependencies"] if d.get("kind") in (None, "build")}
    kinds = {k for p in pkgs for t in p["targets"] for k in t["kind"]}
    found = []
    for name, (deps, refs) in TYPES.items():
        hit = sorted(direct & deps) or sorted(d for d in direct if name == "mcp-server" and "mcp" in d)
        if name == "crawler" and hit and not ({"reqwest", "ureq", "hyper", "isahc"} & direct):
            hit = []
        if hit:
            found.append({"type": name, "evidence": hit, "references": refs})
    if "bin" in kinds and direct & CLI_DEPS:
        found.append({"type": "cli", "evidence": sorted(direct & CLI_DEPS), "references": ["binary-size", "io-and-buffering", "memory-allocations", "compiler-profiles"]})
    if kinds & {"lib", "rlib"} and "bin" not in kinds:
        found.append({"type": "library", "evidence": ["nur lib-Targets"], "references": ["ownership-and-borrowing", "dependencies", "build-performance"]})
    if not found:
        found.append({"type": "unbestimmt", "evidence": sorted(kinds), "references": ["profiling", "compiler-profiles", "dependencies"]})
    return found


UNSAFE = re.compile(r"\bunsafe\s*(\{|fn\b|impl\b|trait\b|extern\b)")


def count_unsafe(meta: dict) -> int:
    """Count unsafe blocks/fns/impls, skipping comments and matches inside string literals."""
    n = 0
    members = set(meta["workspace_members"])
    for p in meta["packages"]:
        if p["id"] not in members:
            continue
        root = Path(p["manifest_path"]).parent
        for f in root.rglob("*.rs"):
            if "target" in f.parts:
                continue
            try:
                lines = f.read_text(errors="ignore").splitlines()
            except OSError:
                continue
            for line in lines:
                code = line.split("//", 1)[0]
                for m in UNSAFE.finditer(code):
                    if code[: m.start()].count('"') % 2 == 0:
                        n += 1
    return n


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest-path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    meta = cargo_metadata(a.manifest_path)
    members = [p for p in meta["packages"] if p["id"] in set(meta["workspace_members"])]
    direct = {d["name"] for p in members for d in p["dependencies"]}
    report = {
        "host": host_info(),
        "rustc": rustc_info(),
        "cargo": tool_version(["cargo", "--version"]),
        "workspace_root": meta["workspace_root"],
        "target_directory": meta["target_directory"],
        "env": {k: os.environ.get(k) for k in ("CARGO_TARGET_DIR", "RUSTC_WRAPPER", "RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "CARGO_INCREMENTAL")},
        "members": [{"name": p["name"], "targets": sorted({k for t in p["targets"] for k in t["kind"]}), "publish": p.get("publish") is None or bool(p.get("publish"))} for p in members],
        "uses": {k: k in direct for k in ("tokio", "rayon", "async-std", "smol", "serde_json", "reqwest")},
        "unsafe_occurrences": count_unsafe(meta),
        "toolchain_file": next((str(Path(meta["workspace_root"]) / f) for f in ("rust-toolchain.toml", "rust-toolchain") if (Path(meta["workspace_root"]) / f).exists()), None),
        "tools": {name: {"available": bool(v), "version": v if isinstance(v, str) else None, "platforms": note} for name, v, note in ((n, c(), note) for n, c, note in TOOLS)},
        "project_types": detect_types(meta),
    }

    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return

    h, r = report["host"], report["rustc"]
    print(f"Host: {h['os']} {h['os_release']} {h['arch']}, {h['cpus']} CPUs, load {h['load_1m']}")
    print(f"rustc {r['release']} ({r['host']}, LLVM {r['llvm']}); {report['cargo']}")
    print(f"Workspace: {report['workspace_root']}  ({len(members)} Member)")
    print(f"Target-Dir: {report['target_directory']}" + ("  ← global geteilt: für A/B eigenes --target-dir" if report["env"]["CARGO_TARGET_DIR"] else ""))
    for k, v in report["env"].items():
        if v and k != "CARGO_TARGET_DIR":
            print(f"  {k}={v}")
    if report["toolchain_file"]:
        print(f"Toolchain-Datei: {report['toolchain_file']}")
    print(f"unsafe-Stellen (Heuristik, inkl. Testdaten): {report['unsafe_occurrences']}")
    print("\nMember:")
    for m in report["members"]:
        print(f"  {m['name']}: {', '.join(m['targets'])}{'' if m['publish'] else ' (publish=false)'}")
    print("\nProjekttyp(en):")
    for t in report["project_types"]:
        print(f"  {t['type']:<14} Beleg: {', '.join(t['evidence'])}")
        print(f"  {'':<14} zuerst laden: {', '.join('references/' + x + '.md' for x in t['references'])}")
    print("\nWerkzeuge:")
    for name, t in report["tools"].items():
        mark = "✔" if t["available"] else "–"
        print(f"  {mark} {name:<28} {t['platforms']}")
    if platform.system() == "Darwin":
        print("\nmacOS: Valgrind/perf nicht verfügbar → samply, dhat-Crate, /usr/bin/time -l.")


if __name__ == "__main__":
    main()
