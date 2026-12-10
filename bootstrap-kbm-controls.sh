#!/usr/bin/env bash
# Build the optional keyboard + mouse controls profile on top of True Analogs.
# The PPF patch and the patched disc/EXE are NOT distributed with this repo.
# See docs/KBM_CONTROLS.md and docs/WIDESCREEN.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG="$ROOT/config/kbm-controls.toml"
BUILD_DIR="${BUILD_DIR:-$ROOT/build-kbm-controls}"
GEN_DIR="$ROOT/generated-trueanalogs"
MODS_DIR="$ROOT/mods/kbm-controls"
EXTRA_SOURCES="$ROOT/src/ac6_controls.c;$ROOT/src/widescreen_mode.c"
KEYBINDS="$ROOT/config/kbm-keybinds.ini"
JOBS="${JOBS:-$( (nproc 2>/dev/null || echo 6) )}"
[ "$JOBS" -gt 6 ] && JOBS=6
PROFILE="${PROFILE:-REFERENCE}"
DISC=""
CLEAN=0
SKIP_BUILD=0

usage() {
    cat <<EOF
Usage: ./bootstrap-kbm-controls.sh --disc <patched cue> [options]

  --disc PATH       Patched Armored Core (USA) cue/bin (True Analogs PPF)
  --build-dir DIR   Build directory (default: build-kbm-controls)
  --jobs N          Parallel compile jobs (default: min(nproc, 6))
  --profile NAME    Execution profile: REFERENCE (default) or ENHANCED
  --clean           Remove the build directory before configuring
  --skip-build      Prepare/reuse game C only; do not compile the runtime
  -h, --help        Show this help

Environment:
  WS_FORCE_REGEN=1  Force the True Analogs C and the AOT static overlays to be
                    regenerated even when the [widescreen] fingerprint did not
                    change (escape hatch after a manual edit).

The KBM profile reuses generated-trueanalogs/ (same patched EXE) and adds
the local.ac6-controls plugin (AC6 triggers plus KBM mouse look) and the
local.widescreen plugin (mod-owned 16:9 display aspect, see
docs/WIDESCREEN.md). The patch and the patched disc/EXE are third-party and
are not distributed with this repository.
EOF
}

