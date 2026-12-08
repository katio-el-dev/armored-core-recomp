**English** | [Español](es/AC6_CONTROLS.md)

# AC6-style controls (optional, third profile)

This is an optional third profile: **True Analogs** (VanLaser's third-party
patch) plus a small runtime plugin that maps the physical triggers to AC1
actions.

The patch and the patched disc/EXE are not distributed. The plugin is MIT and
lives in this repository (`src/ac6_controls.c`).

> **Development status:** this profile and the project are under active
> development, built with AI agents under human review. Expect changes.

For keyboard and mouse, see [KBM_CONTROLS.md](KBM_CONTROLS.md). The AC6 profile
is gamepad-oriented; the KBM profile adds mouse look and a WASD layout on top
of the same trigger plugin.

## Requirements

- A True Analogs patched disc prepared from your own dump. See
  [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- A DualShock-compatible gamepad. The patched parser rejects digital packets.
- The same Linux x86-64 requirements as the stock build.

## Build

```sh
./bootstrap-ac6-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
```

It reuses `generated-trueanalogs/` (same patched EXE) and builds
`build-ac6-controls/`. The stock and True Analogs builds are untouched.

## Run

```sh
./run-ac6-controls.sh
```

The launcher may appear so you can map the gamepad. The AC6 controls plugin is
enabled by default; disable **AC6-style triggers** in Mods to return to the
stock True Analogs pad.

`run-ac6-controls.sh` accepts `--disc`, `--build-dir` and the runtime flags in
[RUNNING.md](RUNNING.md#run-flags); `-h`/`--help` prints the script usage.

## Mapping

| Input | Guest button | AC1 action |
|---|---|---|
| RT / R2 | Square | FIRE WEAPON |
| LT / L2 | Cross | BOOST |
| R1 | Circle | ACTION/SWORD (blade) |
| L1 | Triangle | CHANGE WEAPON |
| Left stick | — | move/strafe (True Analogs) |
| Right stick | — | camera (True Analogs) |
| D-pad, face buttons, Start/Select | — | unchanged |

Only player 1. In menus and the attract demo the plugin does nothing: the
stock pad passes through. L2/R2 are released in combat so the triggers do not
also press LOOK UP/DOWN.

## What it does not do

- No separate left/right weapons: AC1 has one FIRE, one blade, one boost and
  one change.
- No hard/soft lock, quick boost, assault boost or weapon bays.
- The left stick is 8-way with a threshold, not proportional.
- HUD prompts keep the PSX buttons; the plugin does not rewrite the keymap.

## Limitations

- Offline only; the patched build is not netplay-compatible.
- Recorded replays are broken by the True Analogs patch.
- Save compatibility with the stock build is untested.
- Combat detection is verified in a stock mission; garage/arena are
  unverified.
- P1 only; P2 keeps the stock scheme.

## Technical appendix

### Pad parser

- Stock parser at `0x80016A3C` accepts digital packets
  (`byte1 & 0xF0 == 0x40`).
- True Analogs changes the check to `byte1 & 0xD0 == 0x50`, accepting only
  analog DualShock (`0x73`). If the pad falls back to digital, no button
  reaches the game. The plugin keeps `type = DUALSHOCK`.
- The raw packet is at `0x8005A268`; RX/RY/LX/LY at `0x8005A26C..0x8005A26F`.

### Combat detection

- Poll signature at `0x80079524`: `0x27BDFFE8`, `0xAFB00010`, `0x3C108004`.
- Gameplay timer at `0x801A5DC4` must be non-zero.
- Menus and the attract demo do not satisfy both. On doubt the plugin returns
  the stock pad (fail-safe toward menus).

### Plugin

- `src/ac6_controls.c`; manifest at
  `mods/ac6-controls/packages/local.ac6-controls/1.0.0/manifest.toml`.
- Uses `psx_mod_set_pad_transform(0, ...)` from
  `psxrecomp/runtime/include/mod_plugins.h`; no game RAM is written.
- Trigger threshold: press above 96, release below 64 (hysteresis).
- L1/R1 strafe is suppressed in combat; the left stick handles strafe.

### Keymap note

AC1 has one 12-action combat keymap; menus read the raw pad. The
`CONTROL CONFIG` screen does not offer L1/L2/R1/R2, so the plugin presses
standard face buttons instead of rewriting the keymap. If you change the
in-game keymap, the plugin output changes with it.

## Legal

The True Analogs PPF, patched disc, patched EXE and generated/build outputs are
third-party/derived and are not distributed. The plugin source in this repo is
MIT. See [LEGAL.md](LEGAL.md) and [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
