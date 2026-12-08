**English** | [Español](es/RELEASE_NOTES_v0.3.0.md)

# v0.3.0 — optional AC6-style controls profile

Source-only release. **No game data is included.** You need your own Armored
Core (USA) dump (SCUS-94182).

## Added

- Third optional profile: **`ac6-controls`**, built on top of True Analogs.
- Context-sensitive trigger plugin `local.ac6-controls.pad`:
  RT fire, LT boost, R1 blade, L1 change; menus and the attract demo keep the
  stock pad.
- `bootstrap-ac6-controls.sh`, `run-ac6-controls.sh`,
  `config/ac6-controls.toml`, `src/ac6_controls.c` and the mod manifest.
- The AC6 profile reuses `generated-trueanalogs/` (same patched EXE) and builds
  `build-ac6-controls/`.
- CMake cache vars `PSX_PRELOADED_MODS` / `PSX_EXTRA_SOURCES` isolate the
  plugin; the stock and True Analogs builds are untouched.
- Bilingual documentation: `docs/AC6_CONTROLS.md` and
  `docs/es/AC6_CONTROLS.md`.

## Verified

- Stock: re-verified with 7 framework packages, 0 game-owned, digital pad.
- True Analogs: generated C identical 44/44; patched EXE matches VanLaser
  v1.53; build and boot.
- AC6 profile: 8 packages (1 game-owned + 7 framework); the plugin activates;
  analog pad; boot frame 1722, 68.5% native, 0 unsupported instructions, 0
  text-guard divergences.
- The plugin mapping and menu inertness were validated in the reference test;
  the public build uses the same plugin source and generated C.

## Not verified yet

- Deterministic frame parity, full gameplay, saves across sessions, long
  sessions.
- AC6 mission mapping re-test on the public build (activation and boot were
  verified; the reference test validated the mapping).
- Garage/arena combat detection; gamepads other than the reference;
  `ENHANCED`; Windows, macOS, WSL and Steam Deck.

## Install (stock)

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
./run.sh
```

## Install (True Analogs)

```sh
./bootstrap-true-analogs.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

## Install (AC6 controls)

```sh
./bootstrap-ac6-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-ac6-controls.sh
```

Requires a gamepad. The True Analogs patch is third-party and is not
distributed; prepare it from your own disc.

## Legal

Unofficial fan project, not affiliated with FromSoftware or Sony. No game
code, assets, audio, textures, BIOS or disc images are distributed. The True
Analogs PPF is third-party and is not distributed by this project. The AC6
controls plugin is MIT. Do not redistribute `generated/`,
`generated-trueanalogs/` or builds.