# sha256 of the [widescreen] / [widescreen.*] sections of the profile config,
# ignoring comment and blank lines. The fingerprint changes when a widescreen
# key or value changes; a comment inside the section does not change it.
ws_fingerprint() {
    local config="${1:-$CONFIG}"
    awk '
        /^\[/ {
            in_ws = ($0 ~ /^\[widescreen(\.[^]]*)?\][[:space:]]*$/)
            next
        }
        !in_ws { next }
        /^[[:space:]]*#/ { next }
        /^[[:space:]]*$/ { next }
        { print }
    ' "$config" | sha256sum | awk '{print $1}'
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
# Fingerprint seal of the [widescreen*] sections of the profile config. It
# describes the generated directory, not the repository, and is never committed.
WS_SEAL="$GEN_DIR/.widescreen.sha256"

if [ -z "$DISC" ]; then
    if [ -f "$ROOT/.disc-path-kbm-controls" ]; then
        DISC="$(cat "$ROOT/.disc-path-kbm-controls")"
    elif [ -f "$ROOT/.disc-path-trueanalogs" ]; then
        DISC="$(cat "$ROOT/.disc-path-trueanalogs")"
    elif [ -f "$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" ]; then
        DISC="$ROOT/disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue"
    else
        echo "error: no patched disc given. Use --disc <patched cue>." >&2
        usage
        exit 2
    fi
fi

DISC="$(realpath "$DISC")"
[ -f "$DISC" ] || { echo "error: patched disc not found: $DISC" >&2; exit 2; }

command -v python3 >/dev/null || { echo "error: python3 not found." >&2; exit 2; }
[ -f "$CONFIG" ] || { echo "error: config not found: $CONFIG" >&2; exit 2; }
[ -f "$MODS_DIR/packages/local.kbm-controls/1.0.0/manifest.toml" ] || {
    echo "error: KBM controls manifest not found under $MODS_DIR" >&2; exit 2; }
[ -f "$MODS_DIR/packages/local.widescreen/1.0.0/manifest.toml" ] || {
    echo "error: widescreen manifest not found under $MODS_DIR" >&2; exit 2; }
[ -f "$ROOT/src/ac6_controls.c" ] || {
    echo "error: AC6 plugin source not found: $ROOT/src/ac6_controls.c" >&2; exit 2; }
[ -f "$ROOT/src/widescreen_mode.c" ] || {
    echo "error: widescreen plugin source not found: $ROOT/src/widescreen_mode.c" >&2; exit 2; }
[ -f "$KEYBINDS" ] || { echo "error: keybinds template not found: $KEYBINDS" >&2; exit 2; }

if [ ! -f "$ROOT/psxrecomp/psxrecomp_cli.py" ] || [ ! -f "$ROOT/recomp-ui/recomp_ui.cmake" ]; then
    echo "==> Initializing submodules"
    git -C "$ROOT" submodule update --init --recursive
fi

if [ "$CLEAN" -eq 1 ]; then
    echo "==> Removing $BUILD_DIR"
    rm -rf "$BUILD_DIR"
fi

mkdir -p "$ROOT/disc/trueanalogs"

TOOLCHAIN_ARGS=()
if command -v cmake >/dev/null 2>&1 && command -v ninja >/dev/null 2>&1 \
   && command -v clang >/dev/null 2>&1 && command -v clang++ >/dev/null 2>&1; then
    TOOLCHAIN_ARGS=(--no-toolchain-download)
fi

# --- Widescreen fingerprint guard -------------------------------------------
# Neither the "dispatch.c exists" gate nor the AOT receipt looks at
# [widescreen]: a change of a1_sites (or of any other widescreen key) would
# silently reuse stale game C and stale overlay shards. The fingerprint of the
# [widescreen*] sections is sealed in the generated directory; a mismatch (or
# a missing seal over an existing generated tree) forces a full regeneration.
WS_HASH="$(ws_fingerprint)"
WS_REGEN=0
WS_REGEN_REASON=""
if [ "${WS_FORCE_REGEN:-0}" != "0" ]; then
    WS_REGEN=1
    WS_REGEN_REASON="WS_FORCE_REGEN=1"
elif [ -f "$WS_SEAL" ]; then
    if [ "$(cat "$WS_SEAL")" != "$WS_HASH" ]; then
        WS_REGEN=1
        WS_REGEN_REASON="the [widescreen] fingerprint changed"
    fi
elif [ -f "$GEN_DIR/SCUS_941.82_dispatch.c" ]; then
    WS_REGEN=1
    WS_REGEN_REASON="the [widescreen] fingerprint seal is missing"
fi
if [ "$WS_REGEN" -eq 1 ]; then
    echo "==> Widescreen regeneration required: $WS_REGEN_REASON"
fi

if [ "$WS_REGEN" -eq 1 ] || [ ! -f "$GEN_DIR/SCUS_941.82_dispatch.c" ]; then
    echo "==> Generating True Analogs C (patched disc)"
    GEN_ARGS=(generate --config "$CONFIG" --project-root "$ROOT" --disc "$DISC")
    GEN_ARGS+=("${TOOLCHAIN_ARGS[@]}")
    python3 "$ROOT/psxrecomp/psxrecomp_cli.py" "${GEN_ARGS[@]}"
else
    echo "==> Reusing $GEN_DIR"
fi

PATCHED_EXE="$ROOT/disc/trueanalogs/SCUS_941.82"
if [ -f "$PATCHED_EXE" ]; then
    SHA="$(sha256sum "$PATCHED_EXE" | awk '{print $1}')"
    KNOWN_V153="e7fe7b20b8b385b6372764798dac8f14185d5a51db5cbef94104265c1ecb47f9"
    if [ "$SHA" = "$KNOWN_V153" ]; then
        echo "==> Patched EXE matches VanLaser v1.53 (SCUS-94182)."
    else
        echo "warning: patched EXE SHA-256 does not match VanLaser v1.53." >&2
        echo "  expected $KNOWN_V153" >&2
        echo "  got      $SHA" >&2
        echo "  The build may work, but it is not the verified patch revision." >&2
    fi
fi

printf '%s\n' "$DISC" > "$ROOT/.disc-path-kbm-controls"

# --- AOT static overlays (FDAT) ---------------------------------------------
# The FDAT loader's overlay images are compiled to native code from the
# player's own disc: tools/build_fdat_static.py turns the RE slot table into
# captures and drives the framework's static compiler. A disc that does not
# match the slot table is simply not applicable and the build stays fully
# interpreted; a failure WITH a matching disc aborts the bootstrap instead of
# silently shipping an interpreted build.
AOT_CMAKE_ARGS=()
RESULT_AOT_STATIC="off"
export RESULT_AOT_STATIC
if [ "$SKIP_BUILD" -eq 0 ]; then
    echo "==> Building AOT static overlays (FDAT)"
    AOT_RUNTIME_ARGS=()
    if [ -f "$BUILD_DIR/overlay_captures.json" ]; then
        AOT_RUNTIME_ARGS+=(--runtime-captures "$BUILD_DIR/overlay_captures.json")
        echo "==> Adding the runtime overlay captures from the previous session"
    fi
    AOT_FORCE_ARGS=()
    if [ "$WS_REGEN" -eq 1 ]; then
        # The AOT receipt is keyed on the captures sha256, which does not
        # depend on [widescreen]: without --force the stale shards would be
        # reused and the profile would stay inert.
        AOT_FORCE_ARGS=(--force)
        echo "==> Forcing the AOT overlay rebuild (widescreen regeneration)"
    fi
    set +e
    python3 "$ROOT/tools/build_fdat_static.py" build \
        --disc "$DISC" \
        --game-toml "$CONFIG" \
        --out-dir "$GEN_DIR" \
        --cache-dir "$ROOT/.cache/aot-static" \
        "${AOT_RUNTIME_ARGS[@]}" \
        "${AOT_FORCE_ARGS[@]}" \
        --jobs "$JOBS"
    AOT_RC=$?
    set -e
    case "$AOT_RC" in
        0)
            AOT_CMAKE_ARGS+=(--cmake-extra="-DPSX_AOT_STATIC=ON")
            RESULT_AOT_STATIC="built"
            ;;
        3)
            echo "==> The disc does not match the FDAT slot table: no static overlays."
            RESULT_AOT_STATIC="not-applicable"
            ;;
        *)
            echo "error: the AOT static overlay build failed (exit $AOT_RC)." >&2
            echo "  The disc matches the RE slot table, so this is a real failure." >&2
            echo "  The build is aborted instead of falling back silently." >&2
            RESULT_AOT_STATIC="failed"
            echo "RESULT_AOT_STATIC=$RESULT_AOT_STATIC" >&2
            exit "$AOT_RC"
            ;;
    esac
    # The seal is written only after a successful (or not-applicable) AOT
    # build: it says that the generated tree matches this [widescreen].
    mkdir -p "$GEN_DIR"
    printf '%s\n' "$WS_HASH" > "$WS_SEAL"
