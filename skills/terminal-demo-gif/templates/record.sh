#!/usr/bin/env bash
# Records the README's demo GIFs. Copy into <repo>/demo/ and adjust TOOL.
#
#   ./demo/record.sh            every tape
#   ./demo/record.sh hero       one of them

set -euo pipefail

TOOL="mytool"                       # binary name the tapes type
BUILD=(cargo build --release)       # or: pnpm build, go build -o …, …
BIN="target/release/$TOOL"

root="$(cd "$(dirname "$0")/.." && pwd)"
work="${DEMO_DIR:-/tmp/$TOOL-demo}"

command -v vhs >/dev/null || { echo "vhs is not installed: brew install vhs"; exit 1; }

echo "building $TOOL…"
(cd "$root" && "${BUILD[@]}")

# Fixtures are recorded from outside the repository: a tool that walks up to
# find a project root would otherwise find this one.
rm -rf "$work"
mkdir -p "$work/bin"
cp -R "$root/demo/fixtures/." "$work/"
cp "$root/$BIN" "$work/bin/$TOOL"
export PATH="$work/bin:$PATH"

mkdir -p "$root/assets"
cd "$root/demo/tapes"

for name in ${@:-hero}; do
  echo "recording $name…"
  vhs "$name.tape"
  # VHS exits 0 and writes nothing when its capture stage fails.
  out="$root/assets/$name.gif"
  [ -s "$out" ] || { echo "FAILED: $out was not written"; exit 1; }
done

ls -lh "$root/assets"
