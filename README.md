# armored-core-recomp

Unofficial source-level recompilation of **Armored Core (USA)** (SCUS-94182)
for PC, built on the [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp)
framework.

**No game data is included.** You need your own legally obtained disc dump.
`bootstrap.sh` reads it locally, generates the C translation and builds the
runtime on your machine.

## Status

Early bring-up. Verified: power-on, OpenBIOS (LLE), splash, intro, demo and the
title screen render. Frame parity against a reference emulator and full
gameplay are still in progress. Expect rough edges.

## Requirements

- Linux x86-64 (Windows/WSL not tested in this cut)
- Python 3.10+, git
- ~6 GB free disk (disc staging + generated C + build)
- A C/C++ toolchain. If CMake/Ninja/Clang are missing, the build downloads a
  pinned `cmake-clang-v1` pack on first run.
- Your own Armored Core (USA) dump: `.chd`, `.cue` + `.bin`, or `.iso`.

## Quick start

```sh
git clone --recursive https://github.com/<you>/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
./run.sh
```

First run takes roughly 10–30 minutes depending on CPU (about 5–10 on a
modern 6-core; it compiles ~1.45M lines of generated C). Later runs skip the
compile; disc verification and code generation are incremental.

Supported inputs:

- `.chd` (recommended): verified via libchdr against the Redump track digests.
- `.cue` + `.bin`: verified against the same digests.
- `.iso` (cooked 2048): normalized to MODE2/2352 first; identity is checked via
  the extracted boot EXE (`SCUS_941.82`) because the conversion zeroes ECC.

Wrong region/revision dumps are rejected.

## What bootstrap does

1. Initializes the pinned submodules.
2. Verifies your dump.
3. Normalizes/prepares the disc image locally.
4. Runs `psxrecomp_cli.py generate` → `generated/` (gitignored).
5. Builds the runtime into `build/`.
6. Saves the disc path for `run.sh`.

Useful options: `--jobs N` (default `min(nproc, 6)`), `--build-dir DIR`,
`--profile ENHANCED`, `--clean`, `--skip-build`.

## Legal

This is an unofficial fan project, not affiliated with FromSoftware or Sony.
No game code, assets, BIOS or disc images are distributed. The generated
output is a derivative of your own disc; do not redistribute it. See `NOTICE`.

## Credits

- psxrecomp — PolyForm Noncommercial 1.0.0
- recomp-ui — MIT
- OpenBIOS — MIT (PCSX-Redux authors)
