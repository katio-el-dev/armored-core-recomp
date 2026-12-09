**English** | [Español](es/RELEASE_NOTES_v0.4.0.md)

# v0.4.0 — optional keyboard and mouse profile

Source-only release. **No game data is included.** You need your own Armored
Core (USA) dump (SCUS-94182). This profile also requires the disc patched with
the third-party **True Analogs** patch.

## Added

- Fourth optional profile: **`kbm-controls`**, built on top of True Analogs.
  It combines the True Analogs patch, the AC6-style trigger plugin and an
  integrated mouse look in `local.ac6-controls.pad`.
- Mouse look: SDL relative mode; the first LMB press captures the pointer; the
  capture click is consumed (at most 100 ms); Escape or focus loss releases the
  capture; menus output a neutral right stick. It does not use the framework's
  local mouse policy or a window rect.
- Double boost: Space taps Cross (2 frames), releases it for a gap (2 frames)
  and then holds Cross while Space is held (minimum 4 frames). Releasing Space
  cuts the held press.
- `bootstrap-kbm-controls.sh`, `run-kbm-controls.sh`,
  `config/kbm-controls.toml`, `config/kbm-keybinds.ini` and the
  `mods/kbm-controls/` manifest.
- Bilingual documentation: `docs/KBM_CONTROLS.md` and
  `docs/es/KBM_CONTROLS.md`.

## Mapping

| Input | Action |
|---|---|
| LMB | Fire |
| RMB | Blade / melee |
| LShift | Boost / dash |
| R | Change weapon |
| Space | Double boost + hold |
| W / A / S / D | Move / strafe |
| Mouse | Camera turn and pitch |
| Arrow keys | Menus |
| MMB | Free (bind it in `keybinds.ini` if wanted) |
| Escape | Release mouse capture |

P1 uses the keyboard; a connected gamepad is parked on P2
(`p2_device = "auto"`) so it cannot take over the right stick or block mouse
capture.

## Verified

- The build succeeds and reuses `generated-trueanalogs/` (same patched EXE).
- Headless boot reaches `game_entry` at frame 98; `local.ac6-controls.pad` is
  active and P1 presents an analog DualShock.
- Windowed, user-confirmed: mouse capture stays active while holding LMB and
  moving the camera/controls; Space (tap + hold) triggers the flight/double
  boost; 0 unsupported instructions and 0 break vectors in the test runs.
- Last representative KBM run: ~61.5% native / ~38.5% interpreted. This is the
  **runtime instruction share**, not frame parity and not static coverage;
  `overlay_loader.loads=0` in that run.

## Not verified yet

- Deterministic frame parity, full gameplay, saves across sessions, long
  sessions.
- Garage/arena; gamepads other than the reference; `ENHANCED`; Windows, macOS,
  WSL and Steam Deck.
- No free-look, no separate left/right weapons and no quick boost. This profile
  is experimental.

## Install (KBM)

```sh
./bootstrap-kbm-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

The True Analogs patch is third-party and is not distributed; prepare it from
your own disc. The stock, True Analogs and AC6 profiles are unchanged.

## Legal

Unofficial fan project, not affiliated with FromSoftware or Sony. No game
code, assets, audio, textures, BIOS or disc images are distributed. The True
Analogs PPF and the patched disc/EXE are not distributed by this project. The
AC6 controls plugin is MIT. Do not redistribute `generated/`,
`generated-trueanalogs/` or builds.

## Links

- [Keyboard and mouse controls](KBM_CONTROLS.md)
- [True Analogs (optional)](TRUE_ANALOGS.md)
- [Legal and licenses](LEGAL.md)