fi
echo "RESULT_AOT_STATIC=$RESULT_AOT_STATIC"

if [ "$SKIP_BUILD" -eq 1 ]; then
    echo "==> Prepared. Build skipped (--skip-build)."
    exit 0
fi

echo "==> Building keyboard + mouse runtime ($PROFILE, -j$JOBS)"
python3 "$ROOT/psxrecomp/psxrecomp_cli.py" rebuild \
    --config "$CONFIG" --project-root "$ROOT" \
    --build-dir "$BUILD_DIR" --no-pgo \
    --cmake-extra="-DPSX_EXECUTION_PROFILE=$PROFILE" \
    --cmake-extra="-DPSX_GAME_C_DIR=$GEN_DIR" \
    --cmake-extra="-DPSX_STAGED_GAME_CONFIG=$CONFIG" \
    --cmake-extra="-DPSX_PRELOADED_MODS=$MODS_DIR" \
    --cmake-extra="-DPSX_EXTRA_SOURCES=$EXTRA_SOURCES" \
    "${AOT_CMAKE_ARGS[@]}" \
    "${TOOLCHAIN_ARGS[@]}"

EXE="$BUILD_DIR/Armored_Core_Recompiled"
if [ ! -x "$EXE" ]; then
    echo "error: build finished but $EXE is missing." >&2
    exit 1
fi

if [ -f "$KEYBINDS" ]; then
    if [ ! -f "$BUILD_DIR/keybinds.ini" ]; then
        cp "$KEYBINDS" "$BUILD_DIR/keybinds.ini"
        echo "==> Installed default KBM keybinds: $BUILD_DIR/keybinds.ini"
    else
        echo "==> Keeping existing $BUILD_DIR/keybinds.ini (delete it to reinstall the KBM layout)."
    fi
fi

echo
echo "Done. Launch with:"
if [ "$BUILD_DIR" = "$ROOT/build-kbm-controls" ]; then
    echo "  ./run-kbm-controls.sh"
else
    echo "  ./run-kbm-controls.sh --build-dir \"$BUILD_DIR\""
fi
