#!/usr/bin/env bash
# Build the recompiled Armored Core (USA) runtime from your own disc dump.
# No game code, assets or BIOS are distributed with this repository.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BUILD_DIR="${BUILD_DIR:-$ROOT/build}"
JOBS="${JOBS:-$( (nproc 2>/dev/null || echo 6) )}"
[ "$JOBS" -gt 6 ] && JOBS=6
PROFILE="${PROFILE:-REFERENCE}"
DISC=""
CLEAN=0
SKIP_BUILD=0

usage() {
    cat <<EOF
Usage: ./bootstrap.sh --disc <path> [options]

  --disc PATH       Your own Armored Core (USA) dump: .chd, .cue, .bin or .iso
  --build-dir DIR   Build directory (default: build)
  --jobs N          Parallel compile jobs (default: min(nproc, 6))
  --profile NAME    Execution profile: REFERENCE (default) or ENHANCED
  --clean           Remove the build directory before configuring
  --skip-build      Generate game C only; do not compile the runtime
  -h, --help        Show this help

The disc is read locally. Nothing from the game is uploaded or redistributed.
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --disc)      DISC="${2:?--disc requires a path}"; shift 2 ;;
        --build-dir) BUILD_DIR="${2:?--build-dir requires a path}"; shift 2 ;;
        --jobs|-j)   JOBS="${2:?--jobs requires a number}"; shift 2 ;;
        --profile)   PROFILE="${2:?--profile requires a name}"; shift 2 ;;
        --clean)     CLEAN=1; shift ;;
        --skip-build) SKIP_BUILD=1; shift ;;
        -h|--help)   usage; exit 0 ;;
        *) echo "unknown argument: $1" >&2; usage; exit 2 ;;
    esac
done

case "$JOBS" in
    ''|*[!0-9]*) echo "error: --jobs must be a positive integer." >&2; exit 2 ;;
esac
[ "$JOBS" -gt 0 ] || { echo "error: --jobs must be a positive integer." >&2; exit 2; }
export CMAKE_BUILD_PARALLEL_LEVEL="$JOBS"
BUILD_DIR="$(realpath -m "$BUILD_DIR")"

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

if [ ! -f "$ROOT/psxrecomp/psxrecomp_cli.py" ] || [ ! -f "$ROOT/recomp-ui/recomp_ui.cmake" ]; then
    echo "==> Initializing submodules"
    git -C "$ROOT" submodule update --init --recursive
fi

if [ "$CLEAN" -eq 1 ]; then
    echo "==> Removing $BUILD_DIR"
    rm -rf "$BUILD_DIR"
fi

mkdir -p "$ROOT/disc"

SKIP_HASH=0
case "${DISC,,}" in
    *.iso)
        echo "==> Normalizing ISO to MODE2/2352 (one-time)"
        if ! PREP_OUT="$(python3 "$ROOT/psxrecomp/tools/prepare_disc.py" \
                --config "$ROOT/game.toml" --project-root "$ROOT" "$DISC")"; then
            echo "error: prepare_disc failed." >&2
            exit 1
        fi
        printf '%s\n' "$PREP_OUT"
        DISC="$(printf '%s\n' "$PREP_OUT" | sed -n 's/^RESULT_CUE=//p' | tail -n1)"
        [ -n "$DISC" ] || { echo "error: prepare_disc produced no cue." >&2; exit 1; }
        # ISO -> 2352 sets EDC but zeroes ECC, so the Redump digests cannot
        # match. Identity is checked against the extracted boot EXE instead.
        SKIP_HASH=1
        ;;
esac

if [ "$SKIP_HASH" -eq 1 ]; then
    BOOT="$ROOT/disc/SCUS_941.82"
    [ -f "$BOOT" ] || { echo "error: boot EXE was not extracted." >&2; exit 1; }
    BOOT_SHA1="$(sha1sum "$BOOT" | awk '{print $1}')"
    KNOWN_BOOT_SHA1="ee884a2cb3ce30bc13255142fecd5a2f02ba04ad"
    if [ "$BOOT_SHA1" != "$KNOWN_BOOT_SHA1" ]; then
        echo "error: boot EXE SHA1 mismatch." >&2
        echo "  expected $KNOWN_BOOT_SHA1" >&2
        echo "  got      $BOOT_SHA1" >&2
        echo "  This is not the USA retail revision SCUS-94182." >&2
        exit 1
    fi
    echo "==> Boot EXE identity verified (SCUS-94182)."
fi

# Use the system toolchain when it is complete; otherwise let the CLI download
# the pinned cmake-clang-v1 pack. This avoids a needless download on machines
# that already have cmake/ninja/clang.
TOOLCHAIN_ARGS=()
if command -v cmake >/dev/null 2>&1 && command -v ninja >/dev/null 2>&1 \
   && command -v clang >/dev/null 2>&1 && command -v clang++ >/dev/null 2>&1; then
    TOOLCHAIN_ARGS=(--no-toolchain-download)
fi

echo "==> Generating recompiled game C (reads your disc locally)"
GEN_ARGS=(generate --config "$ROOT/game.toml" --project-root "$ROOT" --disc "$DISC")
if [ "$SKIP_HASH" -eq 1 ]; then
    GEN_ARGS+=(--skip-hash-check)
fi
GEN_ARGS+=("${TOOLCHAIN_ARGS[@]}")
python3 "$ROOT/psxrecomp/psxrecomp_cli.py" "${GEN_ARGS[@]}"

printf '%s\n' "$DISC" > "$ROOT/.disc-path"

if [ "$SKIP_BUILD" -eq 1 ]; then
    echo "==> Generated. Build skipped (--skip-build)."
    exit 0
fi

echo "==> Building runtime ($PROFILE, -j$JOBS). First build takes 20-40 minutes."
python3 "$ROOT/psxrecomp/psxrecomp_cli.py" rebuild \
    --config "$ROOT/game.toml" --project-root "$ROOT" \
    --build-dir "$BUILD_DIR" --no-pgo \
    --cmake-extra="-DPSX_EXECUTION_PROFILE=$PROFILE" \
    "${TOOLCHAIN_ARGS[@]}"

EXE="$BUILD_DIR/Armored_Core_Recompiled"
if [ ! -x "$EXE" ]; then
    echo "error: build finished but $EXE is missing." >&2
    exit 1
fi

echo
echo "Done. Launch with:"
if [ "$BUILD_DIR" = "$ROOT/build" ]; then
    echo "  ./run.sh"
else
    echo "  ./run.sh --build-dir \"$BUILD_DIR\""
fi
