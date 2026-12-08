#!/usr/bin/env bash
# Launch the experimental stock widescreen profile.
set -euo pipefail

usage() {
    cat <<EOF
Usage: ./run-widescreen.sh [options] [runtime flags...]

  --disc PATH        Disc image (default: saved path)
  --build-dir DIR    Build directory (default: build-widescreen)
  -h, --help         Show this help

The profile defaults to 16:9 (PSX_WS_ASPECT=16:9). For 21:9:
  PSX_WS_ASPECT=21:9 ./run-widescreen.sh
The launcher is skipped by default; use --launcher to open Settings.

Runtime flags passed through: --launcher, --no-launcher, --renderer,
--memcard-dir, --bios, --headless, --debug-port, --window-title.
EOF
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-$ROOT/build-widescreen}"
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

if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path-widescreen" ]; then
    DISC="$(cat "$ROOT/.disc-path-widescreen")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path" ]; then
    DISC="$(cat "$ROOT/.disc-path")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/disc/Armored Core (USA).cue" ]; then
    DISC="$ROOT/disc/Armored Core (USA).cue"
fi
[ -n "$DISC" ] || { echo "error: no disc. Run ./bootstrap-widescreen.sh --disc <dump> first." >&2; exit 2; }
[ -f "$DISC" ] || { echo "error: disc not found: $DISC" >&2; exit 2; }

DISC="$(realpath "$DISC")"
EXE="$BUILD_DIR/Armored_Core_Recompiled"
[ -x "$EXE" ] || { echo "error: widescreen runtime not built. Run ./bootstrap-widescreen.sh --disc <dump>." >&2; exit 2; }
[ -f "$BUILD_DIR/game.toml" ] || { echo "error: $BUILD_DIR/game.toml is missing; rebuild first." >&2; exit 2; }

export PSX_WS_ASPECT="${PSX_WS_ASPECT:-16:9}"

cd "$BUILD_DIR"
echo "Widescreen:  $EXE"
echo "Disc:        $DISC"
echo "Aspect:      $PSX_WS_ASPECT (experimental); see config/widescreen.toml"
exec ./Armored_Core_Recompiled \
    --game "$BUILD_DIR/game.toml" \
    --disc "$DISC" \
    --no-launcher \
    "${PASSTHRU[@]}"
