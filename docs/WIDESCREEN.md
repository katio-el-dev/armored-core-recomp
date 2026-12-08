**English** | [Español](es/WIDESCREEN.md)

# Widescreen research (branch `feat/widescreen`)

Status: **experimental research branch**. `main` keeps the stock 4:3 profiles.
This branch is not merged and 16:9 is **not accepted yet**. 21:9 is only a
runtime selector; it has not been evaluated.

> **Development status:** this branch is AI-assisted research and is under
> active development. Expect changes; it is not merged.

The branch starts from `main` at the `v0.3.0` release commit and carries the
widescreen profile, the aspect mod and these notes. The generated code and
builds are gitignored; rebuild them with `bootstrap-widescreen.sh`.

## Why a branch

Widescreen is a per-game reverse-engineering effort, not a config toggle:

- PSX widescreen is **mod-owned**. `game.toml [video] aspect_ratio` is clamped
  to 4:3 by the runtime; a mod must call `psx_mod_set_fixed_display_aspect()`.
- 3D gameplay detection needs either a per-prim tag helper
  (`sprite_tag_funcs`, found with Ghidra) or the generic `gte_game_mode`.
- Culling, HUD, 2D backgrounds and FMVs need per-title validation.

Keeping this on `main` would imply the port is 16:9-ready when it is not, and
would expose an experimental profile to users before its research is done.

## What is on the branch

| File | Purpose |
|---|---|
| `config/widescreen.toml` | Stock profile with `[widescreen]` and `[widescreen.cull]` blocks; separate `generated-widescreen/` |
| `bootstrap-widescreen.sh` | Generates and builds `generated-widescreen/` + `build-widescreen/` |
| `run-widescreen.sh` | Launches the profile; `PSX_WS_ASPECT=16:9` (default) or `21:9` |
| `src/widescreen_mode.c` | Activation plugin `local.widescreen.aspect`; calls `psx_mod_set_fixed_display_aspect()` |
| `mods/widescreen/packages/local.widescreen/1.0.0/manifest.toml` | Mod package; feature enabled by default |
| `docs/WIDESCREEN.md`, `docs/es/WIDESCREEN.md` | This research log |

The stock, True Analogs and AC6 profiles are untouched. The widescreen build
uses the **stock** EXE and the original disc; it is not layered on True
Analogs.

## How the aspect is selected

`psxrecomp` logs this when the config asks for 16:9 without a mod:

```
psxrecomp: widescreen is mod-owned on PSX; clamping display aspect 16:9 -> 4:3
```

The `local.widescreen.aspect` plugin runs at activation and calls:

```c
psx_mod_set_fixed_display_aspect(16, 9);
```

`run-widescreen.sh` exports `PSX_WS_ASPECT` (default `16:9`); the plugin parses
it and selects the fixed aspect. The runtime logs:

```
psxrecomp: mod selected fixed display aspect 16:9
psxrecomp: widescreen mod active (16:9)
```

`game.toml [video] aspect_ratio` stays `"4:3"` as the fallback; the mod is the
authority.

## Renderer paths: native-wide vs squash

The framework has two wide paths, and they are not equivalent:

| | Native-wide (`native_wide = true`) | Squash/projection (`native_wide = false`) |
|---|---|---|
| What it does | Renders a wider FOV into a wider host surface, presents 1:1 | Compresses a wider FOV into the 320 frame, presents stretched |
| Renderer | **Software only** (hidden on OpenGL) | OpenGL and software |
| HUD | Does **not** squash the HUD | `hud_sprt_squash` / `auto_ui_squash` |
| Status here | Rejected: black screen after the FromSoftware logo on OpenGL; text misaligned | Current profile; OpenGL; HUD correction |

The current config therefore uses:

```toml
[widescreen]
native_wide = false
```

## Current profile

