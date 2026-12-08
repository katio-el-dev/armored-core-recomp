#!/usr/bin/env bash
# Build the experimental stock widescreen profile (16:9 by default).
# The widescreen [widescreen] block is generated into the C translation.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$ROOT/config/widescreen.toml"
BUILD_DIR="${BUILD_DIR:-$ROOT/build-widescreen}"
GEN_DIR="$ROOT/generated-widescreen"
MODS_DIR="$ROOT/mods/widescreen"
EXTRA_SOURCE="$ROOT/src/widescreen_mode.c"
JOBS="${JOBS:-$( (nproc 2>/dev/null || echo 6) )}"
[ "$JOBS" -gt 6 ] && JOBS=6
PROFILE="${PROFILE:-REFERENCE}"
DISC=""
CLEAN=0
SKIP_BUILD=0

usage() {
    cat <<EOF
Usage: ./bootstrap-widescreen.sh [options]

  --disc PATH       Your own Armored Core (USA) dump (default: saved path)
  --build-dir DIR   Build directory (default: build-widescreen)
  --jobs N          Parallel compile jobs (default: min(nproc, 6))
  --profile NAME    Execution profile: REFERENCE (default) or ENHANCED
  --clean           Remove the build directory before configuring
  --skip-build      Generate game C only; do not compile the runtime
  -h, --help        Show this help

The profile defaults to 16:9 and contains static [widescreen] culling
candidates. See config/widescreen.toml.
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --disc)       DISC="${2:?--disc requires a path}"; shift 2 ;;
        --build-dir)  BUILD_DIR="${2:?--build-dir requires a path}"; shift 2 ;;
        --jobs|-j)    JOBS="${2:?--jobs requires a number}"; shift 2 ;;
        --profile)    PROFILE="${2:?--profile requires a name}"; shift 2 ;;
        --clean)      CLEAN=1; shift ;;
        --skip-build) SKIP_BUILD=1; shift ;;
        -h|--help)    usage; exit 0 ;;
        *) echo "unknown argument: $1" >&2; usage; exit 2 ;;
    esac
done

case "$JOBS" in
    ''|*[!0-9]*) echo "error: --jobs must be a positive integer." >&2; exit 2 ;;
esac
[ "$JOBS" -gt 0 ] || { echo "error: --jobs must be a positive integer." >&2; exit 2; }
export CMAKE_BUILD_PARALLEL_LEVEL="$JOBS"
BUILD_DIR="$(realpath -m "$BUILD_DIR")"
GEN_DIR="$(realpath -m "$GEN_DIR")"

if [ -z "$DISC" ]; then
    if [ -f "$ROOT/.disc-path" ]; then
        DISC="$(cat "$ROOT/.disc-path")"
    elif [ -f "$ROOT/disc/Armored Core (USA).cue" ]; then
        DISC="$ROOT/disc/Armored Core (USA).cue"
    else
        echo "error: no disc given. Use --disc <your dump>." >&2
        usage
        exit 2
    fi
fi

DISC="$(realpath "$DISC")"
[ -f "$DISC" ] || { echo "error: disc not found: $DISC" >&2; exit 2; }

command -v python3 >/dev/null || { echo "error: python3 not found." >&2; exit 2; }
[ -f "$CONFIG" ] || { echo "error: config not found: $CONFIG" >&2; exit 2; }
[ -f "$MODS_DIR/packages/local.widescreen/1.0.0/manifest.toml" ] || {
    echo "error: widescreen manifest not found under $MODS_DIR" >&2; exit 2; }
[ -f "$EXTRA_SOURCE" ] || { echo "error: plugin source not found: $EXTRA_SOURCE" >&2; exit 2; }

if [ ! -f "$ROOT/psxrecomp/psxrecomp_cli.py" ] || [ ! -f "$ROOT/recomp-ui/recomp_ui.cmake" ]; then
    echo "==> Initializing submodules"
    git -C "$ROOT" submodule update --init --recursive
fi

if [ "$CLEAN" -eq 1 ]; then
    echo "==> Removing $BUILD_DIR"
    rm -rf "$BUILD_DIR"
fi

mkdir -p "$ROOT/disc"

TOOLCHAIN_ARGS=()
if command -v cmake >/dev/null 2>&1 && command -v ninja >/dev/null 2>&1 \
   && command -v clang >/dev/null 2>&1 && command -v clang++ >/dev/null 2>&1; then
    TOOLCHAIN_ARGS=(--no-toolchain-download)
fi

echo "==> Generating widescreen C (16:9 + cull candidates)"
GEN_ARGS=(generate --config "$CONFIG" --project-root "$ROOT" --disc "$DISC")
GEN_ARGS+=("${TOOLCHAIN_ARGS[@]}")
python3 "$ROOT/psxrecomp/psxrecomp_cli.py" "${GEN_ARGS[@]}"

printf '%s\n' "$DISC" > "$ROOT/.disc-path-widescreen"

if [ "$SKIP_BUILD" -eq 1 ]; then
    echo "==> Generated. Build skipped (--skip-build)."
    exit 0
fi

echo "==> Building widescreen runtime ($PROFILE, -j$JOBS)"
python3 "$ROOT/psxrecomp/psxrecomp_cli.py" rebuild \
    --config "$CONFIG" --project-root "$ROOT" \
    --build-dir "$BUILD_DIR" --no-pgo \
    --cmake-extra="-DPSX_EXECUTION_PROFILE=$PROFILE" \
    --cmake-extra="-DPSX_GAME_C_DIR=$GEN_DIR" \
    --cmake-extra="-DPSX_STAGED_GAME_CONFIG=$CONFIG" \
    --cmake-extra="-DPSX_PRELOADED_MODS=$MODS_DIR" \
    --cmake-extra="-DPSX_EXTRA_SOURCES=$EXTRA_SOURCE" \
    "${TOOLCHAIN_ARGS[@]}"

EXE="$BUILD_DIR/Armored_Core_Recompiled"
if [ ! -x "$EXE" ]; then
    echo "error: build finished but $EXE is missing." >&2
    exit 1
fi

echo
echo "Done. Launch with:"
if [ "$BUILD_DIR" = "$ROOT/build-widescreen" ]; then
    echo "  ./run-widescreen.sh"
else
    echo "  ./run-widescreen.sh --build-dir \"$BUILD_DIR\""
fi
