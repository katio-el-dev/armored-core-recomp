**English** | [Español](es/RELEASE_NOTES_v0.2.0.md)

# v0.2.0 — optional True Analogs build

Source-only release. **No game data is included.** You need your own Armored
Core (USA) dump (SCUS-94182).

## Added

- Optional **True Analogs** build based on VanLaser's third-party PPF patch.
  The patch and the patched disc/EXE are not included; you supply the patched
  cue and the project generates/builds in separate directories.
- `bootstrap-true-analogs.sh`, `run-true-analogs.sh`,
  `config/true-analogs.toml`.
- Bilingual True Analogs documentation (English/Spanish).
- CMake parameterization (`PSX_GAME_C_DIR`, `PSX_STAGED_GAME_CONFIG`) so the
  stock and True Analogs builds never mix.
- The stock build and stock documentation are unchanged.

## Verified

- Stock: power-on, OpenBIOS (LLE), splash, intro, demo and title screen
  render; a clean clone builds and runs.
- True Analogs: the generated C is byte-for-byte identical to the reference
  tree (44/44 files); the extracted patched EXE matches VanLaser v1.53; the
  public build boots headless with OpenBIOS and reports an analog pad.
- The stock build was re-verified after the CMake parameterization.

## Not verified yet

- Deterministic frame parity against a reference emulator.
- Full gameplay, saves across sessions, long sessions.
- True Analogs movement/strafe (camera control was confirmed in the original
  test).
- Gamepads in this public cut; `ENHANCED`; Windows, macOS, WSL and Steam Deck.

## Install (stock)

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
./run.sh
```

## Install (True Analogs)

1. Obtain the True Analogs PPF for SCUS-94182 from its author.
2. Apply it to a **copy** of your own Track 01; keep the original intact.
3. Build and run:

```sh
./bootstrap-true-analogs.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

Requires a gamepad. See `docs/TRUE_ANALOGS.md`.

## Legal

Unofficial fan project, not affiliated with FromSoftware or Sony. No game
code, assets, audio, textures, BIOS or disc images are distributed. The
True Analogs patch is third-party and is not distributed by this project.
Do not redistribute `generated/`, `generated-trueanalogs/` or builds.
