cmake_minimum_required(VERSION 3.20)
set(PSXRECOMP_ROOT "${CMAKE_CURRENT_SOURCE_DIR}/psxrecomp" CACHE PATH
    "Path to psxrecomp")
if(NOT EXISTS "${PSXRECOMP_ROOT}/runtime/runtime.cmake")
    message(FATAL_ERROR
        "PSXRecomp runtime is missing: ${PSXRECOMP_ROOT}/runtime/runtime.cmake\n"
        "This project expects the psxrecomp framework checkout at ${PSXRECOMP_ROOT}.\n"
        "Run: git submodule update --init --recursive\n"
        "If psxrecomp/ is not a submodule, set -DPSXRECOMP_ROOT=<path-to-psxrecomp>.")
endif()

project(ArmoredCoreRecomp LANGUAGES C CXX)

# Stock build: generated/. Optional True Analogs build: generated-trueanalogs/.
# Keeping the directory in a cache variable ensures the patched build never
# links the stock translation.
set(PSX_GAME_C_DIR "${CMAKE_CURRENT_SOURCE_DIR}/generated" CACHE PATH
    "Directory containing the recompiled game C")
set(PSX_STAGED_GAME_CONFIG "${CMAKE_CURRENT_SOURCE_DIR}/game.toml" CACHE FILEPATH
    "game.toml staged next to the runtime")
if(NOT EXISTS "${PSX_STAGED_GAME_CONFIG}")
    message(FATAL_ERROR
        "Staged game config not found: ${PSX_STAGED_GAME_CONFIG}")
endif()

# The recompiled game code is never committed: it is generated from the
# player's own disc. Fail early with a clear instruction instead of a cryptic
# missing-source error.
if(NOT EXISTS "${PSX_GAME_C_DIR}/SCUS_941.82_dispatch.c")
    message(FATAL_ERROR
        "Game C is missing in ${PSX_GAME_C_DIR}.\n"
        "Run ./bootstrap.sh --disc <your dump> (stock) or\n"
        "./bootstrap-true-analogs.sh --disc <patched cue> (True Analogs).\n"
        "The recompiled game code is not distributed with this repository.")
endif()

# --- Opt-in product surfaces (OFF by default in the framework) -------------
# recomp-ui is present at the repo root, so PSX_RECOMP_UI defaults ON.
# Netplay stays OFF: Armored Core (USA) is a single-player title (players = 1).
#
# The first-run wizard / "Generate & rebuild" surface is INERT on this framework
# revision: runtime.cmake:613 and :3019 force PSX_SETUP_WIZARD OFF and mark it
# "Deprecated player build wizard". The lines below are kept only so the project
# keeps working if a later revision revives it -- do not read them as "wizard on".
# Public model: generated/ is produced locally by bootstrap.sh from the player's
# own disc and is gitignored. The runtime never ships game code.
set(PSX_SETUP_WIZARD ON CACHE BOOL
    "Advertise first-run setup wizard + Generate & rebuild in recomp-ui" FORCE)
include("${PSXRECOMP_ROOT}/runtime/runtime.cmake")

# This project's own mod catalog. The FRAMEWORK stages it -- together with its
# builtin psx.* packages -- into <exe-dir>/mods/bundled, and refuses to
# configure if a catalog exists here but is not declared. Never copy the
# catalog by hand (see docs/MOD_PACKAGES.md, "How bundled/ gets staged").
set(PSX_PRELOADED_MODS "${CMAKE_CURRENT_SOURCE_DIR}/mods/preloaded" CACHE PATH
    "Directory with preloaded mod packages (NONE for none)")
if(NOT IS_DIRECTORY "${PSX_PRELOADED_MODS}")
    set(PSX_PRELOADED_MODS "NONE")
endif()

# Profile-specific runtime sources (the AC6 controls plugin uses this).
set(PSX_EXTRA_SOURCES "" CACHE STRING "Extra runtime sources")
set(_PSX_EXTRA_ARGS "")
if(PSX_EXTRA_SOURCES)
    set(_PSX_EXTRA_ARGS EXTRAS_SOURCES ${PSX_EXTRA_SOURCES})
endif()

# --- AOT static overlay dispatcher (OFF by default) --------------------------
# The True Analogs and KBM profiles can compile the FDAT loader's overlay
# images to native code from the player's own disc (tools/build_fdat_static.py
# drives psxrecomp's compile_overlays.py --static). The result is
# <PSX_GAME_C_DIR>/overlays_static.c plus its overlays_static_NNNN.c units.
#
# OFF keeps the stock and AC6 builds exactly as they were: the variable is
# not passed at all, so the framework links no static overlay (NFR-006). The
# bootstraps turn it on only after the shards were built from a disc that
# matches the RE slot table.
set(PSX_AOT_STATIC OFF CACHE BOOL
    "Link the AOT static overlay dispatcher (overlays_static.c)")
set(_PSX_AOT_ARGS "")
if(PSX_AOT_STATIC)
    set(_PSX_AOT_ARGS GAME_OVERLAY_STATIC_C "${PSX_GAME_C_DIR}/overlays_static.c")
endif()

psxrecomp_add_game_runtime(psx-runtime
    PRELOADED_MODS_DIR "${PSX_PRELOADED_MODS}"
    ENABLE_SETUP_WIZARD
    WINDOW_TITLE "Armored Core Recompiled"
    DEFAULT_GAME_CONFIG_PATH "game.toml"
    MAX_PLAYERS 2
    # MAX_PLAYERS is the compiled pad table (PSX_MAX_PLAYERS), not the title's
    # player count: game.toml declares players = 1. MAX_PLAYERS 1 compiles
    # g_players[1] and runtime/src/main.cpp:19095 (psx_debug_menu_host_json)
    # reads g_players[1] unguarded -- out of bounds on any single-player build.
    # Locally generated game C (bootstrap.sh / bootstrap-true-analogs.sh).
    # Release CI configures with -DPSXRECOMP_REQUIRE_GAME_C=ON so a checkout
    # without it fails instead of building a setup host.
    GEN_MARKER "${PSX_GAME_C_DIR}/SCUS_941.82_dispatch.c"
    GEN_FULL_GLOB "${PSX_GAME_C_DIR}/SCUS_941.82_full_*.c"
    CODEGEN_SETUP_SOURCES "${CMAKE_CURRENT_SOURCE_DIR}/codegen_setup.c"
    ${_PSX_EXTRA_ARGS}
    ${_PSX_AOT_ARGS}
)

# Stage the selected game config as game.toml next to the exe. The stock build
# uses ./game.toml; the True Analogs build uses config/true-analogs.toml.
add_custom_command(TARGET psx-runtime POST_BUILD
    COMMAND ${CMAKE_COMMAND} -E copy_if_different
        "${PSX_STAGED_GAME_CONFIG}"
        "$<TARGET_FILE_DIR:psx-runtime>/game.toml"
    COMMENT "Staging game.toml"
    VERBATIM)

if(EXISTS "${CMAKE_CURRENT_SOURCE_DIR}/game_options.toml")
    add_custom_command(TARGET psx-runtime POST_BUILD
        COMMAND ${CMAKE_COMMAND} -E copy_if_different
            "${CMAKE_CURRENT_SOURCE_DIR}/game_options.toml"
            "$<TARGET_FILE_DIR:psx-runtime>/game_options.toml"
        COMMENT "Staging game_options.toml"
        VERBATIM)
endif()
