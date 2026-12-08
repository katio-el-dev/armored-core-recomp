**English** | [Español](es/RELEASE_NOTES_v0.1.0.md)

# v0.1.0 — early bring-up

Source-only release. **No game data is included.** You need your own Armored
Core (USA) dump (SCUS-94182).

## What works

- Builds from your own `.chd`, `.cue` + `.bin` or `.iso`.
- Verified on Linux x86-64: power-on, OpenBIOS (LLE), splash, intro, demo and
  title screen render.
- The generated C is reproducible byte-for-byte from the same dump.
- A clean clone builds and runs with the pinned submodules.

## Not verified yet

- Deterministic frame parity against a reference emulator.
- Full gameplay, saves across sessions, long sessions.
- Gamepads and the `ENHANCED` profile.
- Windows, macOS, WSL and Steam Deck.

## Install

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
./run.sh
```

## Legal

Unofficial fan project, not affiliated with FromSoftware or Sony. No game
code, assets, audio, textures, BIOS or disc images are distributed. Do not
redistribute `generated/` or builds.
