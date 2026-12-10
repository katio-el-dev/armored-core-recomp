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

## Status (2026-12-09)

- **User-confirmed working** (2026-12-09): mouse capture stays active while
  holding LMB and moving the camera/controls; the cursor no longer reaches the
  desktop. Space (tap + hold) triggers the flight/double boost reliably.
- Build: `bootstrap-kbm-controls.sh` succeeds and reuses
  `generated-trueanalogs/`; headless boot reaches `game_entry` at frame 98 with
  P1 on the keyboard and a connected pad parked on P2 (`p2_device = "auto"`).
- Mouse look is integrated into `local.ac6-controls.pad` via SDL relative mode
  (no separate local mouse policy or window rect). The capture click is
  consumed; Escape or focus loss releases; menus stay neutral.
- Double boost is a VBlank macro: 2-frame Cross tap, 2-frame gap, then Cross
  held while Space is held (minimum 4 frames).
- Key map: LMB fire, RMB blade, LShift boost/dash, R change weapon, Space double
  boost + hold. All are remappable in `keybinds.ini`.
- Windowed runs reached gameplay with 0 unsupported instructions and 0 break
  vectors; the branch remains experimental.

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

The launcher also exports `PSX_WS_ASPECT` (default `4:3`) for the optional
widescreen plugin: the display aspect is mod-owned on PSX, and `4:3` keeps
the v0.5.0 behavior. Set `PSX_WS_ASPECT=16:9` to opt into the experimental
wide view. The widescreen profile is **3D-only** in v1: the HUD and 2D menus
are a known limitation. See [WIDESCREEN.md](WIDESCREEN.md).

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
| Space | Cross (menus) / L3 (combat) | Confirm in menus; double boost + hold in combat |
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

- The **first LMB press in the game window** captures the pointer in relative
  mode; SDL hides and confines it while captured. A click that only focuses the
  window may not capture; click again if the cursor is still visible.
- In combat the captured mouse drives the camera; menus and the attract demo
  keep the stock pad and a neutral right stick, so the pointer is captured but
  nothing moves.
- After capture, LMB fires, RMB uses the blade, LShift boosts and R changes
  weapon. The click that acquires capture is consumed and does not fire.
- **Escape** releases the relative capture. Focus loss and a host menu also
  release it.
- Capture persists across menus, cutscenes and Start while output is suspended,
  so re-entering combat does not require another click.

If you release capture, the next LMB press recaptures and does not fire; press
it again to fire.

## Double boost (Space)

The KBM launcher exports `PSX_KBM_DOUBLE_BOOST=1`; the AC6 plugin watches the
virtual L3 input in combat. Space is bound twice in `keybinds.ini`: `cross`
keeps menu confirm, `l3` is the macro input.

In combat, the game's flight input is "boost twice and keep the second press".
A single Space press makes the macro do exactly that:

- 2 frames: Cross pressed (first tap)
- 2 frames: Cross released
- then: Cross pressed and **held while Space is held**

If you release Space early, the second press still lasts the minimum
`PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` (default 4 frames). Release Space to stop
the held boost. The direct Cross from the same key is suppressed; the macro is
inactive in menus, so Space keeps its Cross binding and confirms.

The timing is configurable in guest frames:

| Variable | Default | Meaning |
|---|---|---|
| `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` | `2` | First Cross tap |
| `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` | `2` | Release between the tap and the hold |
| `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` | `4` | Minimum second press; holding Space keeps Cross down |
| `PSX_KBM_DOUBLE_BOOST` | `1` | `0` disables the macro |

Example:

```sh
PSX_KBM_DOUBLE_BOOST_GAP_FRAMES=1 ./run-kbm-controls.sh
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
psxrecomp: KBM mouse look active (integrated; sens=0.010 tau=120ms)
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

- `src/ac6_controls.c` — AC6-style triggers plus integrated KBM mouse look;
  `local.ac6-controls.pad`.
- `src/widescreen_mode.c` — the mod-owned fixed display aspect
  (`local.widescreen.aspect`); see [WIDESCREEN.md](WIDESCREEN.md).
- Manifest: `mods/kbm-controls/packages/local.kbm-controls/1.0.0/manifest.toml`.
- The build passes that source through `PSX_EXTRA_SOURCES` and the package
  tree through `PSX_PRELOADED_MODS`.

### Mouse look (integrated)

`src/ac6_controls.c` manages capture and relative sampling in the pad transform
when `PSX_KBM_MOUSE=1` (the KBM launcher exports it):

- the first LMB in the focused game window calls
  `SDL_SetWindowRelativeMouseMode(true)`; the capture click's R2/Square are
  suppressed so it does not fire;
- `SDL_GetRelativeMouseState` feeds a decaying right-stick deflection
  (`PSX_KBM_MOUSE_SENS`, `_TAU_MS`, `_INVERT_Y`);
- Escape or focus loss releases the capture; menus output a neutral right
  stick;
- no separate local mouse policy or window rect is used. This avoids the
  framework policy's strict event-timestamp resets that were dropping capture
  during fast motion.

The plugin never writes game RAM.

### Double boost

`src/ac6_controls.c` reads `PSX_KBM_DOUBLE_BOOST` at activation; the KBM run
script exports it as `1`, and the AC6 profile leaves it unset. In combat, a
press of the virtual L3 input requests a macro that is advanced once per guest
VBlank:

- first tap: `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` (default 2 frames)
- gap: `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` (default 2 frames)
- second press: held while L3/Space is down, with a minimum of
  `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` frames (default 4)
- release Space to release Cross

The direct Cross bit from the same key is suppressed, so Space does not also
send a single boost. `keybinds.ini` binds `cross = Space` for menu confirm and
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
