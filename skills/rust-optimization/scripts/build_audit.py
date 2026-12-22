#!/usr/bin/env python3
"""Audit build configuration of a Rust workspace: Cargo profiles (incl. ineffective member
profiles), .cargo/config.toml, rustflags, linker, compiler wrapper, toolchain pin and which
profile the release workflows actually build.

Usage: build_audit.py [--manifest-path P] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cargo_metadata, load_toml, rustc_info  # noqa: E402

RELEASE_DEFAULTS = {"opt-level": 3, "debug": False, "lto": False, "codegen-units": 16,
                    "panic": "unwind", "strip": "debuginfo (wenn debug aus)", "incremental": False}


def config_files(root: Path) -> list[Path]:
    """Cargo config hierarchy: root and parents, then $CARGO_HOME."""
    found = []
    for d in [root, *root.parents]:
        for name in ("config.toml", "config"):
            p = d / ".cargo" / name
            if p.is_file():
                found.append(p)
                break
    home = Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo"))
    for name in ("config.toml", "config"):
        p = home / name
        if p.is_file() and p not in found:
            found.append(p)
            break
    return found


def version_tuple(v: str | None) -> tuple[int, ...]:
    m = re.match(r"(\d+)\.(\d+)", v or "")
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest-path")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    meta = cargo_metadata(a.manifest_path, no_deps=True)
    root = Path(meta["workspace_root"])
    rustc = rustc_info()
    findings: list[dict] = []

    def add(level: str, area: str, text: str, ref: str) -> None:
        findings.append({"level": level, "area": area, "text": text, "reference": ref})

    root_manifest = load_toml(root / "Cargo.toml")
    profiles = root_manifest.get("profile", {})
    release = {**RELEASE_DEFAULTS, **profiles.get("release", {})}

    # member profiles are ignored by cargo
    for p in meta["packages"]:
        mp = Path(p["manifest_path"])
        if mp.parent != root and "profile" in load_toml(mp):
            add("warnung", "Profile", f"{mp.relative_to(root)} definiert [profile.*] — wirkungslos, Cargo liest nur {root.name}/Cargo.toml", "compiler-profiles")

    # release profile
    user_release = profiles.get("release", {})
    if "lto" not in user_release:
        add("hinweis", "Profile", "release ohne lto: lto = \"thin\" (oder fat) in einem Distributionsprofil messen", "compiler-profiles")
    if "codegen-units" not in user_release:
        add("hinweis", "Profile", "release mit codegen-units = 16: codegen-units = 1 messen (Laufzeit/Größe vs. Build-Zeit)", "compiler-profiles")
    if str(release.get("opt-level")) in ("s", "z"):
        add("hinweis", "Profile", f"release opt-level = \"{release['opt-level']}\": Größe vor Laufzeit — Laufzeitkosten gemessen?", "binary-size")
    if release.get("panic") == "abort":
        add("hinweis", "Profile", "panic = \"abort\": kein Unwinding/catch_unwind — bewusst so?", "compiler-profiles")
    if release.get("debug") not in (False, 0, "none"):
        add("hinweis", "Profile", f"release debug = {release['debug']!r}: größeres Binary; Symbole lieber in [profile.profiling]", "binary-size")
    if release.get("strip") in (True, "symbols"):
        add("hinweis", "Profile", "strip = symbols: Backtraces aus Nutzerberichten ohne Funktionsnamen", "binary-size")
    custom = {k: v for k, v in profiles.items() if k not in ("release", "dev", "test", "bench")}
    if not any(k == "profiling" or v.get("debug") for k, v in custom.items()):
        add("info", "Profile", "kein Profiling-Profil (inherits release + debug = \"line-tables-only\") — für samply/flamegraph anlegen, wenn profiliert wird", "profiling")

    # dev profile (repo or global config)
    cfgs = config_files(root)
    cfg_data = {str(p): load_toml(p) for p in cfgs}
    dev_debug = profiles.get("dev", {}).get("debug")
    if dev_debug is None:
        dev_debug = next((c.get("profile", {}).get("dev", {}).get("debug") for c in cfg_data.values() if c.get("profile", {}).get("dev", {}).get("debug") is not None), None)
    if dev_debug in (None, True, 2, "full"):
        add("hinweis", "Build-Zeit", "dev-Profil mit voller Debug-Info: debug = \"line-tables-only\" spart Build-Zeit und Platte", "build-performance")

    # rustflags, linker, wrapper
    flags_sources = []
    for path, c in cfg_data.items():
        build = c.get("build", {})
        rf = build.get("rustflags")
        if rf:
            flags_sources.append((path, " ".join(rf) if isinstance(rf, list) else rf))
        for tgt, tv in c.get("target", {}).items():
            if isinstance(tv, dict):
                if tv.get("rustflags"):
                    rf = tv["rustflags"]
                    flags_sources.append((f"{path} [target.{tgt}]", " ".join(rf) if isinstance(rf, list) else rf))
                if tv.get("linker"):
                    add("info", "Linker", f"{path}: [target.{tgt}] linker = {tv['linker']}", "build-performance")
        if build.get("rustc-wrapper"):
            add("info", "Build-Zeit", f"{path}: rustc-wrapper = {build['rustc-wrapper']} — Clean-Build-Messungen ohne Wrapper (collect_baseline --build-time tut das)", "build-performance")
    for var in ("RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS"):
        if os.environ.get(var):
            flags_sources.append((f"${var}", os.environ[var]))
    if os.environ.get("RUSTC_WRAPPER"):
        add("info", "Build-Zeit", f"RUSTC_WRAPPER={os.environ['RUSTC_WRAPPER']} — Clean-Build-Zeiten damit nicht vergleichbar", "build-performance")
    for src, flags in flags_sources:
        if "target-cpu=native" in flags:
            add("warnung", "Portabilität", f"{src}: target-cpu=native — verteilte Binaries stürzen auf älteren CPUs ab", "compiler-profiles")
        elif "target-cpu" in flags:
            add("hinweis", "Portabilität", f"{src}: {flags} — Mindest-CPU in der Doku nennen", "compiler-profiles")
        if "-Z" in flags:
            add("hinweis", "Portabilität", f"{src}: nightly-Flag in rustflags ({flags})", "build-performance")
        if "fuse-ld" in flags or "linker" in flags:
            add("info", "Linker", f"{src}: {flags}", "build-performance")

    system, arch, host = platform.system(), platform.machine(), rustc.get("host") or ""
    has_linker_cfg = any(f["area"] == "Linker" for f in findings)
    if host == "x86_64-unknown-linux-gnu" and version_tuple(rustc.get("release")) >= (1, 90):
        if has_linker_cfg:
            add("hinweis", "Linker", "rust-lld ist hier seit Rust 1.90 Standard — eigene lld-Konfiguration evtl. überflüssig", "build-performance")
    elif system == "Linux" and not has_linker_cfg:
        add("hinweis", "Linker", f"Linux {arch}: Standard-Linker; mold oder lld für inkrementelle Builds messen", "build-performance")
    elif host.endswith("windows-msvc") and not has_linker_cfg:
        add("hinweis", "Linker", "Windows MSVC: linker = \"rust-lld.exe\" für schnellere Links messen", "build-performance")

    # toolchain pin
    for name in ("rust-toolchain.toml", "rust-toolchain"):
        p = root / name
        if p.is_file() and "nightly" in p.read_text():
            add("hinweis", "Portabilität", f"{name} pinnt nightly — Nutzer und CI brauchen dieselbe Toolchain", "build-performance")

    # build scripts in workspace members
    for p in meta["packages"]:
        if any("custom-build" in t["kind"] for t in p["targets"]):
            add("info", "Build-Zeit", f"{p['name']} hat build.rs — läuft vor dem Kompilieren, in --timings prüfen", "build-performance")

    # which profile do release workflows build?
    wf_dir = root / ".github" / "workflows"
    used = set()
    if wf_dir.is_dir():
        for wf in list(wf_dir.glob("*.yml")) + list(wf_dir.glob("*.yaml")):
            text = wf.read_text(errors="ignore")
            used |= {m for m in re.findall(r"--profile[ =]([\w-]+)", text)}
            if "--release" in text:
                used.add("release")
            if "tauri" in text and "build" in text:
                used.add("release (tauri build)")
    dist_like = [k for k in custom if k not in ("profiling",)]
    if dist_like and used and not set(dist_like) & used:
        # A profile can also be selected by scripts, justfiles or docs (wasm-pack has no --profile,
        # for example): only report profiles whose name appears nowhere outside Cargo manifests.
        corpus = []
        skip = {"target", "node_modules", ".git"}
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for fn in filenames:
                if fn == "Cargo.toml" or not (fn.endswith((".yml", ".yaml", ".sh", ".md", ".json", ".mjs", ".js", ".ts", ".toml")) or fn in ("justfile", "Makefile")):
                    continue
                try:
                    if os.path.getsize(os.path.join(dirpath, fn)) < 400_000:
                        corpus.append(Path(dirpath, fn).read_text(errors="ignore"))
                except OSError:
                    pass
        text = "\n".join(corpus)
        unreferenced = [k for k in dist_like if not re.search(r"(?:--profile[ =]|profile\.)" + re.escape(k) + r"\b|\b" + re.escape(k) + r"\b", text)]
        if unreferenced:
            add("warnung", "Profile", f"Profil(e) {', '.join(unreferenced)} definiert, aber nirgends außerhalb der Manifeste verwendet; Workflows bauen {', '.join(sorted(used))}", "compiler-profiles")

    report = {
        "workspace_root": str(root),
        "rustc": rustc,
        "release_effective": release,
        "custom_profiles": custom,
        "config_files": [str(p) for p in cfgs],
        "workflow_profiles": sorted(used),
        "findings": findings,
    }
    if a.json:
        print(json.dumps(report, indent=2, ensure_ascii=False, default=str))
        return

    print(f"Workspace: {root}  (rustc {rustc['release']}, {rustc['host']})")
    print("release (effektiv): " + ", ".join(f"{k}={v}" for k, v in release.items()))
    if custom:
        for k, v in custom.items():
            print(f"[profile.{k}]: " + ", ".join(f"{kk}={vv}" for kk, vv in v.items()))
    print("Config-Dateien: " + (", ".join(report["config_files"]) or "–"))
    if used:
        print("Workflows bauen: " + ", ".join(sorted(used)))
    order = {"warnung": 0, "hinweis": 1, "info": 2}
    print()
    for f in sorted(findings, key=lambda f: order[f["level"]]):
        print(f"[{f['level']}] {f['area']}: {f['text']}  (→ references/{f['reference']}.md)")
    if not findings:
        print("Keine Befunde.")


if __name__ == "__main__":
    main()
