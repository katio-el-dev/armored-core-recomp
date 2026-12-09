**English** | [Español](es/KBM_CONTROLS.md)

# Keyboard and mouse controls (optional, fourth profile)

This is an optional fourth profile: **True Analogs** (VanLaser's third-party
patch), the AC6-style trigger plugin, and a local relative-mouse-aim plugin.
It reuses the same patched EXE and generated C as the True Analogs and AC6
profiles; the stock build is untouched.

The patch and the patched disc/EXE are not distributed. The plugins and the
keybind template in this repository are MIT.

> **Development status:** this profile and the project are under active
> development, built with AI agents under human review. Expect changes.

## Status (2026-12-08)

- Build: `bootstrap-kbm-controls.sh` succeeds and reuses
  `generated-trueanalogs/`.
- Headless boot: `local.ac6-controls.pad` and `local.kbm-controls.mouse`
  activate; P1 reports `type=1` (DualShock) and `analog=true`; the game reaches
  `game_entry` at frame 98.
- P1 stays on the keyboard with a connected pad parked on P2
  (`p2_device = "auto"`).
- Latest windowed run: 11208 frames, exit via window close, 59.28% native, 0
  unsupported instructions and 0 break vectors. The debug pad state showed the
  mouse policy driving P1's right stick while the P2 gamepad stayed neutral.
- Replay analysis exercised fire (Square), blade (Circle), boost (Cross), mouse
  look, WASD movement, weapon change (Triangle/R) and L3 (Space). The Space
  macro produced paired Cross presses about four frames apart (for example
  frames 4722/4726 and 4778/4782).
- Capture-anywhere and the double-boost macro are in this run; whether the
  double boost actually triggers flight and the qualitative camera feel still
  need user confirmation.

## Requirements