```toml
[video]
renderer = "opengl"
aspect_ratio = "4:3"      # clamped; the mod selects the real aspect

[widescreen]
native_wide = false
gte_game_mode = true      # generic 3D gameplay detector
hud_sprt_squash = true
auto_ui_squash = true
auto_ui_anchor = "in_place"
auto_ui_size = "proportional"

[widescreen.cull]
auto_screen_x = true
screen_w_imms = ["0x101", "0x103", "0x119"]
screen_h_imms = ["0x121"]
a1_sites = [
  "0x80012768", "0x80012EA4", "0x80013CF8", "0x800143E8",
  "0x8001451C", "0x800152FC", "0x8001FD2C", "0x80022F44",
  "0x800240E0", "0x8002C0AC", "0x8002C788", "0x8002DD20",
  "0x80030570",
]
```

`auto_ui_anchor = "in_place"` keeps mid-screen text where the 4:3 layout puts
it; `"edges"` is the alternative for corner HUD. `auto_ui_size =
"proportional"` leaves the HUD unchanged up to 16:9 and shrinks it beyond.

## What was verified

### Runtime selects the mod

```
psxrecomp: mod selected fixed display aspect 16:9
psxrecomp: widescreen mod active (16:9)
psxrecomp: widescreen 16:9 (GTE X-squash + stretched present + HUD squash;
           engages at game entry)
```

Build staging: **8 packages = 1 game-owned + 7 framework-owned**.

### `gpu_state` at the intro (squash path)

```
mode = 1
configured = 1
squash = [3, 4]            # 0.75x GTE X-squash
active = 0
x_margin = 0
present_native_43 = 1      # intro/title/menu are pinned 4:3
game_mode = 0
auto_ui.configured = 1
auto_ui.in_place = 1
```

The intro/title/menu remain 4:3 **by design**: BIOS, FMV, title and menus are
pillarboxed; widescreen engages only in 3D gameplay. At 24 s and 60 s the
screenshots are the intro mech, 320×240, 4:3.

### `gpu_state` in native-wide (rejected path)

```
mode = 2
x_margin = 43   (16:9) / 96 (21:9)
nw_extra = 0
present_native_43 = 1
```

The window was black after the FromSoftware logo on OpenGL, and the text was
misaligned. This matches the framework note: native-wide 16:9 is software-only
and does not squash the HUD.

### Static widescreen scan

`psxrecomp-analyze --scan-widescreen` on `disc/SCUS_941.82`:

- 52 GTE functions.
- 2 functions carry the auto-detected screen-extent signature with
  `screen_w_imms = [0x101, 0x103, 0x119]`, `screen_h_imms = [0x121]`.
  The analyzer warns that these do not match a console display mode; treat them
  as a guess.
- With explicit 320×240 imms (`0x140,0x141` / `0xF0,0xE0`) the scan finds **0**
  auto_screen_x functions.
- 0 `bias_sites`, 0 `range_sites`, 0 explicit `screen_x_sites`.
- **13 `a1_sites`** at 50 % confidence (repurposable nops before a caller-
  supplied X margin): the real world-culling candidates.

The scan is static only: no runtime, trace or overlay capture was read. It does
not scan `COM/FDAT.T` overlays.

### `gte_game_mode`

Without `sprite_tag_funcs`, a 3D frame has no tagged prim and the runtime's
`ws_game_mode` classifies it as 2D/menu, keeping it 4:3. `gte_game_mode` marks
a frame as gameplay when it projects at least 3 GTE vertices, with a 45-frame
hysteresis. The previous squash build did not have it; the current build does.
**The mission test is still pending** (see below).

### 21:9

The same mod accepts `PSX_WS_ASPECT=21:9`:

```
x_margin = 96 at the 256-wide intro; the formula gives ~120 at 320
```

No visual evaluation has been done. The framework documents that its
background/parallax generation may not reach 21:9; expect black/void edges in
2D backdrops. 21:9 is future work after 16:9 is accepted.

## What was tried and rejected

