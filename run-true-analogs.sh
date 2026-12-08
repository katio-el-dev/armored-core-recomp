#!/usr/bin/env bash
# Launch the optional True Analogs build with a patched disc.
# The patch and the patched disc/EXE are not distributed with this repo.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-$ROOT/build-trueanalogs}"
DISC=""
PASSTHRU=()

while [ $# -gt 0 ]; do
    case "$1" in
        --disc)      DISC="${2:?--disc requires a path}"; shift 2 ;;
        --build-dir) BUILD_DIR="${2:?--build-dir requires a path}"; shift 2 ;;
        *)           PASSTHRU+=("$1"); shift ;;
    esac
done

BUILD_DIR="$(realpath -m "$BUILD_DIR")"

if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path-trueanalogs" ]; then
    DISC="$(cat "$ROOT/.disc-path-trueanalogs")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" ]; then
    DISC="$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue"
fi
[ -n "$DISC" ] || { echo "error: no patched disc. Run ./bootstrap-true-analogs.sh --disc <patched cue> first." >&2; exit 2; }
[ -f "$DISC" ] || { echo "error: patched disc not found: $DISC" >&2; exit 2; }

DISC="$(realpath "$DISC")"
EXE="$BUILD_DIR/Armored_Core_Recompiled"
[ -x "$EXE" ] || { echo "error: True Analogs runtime not built. Run ./bootstrap-true-analogs.sh --disc <patched cue>." >&2; exit 2; }
[ -f "$BUILD_DIR/game.toml" ] || { echo "error: $BUILD_DIR/game.toml is missing; rebuild first." >&2; exit 2; }

cd "$BUILD_DIR"
echo "True Analogs: $EXE"
echo "Disc:         $DISC"
echo "Patch:        third-party; not distributed. See docs/TRUE_ANALOGS.md"
exec ./Armored_Core_Recompiled \
    --game "$BUILD_DIR/game.toml" \
    --disc "$DISC" \
    "${PASSTHRU[@]}"