- A True Analogs patched disc prepared from your own dump. See
  [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- Linux x86-64, the same requirements as the stock build.
- A keyboard and a mouse. No gamepad is required; this profile is designed for
  the keyboard seat, not for a physical controller.
- P1 must present an analog DualShock: `config/kbm-controls.toml` sets
  `default_mode = "analog"` and `lock_mode = true`. The runtime's default P1
  device is the keyboard. If the launcher asks, choose **Keyboard**.
- The profile keeps P1 on the keyboard and parks a connected gamepad on the
  unused P2 seat (`p1_device = "keyboard"`, `p2_device = "auto"`), so a pad
  cannot take over the right stick or block mouse capture. A saved
  `settings.toml` still overrides these defaults: choose Keyboard for P1 and
  Auto/none for P2 in the launcher if needed.

## Build

```sh
./bootstrap-kbm-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
```

It reuses `generated-trueanalogs/` (same patched EXE), builds
`build-kbm-controls/`, and installs `config/kbm-keybinds.ini` as
`build-kbm-controls/keybinds.ini` **only if that file does not exist**. Delete
`build-kbm-controls/keybinds.ini` to reinstall the KBM layout.

## Run

```sh
./run-kbm-controls.sh
```

The launcher is skipped by default. Pass `--launcher` to show it. The script
accepts `--disc`, `--build-dir` and the runtime flags in
[RUNNING.md](RUNNING.md#run-flags); `-h`/`--help` prints its usage.

## Mapping

| Input | Guest input | Action |
|---|---|---|
| Arrow keys | D-pad | Menus and fallback |
| W / A / S / D | Left stick | Move and strafe |
| Mouse | Right stick | Camera turn/pitch |
| LMB | R2 → Square (AC6 plugin) | FIRE |
| RMB | R1 → Circle (AC6 plugin) | BLADE / melee |
| LShift | L2 → Cross (AC6 plugin) | BOOST / dash |
| R | L1 → Triangle (AC6 plugin) | CHANGE WEAPON |
| MMB | — | Free; bind it in `keybinds.ini` if wanted |
| Space | Cross (menus) / L3 (combat) | Confirm in menus; double boost / fly in combat |
| Backspace | Circle | Cancel / blade alternative |
| Z | Square | Fire alternative |
| V | Triangle | Change alternative |
| Return | Start | Start / pause |
| Right Shift | Select | Select |
| Escape | host | Release mouse capture |

Only player 1. The arrows stay on the D-pad because the game's menus read the
D-pad, not the sticks; WASD drives the left stick during gameplay. The
right-stick bindings are deliberately `None`: the mouse policy owns them, and
a native right-stick press releases capture.

The AC6 plugin maps R1/L1/L2/R2 to guest face buttons; `keybinds.ini` chooses
the physical key or mouse button that presses them. To remap an action, edit
the `l1`/`l2`/`r1`/`r2` lines in `build-kbm-controls/keybinds.ini` and restart,
or use the launcher's Controls page. For the double boost, edit `l3` (and keep
`cross` on the same key if you also want menu confirm). The bootstrap never
overwrites an existing file; delete it to reinstall the template.

## Mouse capture

- The pointer is **confined to the game window while it has focus** (SDL
  mouse rect), even before LMB captures it for relative look. This is what
  stops it leaking to the desktop in windowed/borderless mode. Alt-tab or focus
  loss releases the confinement; `PSX_KBM_CONFINE_WINDOW=0` disables it.
- The **first LMB press in the game window** captures the pointer for relative
  look; that click is consumed and does not fire.
- In combat the captured mouse drives the camera; menus and the attract demo
  keep the stock pad and a neutral right stick, so the pointer is captured but
  nothing moves.
- After capture, LMB fires, RMB uses the blade, LShift boosts and R changes
  weapon.
- **Escape** releases the relative capture (the pointer stays confined to the
  window). Focus loss, a host menu and a native right-stick press also release
  it.
- Capture persists across menus, cutscenes and Start while output is suspended,
  so re-entering combat does not require another click.

If you release capture, the next LMB press recaptures and does not fire; press
it again to fire.

## Double boost (Space)

The KBM launcher exports `PSX_KBM_DOUBLE_BOOST=1`; the AC6 plugin watches the
virtual L3 input in combat. Space is bound twice in `keybinds.ini`: `cross`
keeps menu confirm, `l3` is the macro input.

In combat, a Space press emits two Cross pulses. Defaults are a 2-frame first
press, a 2-frame gap and a 6-frame second press (60 Hz); the macro advances once
per guest VBlank, so it is frame-exact instead of host-clock dependent. The
second press is deliberately longer so the game has time to register the
flight/float transition. The direct Cross from the same key is suppressed.
Release and press again for another double boost; holding Space does not repeat
it. In menus the plugin is inactive, so Space keeps its Cross binding and
confirms.

The timing is configurable in guest frames:

| Variable | Default | Meaning |
|---|---|---|
| `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` | `2` | First Cross press |
| `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` | `2` | Release between the two presses |
| `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` | `6` | Second Cross press |
| `PSX_KBM_DOUBLE_BOOST` | `1` | `0` disables the macro |

Example:

```sh
PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES=10 ./run-kbm-controls.sh
```

To remap it, change `l3`; keep `cross` on the same key if you want menu confirm
from the same button.

## Sensitivity

The plugin reads these environment variables at activation:

| Variable | Default | Meaning |
|---|---|---|
| `PSX_KBM_MOUSE_SENS` | `0.01` | Stick units per mouse count |
| `PSX_KBM_MOUSE_TAU_MS` | `120` | Decay time constant in milliseconds |
| `PSX_KBM_MOUSE_INVERT_Y` | `0` | `1` inverts vertical look |

Example:

```sh
PSX_KBM_MOUSE_SENS=0.02 ./run-kbm-controls.sh
PSX_KBM_MOUSE_SENS=0.005 PSX_KBM_MOUSE_TAU_MS=200 ./run-kbm-controls.sh
```

The activation line reports the effective values:

```
psxrecomp: KBM mouse look active (P1, True Analogs; sens=0.010 tau=120ms)
```

## What it does not do

- No free-look: the True Analogs right stick is turn/pitch rate, not a free
  camera or mouse-look absolute aim.
- No gamepad support in this profile. Use the True Analogs or AC6 profile for
  a physical controller.
- P1 only; offline only; recorded replays are broken by the True Analogs patch.
- The combat detector is the same signature/timer used by the AC6 plugin.
  Garage and arena are unverified; on doubt the plugins return the stock pad.
- No separate left/right weapons, quick boost, assault boost or weapon bays.
- The double boost is a fixed two-pulse macro, not a separate game action; its
  timing may need tuning for other builds or patches.
- HUD prompts keep the PSX buttons; the plugin does not rewrite the in-game
  keymap.

## Technical appendix

### Plugins

- `src/ac6_controls.c` — AC6-style triggers; `local.ac6-controls.pad`.
- `src/mouse_look.c` — relative mouse aiming; `local.kbm-controls.mouse`.
- Manifest: `mods/kbm-controls/packages/local.kbm-controls/1.0.0/manifest.toml`.
- The build passes both sources through `PSX_EXTRA_SOURCES` and the package
  tree through `PSX_PRELOADED_MODS`.

### Mouse policy

`src/mouse_look.c` registers `psx_mod_set_local_mouse_policy()` with:

- `eligible` = capture is allowed anywhere in the game window, and confines the
  pointer to that window while it has focus (SDL mouse rect, with grab
  fallback), so the cursor cannot leave a windowed/borderless session. The
  policy still gates on focus, host menus and a native right-stick press.
- `event` / `sample` = combat-only output. Outside combat the plugin clears the
  accumulator and emits a neutral right stick; the pointer stays captured.
- In combat, `event` accumulates `dx/dy` into a virtual right-stick deflection;
  `sample` decays it with `exp(-dt/tau)` and emits
  `rx = 128 + clamp(mx*127)`, `ry = 128 + clamp(my*127)` (0..255).

It enables `psx_mod_set_local_mouse_persistent_capture(1)` and
`psx_mod_set_local_mouse_capture_across_transitions(1)`. The runtime owns
relative capture, event ordering and the host gates; the plugin never writes
game RAM.

### Double boost

`src/ac6_controls.c` reads `PSX_KBM_DOUBLE_BOOST` at activation; the KBM run
script exports it as `1`, and the AC6 profile leaves it unset. In combat, a
press of the virtual L3 input requests a macro that is advanced once per guest
VBlank and emits two Cross pulses:

- first press: `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` (default 2 frames)
- gap: `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` (default 2 frames)
- second press: `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` (default 6 frames)
- then released

The direct Cross bit from the same key is suppressed, so Space does not also
send a single boost. Holding the key does not repeat the macro; release and
press again. `keybinds.ini` binds `cross = Space` for menu confirm and
`l3 = Space` for the macro; the plugin is inactive in menus.

### Keybinds

`config/kbm-keybinds.ini` is the recommended layout. The runtime reads
`keybinds.ini` next to the executable; the bootstrap copies the template only
when the build directory has no file yet. The launcher's Controls page can
rebind the same values live.

## Legal

The True Analogs PPF, patched disc, patched EXE and generated/build outputs are
third-party/derived and are not distributed. The plugin sources in this repo
are MIT. See [LEGAL.md](LEGAL.md) and [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
