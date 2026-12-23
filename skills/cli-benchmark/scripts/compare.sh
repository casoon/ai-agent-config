#!/usr/bin/env bash
# Compares commands with hyperfine and prints a Markdown table (median, factor, peak memory).
#   compare.sh [-C DIR] [-r RUNS] -- "cmd A" "cmd B" ...
# -C DIR   run the commands inside DIR (default: current directory)
# -r RUNS  runs per command (default 30)
# Works with hyperfine 1.x and 2.x JSON. Commands failing with a non-zero status (scanners
# that report findings) are measured anyway; check their output separately.
set -euo pipefail

dir="."
runs=30
while getopts "C:r:" opt; do
  case "$opt" in
    C) dir="$OPTARG" ;;
    r) runs="$OPTARG" ;;
    *) echo "usage: compare.sh [-C DIR] [-r RUNS] -- \"cmd A\" \"cmd B\" ..." >&2; exit 2 ;;
  esac
done
shift $((OPTIND - 1))
[ "${1:-}" = "--" ] && shift
[ "$#" -ge 1 ] || { echo "no commands given" >&2; exit 2; }
command -v hyperfine > /dev/null || { echo "missing prerequisite: hyperfine" >&2; exit 1; }

out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT

load="$(uptime | sed 's/.*load averages*: *//' | cut -d' ' -f1 | tr -d ,)"
(cd "$dir" && hyperfine --warmup 5 --runs "$runs" --style none --shell none --ignore-failure \
  --export-json "$out/r.json" -- "$@" > /dev/null)

python3 - "$out/r.json" "$load" "$(hyperfine --version)" <<'PY'
import json, sys

path, load, version = sys.argv[1:4]
results = json.load(open(path))["results"]

def stats(result):
    # hyperfine 1.x keeps the statistics on the result, 2.x under summary.time_wall_clock.
    return result if "mean" in result else result["summary"]["time_wall_clock"]

def peak_memory(result):
    memory = result.get("summary", {}).get("memory_peak_resident")
    return memory["median"] if memory else None

fastest = min(stats(r)["median"] for r in results)
print(f"{version}; load average at start {load}.\n")
print("| Command | Median | Mean | Std. dev. | Min | Max | Factor | Peak memory |")
print("|---|---|---|---|---|---|---|---|")
for r in results:
    s = stats(r)
    ms = lambda v: f"{v * 1000:.1f} ms"
    memory = peak_memory(r)
    print(
        f"| `{r['command']}` | {ms(s['median'])} | {ms(s['mean'])} | {ms(s['stddev'])} | "
        f"{ms(s['min'])} | {ms(s['max'])} | {s['median'] / fastest:.1f}x | "
        f"{'%.1f MiB' % (memory / 1048576) if memory else 'n/a'} |"
    )
PY
