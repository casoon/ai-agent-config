"""Shared helpers for the rust-optimization scripts (stdlib only, Python 3.11+)."""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path


def run(cmd: list[str], cwd: Path | None = None, env: dict | None = None, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, env=env, check=check, text=True, capture_output=True)


def cargo_metadata(manifest_path: str | None, no_deps: bool = False, extra: tuple[str, ...] = ()) -> dict:
    cmd = ["cargo", "metadata", "--format-version", "1", *extra]
    if no_deps:
        cmd.append("--no-deps")
    if manifest_path:
        cmd += ["--manifest-path", manifest_path]
    try:
        return json.loads(run(cmd).stdout)
    except subprocess.CalledProcessError as e:
        sys.exit(f"cargo metadata failed:\n{e.stderr}")


def load_toml(path: Path) -> dict:
    try:
        with open(path, "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def load_average() -> float | None:
    try:
        return round(os.getloadavg()[0], 2)
    except (AttributeError, OSError):
        return None  # Windows


def host_info() -> dict:
    return {
        "os": platform.system(),
        "os_release": platform.release(),
        "arch": platform.machine(),
        "cpus": os.cpu_count(),
        "load_1m": load_average(),
    }


def tool_version(cmd: list[str]) -> str | None:
    if not shutil.which(cmd[0]):
        return None
    try:
        out = run(cmd, check=False)
        return (out.stdout or out.stderr).strip().splitlines()[0] if (out.stdout or out.stderr) else "installed"
    except OSError:
        return None


def cargo_subcommand_installed(name: str) -> bool:
    return shutil.which(f"cargo-{name}") is not None


def rustc_info() -> dict:
    out = run(["rustc", "-vV"], check=False).stdout
    info = dict(line.split(": ", 1) for line in out.splitlines() if ": " in line)
    return {"release": info.get("release"), "host": info.get("host"), "llvm": info.get("LLVM version")}


def git_state(root: Path) -> dict:
    rev = run(["git", "rev-parse", "--short", "HEAD"], cwd=root, check=False).stdout.strip()
    dirty = bool(run(["git", "status", "--porcelain"], cwd=root, check=False).stdout.strip())
    return {"rev": rev or None, "dirty": dirty}


def results_dir(meta: dict, override: str | None) -> Path:
    base = Path(override) if override else Path(meta["target_directory"]) / "rust-optimization"
    ws = Path(meta["workspace_root"]).name
    path = base / ws if not override else base
    path.mkdir(parents=True, exist_ok=True)
    return path
