#!/usr/bin/env python3
"""Collect a measurable snapshot of a Rust workspace: binary sizes, runtime and peak memory of
real commands (hyperfine), optional clean/incremental build time and test counts.

Usage:
  collect_baseline.py --label baseline [--bin NAME] [--cmd '{bin} check .']... [--runs 20]
                      [--build-time [--build-profile dev]] [--tests] [--profile release] [--features F | --all-features]
                      [--target-dir DIR] [--out DIR] [--ignore-failure] [--manifest-path P]

{bin} in a command is replaced by the path of the built executable (--bin, or the only one).
Writes <out>/<label>.json; default <out> is <cargo target dir>/rust-optimization/<workspace>/.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import cargo_metadata, git_state, host_info, results_dir, rustc_info, tool_version  # noqa: E402

SHELL_META = re.compile(r"[|<>;&$`*?()]")


def cargo_args(a, profile: str | None = None) -> list[str]:
    args = ["--profile", profile or a.profile]
    if a.manifest_path:
        args += ["--manifest-path", a.manifest_path]
    if a.features:
        args += ["--features", a.features]
    if a.all_features:
        args.append("--all-features")
    return args


def build(a, target_dir: str | None, members: set[str], env=None, extra=(), profile: str | None = None) -> tuple[float, dict[str, str]]:
    cmd = ["cargo", "build", "--workspace", "--message-format=json-render-diagnostics", *cargo_args(a, profile), *extra]
    if target_dir:
        cmd += ["--target-dir", target_dir]
    start = time.perf_counter()
    p = subprocess.run(cmd, text=True, capture_output=True, env=env)
    elapsed = time.perf_counter() - start
    if p.returncode != 0:
        sys.exit(f"build failed:\n{p.stderr[-4000:]}")
    exes = {}
    for line in p.stdout.splitlines():
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        if msg.get("reason") == "compiler-artifact" and msg.get("executable") and msg["package_id"] in members:
            exes[msg["target"]["name"]] = msg["executable"]
    return elapsed, exes


def peak_rss_fallback(cmd: str, cwd: Path) -> int | None:
    """Peak RSS in bytes via /usr/bin/time (macOS -l: bytes, Linux -v: KiB)."""
    if not Path("/usr/bin/time").exists():
        return None
    flag = "-l" if platform.system() == "Darwin" else "-v"
    p = subprocess.run(["/usr/bin/time", flag, "sh", "-c", cmd], cwd=cwd, text=True, capture_output=True)
    if platform.system() == "Darwin":
        m = re.search(r"(\d+)\s+maximum resident set size", p.stderr)
        return int(m.group(1)) if m else None
    m = re.search(r"Maximum resident set size \(kbytes\): (\d+)", p.stderr)
    return int(m.group(1)) * 1024 if m else None


def measure(cmd: str, a, cwd: Path) -> dict:
    once = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True)
    result = {
        "command": cmd,
        "exit_code": once.returncode,
        "stdout_sha256": hashlib.sha256(once.stdout).hexdigest(),
    }
    if once.returncode != 0 and not a.ignore_failure:
        sys.exit(f"command failed ({once.returncode}): {cmd}\n{once.stderr.decode(errors='ignore')[-2000:]}\n"
                 "Use --ignore-failure for tools that exit non-zero on findings.")
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "h.json"
        hf = ["hyperfine", "--warmup", str(a.warmup), "--runs", str(a.runs), "--style", "none", "--export-json", str(out)]
        if not SHELL_META.search(cmd):
            hf.append("--shell=none")
        if a.ignore_failure:
            hf.append("--ignore-failure")
        p = subprocess.run([*hf, "--", cmd], cwd=cwd, text=True, capture_output=True)
        if p.returncode != 0:
            sys.exit(f"hyperfine failed for {cmd}:\n{p.stderr[-2000:]}")
        r = json.loads(out.read_text())["results"][0]
    s = r if "mean" in r else r["summary"]["time_wall_clock"]  # hyperfine 1.x vs 2.x
    result.update({k: s[k] for k in ("median", "mean", "stddev", "min", "max")})
    mem = r.get("summary", {}).get("memory_peak_resident")
    result["peak_rss_bytes"] = int(mem["median"]) if mem else peak_rss_fallback(cmd, cwd)
    return result


def build_times(a, members: set[str], root: Path, meta: dict, out_dir: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if k != "RUSTC_WRAPPER"}
    env["CARGO_BUILD_RUSTC_WRAPPER"] = ""  # disable sccache & co. even if set in config
    tmp = tempfile.mkdtemp(prefix="rust-opt-build-")
    try:
        clean, _ = build(a, tmp, members, env=env, extra=["--timings"], profile=a.build_profile)
        timing = next(Path(tmp).glob("cargo-timings/cargo-timing.html"), None)
        if timing:
            shutil.copy(timing, out_dir / f"{a.label}-timing.html")
        # incremental: touch the first workspace target's root source file, rebuild
        member_pkgs = [p for p in meta["packages"] if p["id"] in members]
        src = next((t["src_path"] for p in member_pkgs for t in p["targets"] if set(t["kind"]) & {"lib", "bin"}), None)
        incr = None
        if src:
            os.utime(src, None)
            incr, _ = build(a, tmp, members, env=env, profile=a.build_profile)
        return {"profile": a.build_profile, "clean_s": round(clean, 2), "incremental_s": round(incr, 2) if incr else None,
                "touched": src, "timing_html": str(out_dir / f"{a.label}-timing.html") if timing else None}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_tests(a, target_dir: str | None) -> dict:
    cmd = ["cargo", "test", "--workspace", *[x for x in cargo_args(a) if x not in ("--profile", a.profile)]]
    if target_dir:
        cmd += ["--target-dir", target_dir]
    start = time.perf_counter()
    p = subprocess.run(cmd, text=True, capture_output=True)
    elapsed = time.perf_counter() - start
    passed = failed = ignored = 0
    for m in re.finditer(r"test result: \w+\. (\d+) passed; (\d+) failed; (\d+) ignored", p.stdout):
        passed += int(m.group(1)); failed += int(m.group(2)); ignored += int(m.group(3))
    return {"ok": p.returncode == 0, "passed": passed, "failed": failed, "ignored": ignored, "duration_s": round(elapsed, 1)}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--label", required=True)
    ap.add_argument("--manifest-path")
    ap.add_argument("--bin")
    ap.add_argument("--cmd", action="append", default=[])
    ap.add_argument("--runs", type=int, default=20)
    ap.add_argument("--warmup", type=int, default=3)
    ap.add_argument("--profile", default="release")
    ap.add_argument("--features")
    ap.add_argument("--all-features", action="store_true")
    ap.add_argument("--target-dir")
    ap.add_argument("--out")
    ap.add_argument("--build-time", action="store_true")
    ap.add_argument("--build-profile", default="dev", help="profile for --build-time (default dev: the edit loop)")
    ap.add_argument("--tests", action="store_true")
    ap.add_argument("--ignore-failure", action="store_true")
    a = ap.parse_args()

    meta = cargo_metadata(a.manifest_path)
    root = Path(meta["workspace_root"])
    members = set(meta["workspace_members"])
    out_dir = results_dir(meta, a.out)

    print(f"[{a.label}] building ({a.profile})…", file=sys.stderr)
    warm_build, exes = build(a, a.target_dir, members)
    sizes = {name: os.path.getsize(path) for name, path in exes.items()}

    data = {
        "label": a.label,
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "host": host_info(),
        "rustc": rustc_info(),
        "hyperfine": tool_version(["hyperfine", "--version"]),
        "git": git_state(root),
        "profile": a.profile,
        "features": a.features or ("all" if a.all_features else "default"),
        "packages_total": len(meta["packages"]),
        "binaries": sizes,
        "warm_build_s": round(warm_build, 2),
        "commands": [],
    }

    if a.cmd:
        if not shutil.which("hyperfine"):
            sys.exit("missing prerequisite: hyperfine (brew install hyperfine / cargo install hyperfine)")
        if a.bin:
            if a.bin not in exes:
                sys.exit(f"--bin {a.bin} not built; available: {', '.join(exes) or 'none'}")
            bin_path = exes[a.bin]
        elif len(exes) == 1:
            bin_path = next(iter(exes.values()))
        else:
            bin_path = None
        for c in a.cmd:
            if "{bin}" in c and not bin_path:
                sys.exit(f"{{bin}} is ambiguous; pass --bin ({', '.join(exes)})")
            cmd = c.replace("{bin}", f'"{bin_path}"' if bin_path and " " in bin_path else (bin_path or ""))
            print(f"[{a.label}] measuring: {cmd}", file=sys.stderr)
            data["commands"].append(measure(cmd, a, Path.cwd()) | {"template": c})

    if a.build_time:
        print(f"[{a.label}] clean + incremental build (fresh target dir, no RUSTC_WRAPPER)…", file=sys.stderr)
        data["build"] = build_times(a, members, root, meta, out_dir)

    if a.tests:
        print(f"[{a.label}] cargo test…", file=sys.stderr)
        data["tests"] = run_tests(a, a.target_dir)

    data["host"]["load_1m_end"] = host_info()["load_1m"]
    path = out_dir / f"{a.label}.json"
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False))

    print(f"\n{path}")
    h = data["host"]
    print(f"load {h['load_1m']} → {h['load_1m_end']} ({h['cpus']} CPUs); git {data['git']['rev']}{' (dirty)' if data['git']['dirty'] else ''}")
    for name, size in sizes.items():
        print(f"binary {name}: {size / 1048576:.2f} MiB")
    for c in data["commands"]:
        mem = f", peak {c['peak_rss_bytes'] / 1048576:.1f} MiB" if c.get("peak_rss_bytes") else ""
        code = f"  (exit {c['exit_code']})" if c["exit_code"] else ""
        print(f"{c['median'] * 1000:9.1f} ms ±{c['stddev'] * 1000:.1f}{mem}  {c['template']}{code}")
    if "build" in data:
        b = data["build"]
        print(f"build ({b['profile']}) clean {b['clean_s']} s, incremental {b['incremental_s']} s")
    if "tests" in data:
        t = data["tests"]
        print(f"tests: {t['passed']} passed, {t['failed']} failed, {t['ignored']} ignored ({'ok' if t['ok'] else 'FAILED'})")
    if h["load_1m"] and h["cpus"] and h["load_1m"] > 0.7 * h["cpus"]:
        print("WARNUNG: hohe Last — Messung wiederholen, wenn die Maschine ruhiger ist.", file=sys.stderr)


if __name__ == "__main__":
    main()
