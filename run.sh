#!/usr/bin/env bash
# Launch the locally built runtime with your own disc.
set -euo pipefail

usage() {
    cat <<EOF
Usage: ./run.sh [options] [runtime flags...]

  --disc PATH        Disc image (default: saved path)
  --build-dir DIR    Build directory (default: build)
  -h, --help         Show this help

The stock launcher is skipped by default. Runtime flags passed through:
  --launcher         Show the launcher (overrides --no-launcher)
  --renderer NAME    software or opengl (default: opengl)
  --memcard-dir DIR  Memory card directory
  --bios FILE        Optional retail BIOS (advanced)
  --headless         Headless diagnostics
  --debug-port PORT  Debug server port (127.0.0.1)
  --window-title T   Override the window title

See docs/RUNNING.md for the full table. Other arguments go to the runtime.
EOF
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-$ROOT/build}"
DISC=""
PASSTHRU=()

while [ $# -gt 0 ]; do
    case "$1" in
        --disc)      DISC="${2:?--disc requires a path}"; shift 2 ;;
        --build-dir) BUILD_DIR="${2:?--build-dir requires a path}"; shift 2 ;;
        -h|--help)   usage; exit 0 ;;
        *)           PASSTHRU+=("$1"); shift ;;
    esac
done

BUILD_DIR="$(realpath -m "$BUILD_DIR")"

if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path" ]; then
    DISC="$(cat "$ROOT/.disc-path")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/disc/Armored Core (USA).cue" ]; then
    DISC="$ROOT/disc/Armored Core (USA).cue"
fi
[ -n "$DISC" ] || { echo "error: no disc. Run ./bootstrap.sh --disc <dump> first." >&2; exit 2; }
[ -f "$DISC" ] || { echo "error: disc not found: $DISC" >&2; exit 2; }

DISC="$(realpath "$DISC")"
EXE="$BUILD_DIR/Armored_Core_Recompiled"
[ -x "$EXE" ] || { echo "error: runtime not built. Run ./bootstrap.sh --disc <dump>." >&2; exit 2; }

cd "$BUILD_DIR"
exec ./Armored_Core_Recompiled \
    --game "$BUILD_DIR/game.toml" \
    --disc "$DISC" \
    --no-launcher \
    "${PASSTHRU[@]}"