- **Native-wide 16:9 on OpenGL**: black screen after the logo; HUD/text not
  squashed. The framework's native-wide 16:9 is software-only.
- **Squash without `gte_game_mode`**: the intro/title stayed 4:3 (expected) and
  the 3D mission was also classified as 2D, so it stayed 4:3. `gte_game_mode`
  is the generic fix; mission validation is pending.
- **`[video] aspect_ratio = "16:9"` alone**: clamped to 4:3; a mod is required.

## Open research tasks

1. **Mission validation.** Enter a mission and check `gpu_state`:
   `game_mode = 1`, `present_native_43 = 0`, `active = 1`,
   `x_margin ≈ 53` (320-wide), `squash = [3, 4]`. If the mission is still 4:3,
   inspect `gte_verts` / `last_3d_frame` / `game_mode`; the GTE projections may
   not be counted or the game may reach the 3D through an overlay.
2. **`sprite_tag_funcs` / `sprite_anchor_addr`.** Required for per-prim
   proportion correction (characters/billboards are not stretched) and for the
   tagged-prim game-mode path. This needs a Ghidra pass: find the shared
   per-prim helper called with the prim pointer in `$a0`, the RTPS/RTPT
   preamble that stores the projected SXY anchor, and the anchor scratchpad
   address. The framework's `WIDESCREEN.md` documents the Tomba example.
3. **Culling sites.** Validate the 13 `a1_sites` and the auto imms by
   playtesting; cut what does not help. The explicit 320×240 scan finding 0
   auto_screen_x functions is suspicious; the game may use a different reject
   shape or a different viewport. Overlay culling in `COM/FDAT.T` is not
   scanned and may need its own sites.
4. **HUD/text.** `auto_ui_anchor` (`in_place` vs `edges`), `auto_ui_size`,
   `hud_sprt_squash`. Title/menus are 4:3 by policy; if 16:9 menus are wanted,
   test `full_2d = true` or `PSX_WS_FORCE_2D=1`. The 512-wide title may remain
   4:3 regardless.
5. **Overlays.** The combat renderer may live in `COM/FDAT.T`; the boot-EXE
   scan does not cover it. Check overlay culling once the mission is reached.
6. **21:9.** After 16:9 is accepted, evaluate the background/far-backdrop and
   cull limits; the framework's `WIDESCREEN.md` documents the 16:9 cap.
7. **Renderer matrix.** Squash works on OpenGL; native-wide is software-only.
   `screenshot_hires` fails in headless with `24bpp scanout (unsupported)`; use
   a windowed session for visual verification.

## Resume the work

```sh
git switch feat/widescreen
./bootstrap-widescreen.sh --disc "/path/to/Armored Core (USA).cue"
PSX_WS_ASPECT=16:9 ./run-widescreen.sh
# or
PSX_WS_ASPECT=21:9 ./run-widescreen.sh
```

Debug readout while the game runs (from `build-widescreen/`):

```sh
python3 ../psxrecomp/tools/debug_client.py --port 4370 gpu
```

`gpu` maps to `gpu_state`; inspect `ws.mode`, `configured`, `active`,
`squash`, `x_margin`, `game_mode`, `present_native_43`, `auto_ui`.

Re-run the static scan:

```sh
python3 psxrecomp/psxrecomp_cli.py analyze \
  --config game.toml --project-root . \
  --scan-widescreen --out analysis/widescreen
```

The raw scanner output (`analysis/widescreen/`) is gitignored. The candidate
TOML is reproduced in `config/widescreen.toml`.

## Legal

The profile uses the user's own Armored Core (USA) disc; no game data, BIOS,
disc image or generated C is distributed. The widescreen plugin and scripts are
MIT. The generated `generated-widescreen/` and `build-widescreen/` are
gitignored and must not be redistributed.

Framework reference:
[`psxrecomp/docs/WIDESCREEN.md`](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/WIDESCREEN.md).
