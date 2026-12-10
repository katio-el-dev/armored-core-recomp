**English** | [Español](README.es.md)

# armored-core-recomp

Unofficial source-level recompilation of **Armored Core (USA)** (SCUS-94182)
for PC, built on the [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp)
framework.

**No game data is included.** You need your own legally obtained disc dump.
`bootstrap.sh` reads it locally, generates the C translation and builds the
runtime on your machine. Nothing from the game is uploaded or redistributed.

## Status

Early bring-up. Verified on Linux x86-64:

- power-on, OpenBIOS (LLE), splash, intro, demo and title screen render;
- the same `generated/` C is reproducible byte-for-byte from the same dump;
- a clean clone from GitHub builds and runs with the pinned submodules.

Not yet verified: deterministic frame parity against a reference emulator,
full gameplay, memory cards across sessions, long sessions, gamepads and the
`ENHANCED` profile. Expect rough edges. This is not a finished port.

## Development

This project is developed with AI agents under human review and is under
active development. Expect changes to scripts, configs and behavior; the
verified list above is the current stable surface.

## Requirements

- Linux x86-64 (Windows/WSL/macOS not tested in this cut)
- Python 3.10+, git
- ~6 GB free disk (disc staging + generated C + build)
- Network on the first build (pinned toolchain/SDL3 if missing)
- A C/C++ toolchain; if CMake/Ninja/Clang are missing, the build downloads a
  pinned `cmake-clang-v1` pack
- Your own Armored Core (USA) dump: `.chd`, `.cue` + `.bin`, or `.iso`

## Quick start

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
./run.sh
```

First run takes roughly 10–30 minutes depending on CPU (about 5–10 on a
modern 6-core; it compiles ~1.45M lines of generated C). Later runs skip the
compile; disc verification and code generation are incremental.

Use `./bootstrap.sh --help` for options, including `--jobs`, `--build-dir`,
`--profile` and `--clean`.

## Supported inputs

| Input | Verification | Notes |
|---|---|---|
| `.chd` (recommended) | decoded track checked against Redump digests | must be a raw CD CHD, not a cooked 2048-byte image |
| `.cue` + `.bin` | data track checked against Redump digests | keep every BIN referenced by the CUE |
| `.iso` (cooked 2048) | normalized to MODE2/2352; identity via boot EXE SHA-1 | conversion zeroes ECC and drops audio tracks |
| `.bin` alone | data track checked against Redump digests | a CUE is preferable |

Only Armored Core (USA), serial **SCUS-94182**, is supported. Other
regions/revisions are rejected. See [docs/DISCS.md](docs/DISCS.md).

## What bootstrap.sh does

1. Initializes the pinned submodules.
2. Verifies your dump.
3. Normalizes/prepares the disc image locally in `disc/` (gitignored).
4. Runs `psxrecomp_cli.py generate` into `generated/` (gitignored).
5. Builds the runtime into `build/`.
6. Saves the disc path for `run.sh`.

## True Analogs (optional)

Optional build based on VanLaser's third-party True Analogs PPF patch. The
patch and the patched disc/EXE are not included; prepare a patched cue from
your own dump first. The patch source and PPF details are in
[docs/TRUE_ANALOGS.md](docs/TRUE_ANALOGS.md#source-and-credits); this project
does not host or mirror it.

```sh
./bootstrap-true-analogs.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

It uses `generated-trueanalogs/` and `build-trueanalogs/`; the stock build is
untouched. Requires a gamepad. See [docs/TRUE_ANALOGS.md](docs/TRUE_ANALOGS.md).

A third profile adds AC6-style triggers on top of True Analogs:

```sh
./bootstrap-ac6-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-ac6-controls.sh
```

It reuses `generated-trueanalogs/` and builds `build-ac6-controls/`. See
[docs/AC6_CONTROLS.md](docs/AC6_CONTROLS.md).

A fourth profile adds keyboard and mouse support on top of True Analogs and the
AC6 trigger plugin:

```sh
./bootstrap-kbm-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

It reuses `generated-trueanalogs/` and builds `build-kbm-controls/`. WASD moves,
the mouse aims, LMB fires, RMB uses the blade, LShift boosts, R changes weapon
and Space double-boosts and holds while held. The pointer stays inside the game
window while it has focus; click once to capture it for mouse look. No gamepad
is required. See [docs/KBM_CONTROLS.md](docs/KBM_CONTROLS.md).

## Documentation

- [Getting started](docs/GETTING_STARTED.md)
- [Disc formats and verification](docs/DISCS.md)
- [Running, controls, saves, BIOS](docs/RUNNING.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Status and FAQ](docs/STATUS_AND_FAQ.md)
- [Legal and licenses](docs/LEGAL.md)
- [Framework documentation index](docs/FRAMEWORK_DOCS.md)
- [True Analogs (optional)](docs/TRUE_ANALOGS.md)
- [AC6-style controls (optional)](docs/AC6_CONTROLS.md)
- [Keyboard and mouse (optional)](docs/KBM_CONTROLS.md)
- [Widescreen 16:9 (experimental, 3D-only, opt-in; HUD/2D known limitation, True Analogs/KBM)](docs/WIDESCREEN.md)
- [AOT native overlays (advanced, True Analogs only)](docs/AOT_OVERLAYS.md)
- [Release notes v0.5.0](docs/RELEASE_NOTES_v0.5.0.md)
- [Release notes v0.4.0](docs/RELEASE_NOTES_v0.4.0.md)

Spanish translations: [docs/es/](docs/es/).

## Legal

This is an unofficial fan project, not affiliated with FromSoftware or Sony.
No game code, assets, audio, textures, BIOS or disc images are distributed.
The generated output is a derivative of your own disc; do not redistribute it.
See [NOTICE](NOTICE) and [docs/LEGAL.md](docs/LEGAL.md).

## Credits

- [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) — PolyForm
  Noncommercial 1.0.0
- [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) — MIT
- OpenBIOS — MIT (PCSX-Redux authors)
