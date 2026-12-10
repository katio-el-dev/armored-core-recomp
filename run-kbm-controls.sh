#!/usr/bin/env bash
# Launch the optional keyboard + mouse profile (True Analogs + plugins).
# The patch and the patched disc/EXE are not distributed with this repo.
set -euo pipefail

usage() {
    cat <<EOF
Usage: ./run-kbm-controls.sh [options] [runtime flags...]

  --disc PATH        Patched True Analogs cue (default: saved path)
  --build-dir DIR    Build directory (default: build-kbm-controls)
  -h, --help         Show this help

Keyboard + mouse profile: WASD moves, mouse aims, LMB fires, RMB uses the
blade, LShift boosts, R changes weapon, Space double-boosts and holds while
Space is down. The first LMB in the game window captures the pointer; Escape
releases it. The launcher is skipped by default; pass --launcher to show it.

Runtime flags passed through:
  --launcher         Force the launcher
  --no-launcher      Skip the launcher (default)
  --renderer NAME    software or opengl (default: opengl)
  --memcard-dir DIR  Memory card directory
  --bios FILE        Optional retail BIOS (advanced)
  --headless         Headless diagnostics
  --debug-port PORT  Debug server port (127.0.0.1)
  --window-title T   Override the window title

Environment:
  PSX_KBM_MOUSE_SENS, PSX_KBM_MOUSE_TAU_MS, PSX_KBM_MOUSE_INVERT_Y
                     Mouse-look sensitivity, decay and Y inversion.
  PSX_KBM_MOUSE=0    Disable mouse look and relative capture.
  PSX_KBM_DOUBLE_BOOST=0
                     Disable the Space double-boost macro.
  PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES / _GAP_FRAMES / _HOLD_FRAMES
                     Double-boost timing (defaults 2 / 2 / 4 frames). HOLD is
                     the minimum second press; holding Space keeps Cross down.
  PSX_WS_ASPECT      Fixed display aspect as "W:H" (default 4:3). The
                     widescreen plugin owns the aspect; 4:3 reproduces the
                     v0.5.0 behavior (no widescreen margin). Set
                     PSX_WS_ASPECT=16:9 to opt into the experimental wide view.
                     See docs/WIDESCREEN.md.

See docs/KBM_CONTROLS.md, docs/WIDESCREEN.md and docs/RUNNING.md for the full
table.
EOF
}

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-$ROOT/build-kbm-controls}"
DISC=""
LAUNCHER=0
PASSTHRU=()

while [ $# -gt 0 ]; do
    case "$1" in
        --disc)      DISC="${2:?--disc requires a path}"; shift 2 ;;
        --build-dir) BUILD_DIR="${2:?--build-dir requires a path}"; shift 2 ;;
        --launcher)  LAUNCHER=1; shift ;;
        --no-launcher) LAUNCHER=0; shift ;;
        -h|--help)   usage; exit 0 ;;
        *)           PASSTHRU+=("$1"); shift ;;
    esac
done

BUILD_DIR="$(realpath -m "$BUILD_DIR")"

if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path-kbm-controls" ]; then
    DISC="$(cat "$ROOT/.disc-path-kbm-controls")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/.disc-path-trueanalogs" ]; then
    DISC="$(cat "$ROOT/.disc-path-trueanalogs")"
fi
if [ -z "$DISC" ] && [ -f "$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" ]; then
    DISC="$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue"
fi
[ -n "$DISC" ] || { echo "error: no patched disc. Run ./bootstrap-kbm-controls.sh --disc <patched cue> first." >&2; exit 2; }
[ -f "$DISC" ] || { echo "error: patched disc not found: $DISC" >&2; exit 2; }

DISC="$(realpath "$DISC")"
EXE="$BUILD_DIR/Armored_Core_Recompiled"
[ -x "$EXE" ] || { echo "error: keyboard + mouse runtime not built. Run ./bootstrap-kbm-controls.sh --disc <patched cue>." >&2; exit 2; }
[ -f "$BUILD_DIR/game.toml" ] || { echo "error: $BUILD_DIR/game.toml is missing; rebuild first." >&2; exit 2; }

cd "$BUILD_DIR"
LAUNCH_ARGS=(--no-launcher)
[ "$LAUNCHER" -eq 1 ] && LAUNCH_ARGS=(--launcher)
echo "Keyboard + mouse: $EXE"
echo "Disc:             $DISC"
echo "Mapping:          WASD move, mouse aim, LMB fire, RMB blade, LShift boost, R change weapon, Space double boost + hold."
echo "Capture:          first LMB in the game window captures; mouse look is combat-only; Escape releases."
echo "Mouse:            relative capture hides the pointer while captured; click to recapture."
echo "Patch:            third-party; not distributed. See docs/KBM_CONTROLS.md"
export PSX_KBM_MOUSE="${PSX_KBM_MOUSE:-1}"
export PSX_KBM_DOUBLE_BOOST="${PSX_KBM_DOUBLE_BOOST:-1}"
# The display aspect is mod-owned (the runtime clamps the TOML aspect to 4:3),
# so the plugin reads it from the environment. The default is 4:3 (the v0.5.0
# behavior); 16:9 is the experimental opt-in.
export PSX_WS_ASPECT="${PSX_WS_ASPECT:-4:3}"
exec ./Armored_Core_Recompiled \
    --game "$BUILD_DIR/game.toml" \
    --disc "$DISC" \
    "${LAUNCH_ARGS[@]}" \
    "${PASSTHRU[@]}"
