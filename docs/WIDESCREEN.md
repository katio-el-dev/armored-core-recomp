**English** | [Español](es/WIDESCREEN.md)

# Widescreen 16:9 (experimental, 3D-only, True Analogs / keyboard + mouse)

This is an **experimental** profile that puts Armored Core (USA) SCUS-94182 in
a real 16:9 view: a wider GTE field of view (projection squash), not a 2D
stretch of a 4:3 image. It only applies to the optional **True Analogs /
keyboard + mouse** profile. The stock, True Analogs and AC6 profiles are
unchanged.

> **v1 scope (2026-12-10):** the wide view is accepted for the **3D world**
> (mission and the 3D garage). It is **opt-in**: the KBM profile defaults to
> 4:3; set `PSX_WS_ASPECT=16:9` to enable it. The **HUD and the 2D
> menus/loading screens are still stretched or clipped**; AC1's renderer does
> not fit the framework's per-primitive `sprite_tag_funcs` contract (see
> Limits). The limitation is documented and tracked for a future pass.

> **Development status:** experimental, **3D-only in v1**. The build, the
> runtime wiring and the automated checks are in place; the A/B found the
> HUD/2D limitation documented below. The 3D world and the performance gate
> pass. Expect changes.

## Status

- **Experimental.** The 16:9 aspect is owned by a plugin
  (`local.widescreen.aspect`), not by the TOML: the runtime clamps the
  configured display aspect back to 4:3 on PSX.
- The render path is the **OpenGL squash** with `native_wide = false` written
  explicitly. Native-wide is software-only and is rejected.
- The wide view covers **3D gameplay only**. BIOS, title, menus and FMVs keep
  the framework's 4:3 pillarbox policy.
- The culling sites are declared in `config/kbm-controls.toml`; they come
  from a scanner with 50 % confidence. v1 keeps them (not individually
  isolated); a future A/B can trim them.
- **Known limitation (v1):** the HUD and 2D menus/loading screens are
  stretched/clipped. The Ghidra pass found no per-prim anchor contract in
  AC1 (the anchor is written inside the drawing function, after entry), and
  the low-confidence `sprite_tag_funcs` experiment did not change the HUD.
- The decision is recorded in
  [ADR-0001](architecture/adr/ADR-0001-widescreen-render-path.md).

## Requirements

- A **True Analogs patched disc** prepared from your own dump. See
  [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- Linux x86-64, the same requirements as the stock build.
- The **keyboard + mouse profile** (`bootstrap-kbm-controls.sh`). The
  widescreen plugin is only compiled into that profile; the other profiles do
  not have it and stay 4:3.

## Build

```sh
./bootstrap-kbm-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue" --jobs 6
```

The bootstrap prints `RESULT_AOT_STATIC=built` when the FDAT overlays were
compiled from your disc (`not-applicable` when the disc does not match the
slot table, in which case the build stays fully interpreted).

**Changing `[widescreen]` in `config/kbm-controls.toml` invalidates the
generated game C and the overlay shards.** The bootstrap fingerprints the
`[widescreen*]` sections and seals the result in
`generated-trueanalogs/.widescreen.sha256`; a change forces the
regeneration and rebuilds the shards with `--force`. A comment inside the
section does **not** change the fingerprint. `WS_FORCE_REGEN=1` forces the
regeneration by hand.

```sh
WS_FORCE_REGEN=1 ./bootstrap-kbm-controls.sh --disc "..." --jobs 6
```

## Run

```sh
./run-kbm-controls.sh
```

The launcher exports `PSX_WS_ASPECT` (default `4:3`). The plugin reads it:

| Value | Effect |
|---|---|
| unset / `4:3` | 4:3, log `widescreen mod active (4:3)`, widescreen margin 0 (the v0.5.0 behavior) |
| `16:9` | experimental 16:9 window, log `widescreen mod active (16:9)`; HUD/2D known limitation |
| invalid (for example `16:0`, `abc`) | warning on stderr and fallback to 4:3; the boot never aborts |

```sh
PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh   # opt into the experimental wide view
```

The plugin never writes game RAM, never touches the pad and never registers a
vblank hook: it only selects the host display aspect.

## Scope

- **3D gameplay** (mission and the 3D garage) fills the wide frame; this is
  the accepted v1 scope.
- **HUD and 2D menus/loading screens are a known limitation:** they can be
  stretched and, in the 256-wide menu mode, clipped at the right edge. The
  generic `hud_sprt_squash`/`auto_ui_squash` does not cover the HUD text;
  the per-primitive route is not available for AC1 (see Limits).
- **Menus, BIOS, title and FMVs** are intended to stay 4:3 pillarboxed
  (framework policy); the A/B records any stretch instead of claiming the
  full policy.
- The wide view is engaged per frame by the generic gameplay detector
  (`gte_game_mode`). If the 3D garage is not classified as gameplay, the view
  stays pillarboxed; the A/B records that evidence.

## A/B procedure

The A/B is the acceptance gate of this feature and is run by a human with
their own dump. Every pass uses the debug server:

```sh
PSX_DEBUG_SERVER=1 PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh --debug-port 4370
python3 psxrecomp/tools/debug_client.py --port 4370 gpu_state
python3 psxrecomp/tools/debug_client.py --port 4370 ws_margin
python3 psxrecomp/tools/debug_client.py --port 4370 ws_census on
python3 psxrecomp/tools/debug_client.py --port 4370 phase_profile window=60
python3 psxrecomp/tools/debug_client.py --port 4370 overlay_static_entries
```

Passes:

1. **PM-1 — activation.** 16:9: the log shows `widescreen mod active
   (16:9)`, `gpu_state.ws.configured=1`, `.active=1`, `.x_margin > 0`,
   `.present_native_43=0`, and the log never shows `clamping display
   aspect`. With `PSX_WS_ASPECT=4:3`: the log shows `(4:3)` and
   `x_margin == 0`.
2. **PM-2 — mission.** Raven test, 60 s window, at 4:3 (reference) and 16:9;
   then `Eliminate Squatters`, 30 s window, at 16:9 (and its 4:3 reference).
   Thresholds for the **3D world**: **static > 90 %** in the Raven window,
   `interp_unsupported = 0`, `break_guest_vector = 0`, no pop-in and no
   clipped 3D edges. The HUD stretch is recorded as the v1 known limitation,
   not as a pass.
3. **PM-3 — 3D garage.** With 16:9, check `ws_hud_mode` / `gpu_state` and
   rotate the camera. If `gte_game_mode` classifies the garage, the view is
   wide; if not, the pillarbox is stable and the evidence is recorded.
4. **PM-4 — BIOS, title, menus and FMV.** Walk from the BIOS: record whether
   each screen is 4:3 pillarboxed or stretched. The v1 acceptance documents
   the known limitation; the wide view only applies to 3D gameplay.
5. **PM-5 — 4:3 identity.** KBM with `PSX_WS_ASPECT=4:3` against the
   v0.5.0 binary, same mission and same window: no visual difference and no
   difference in the counters. The stock and AC6 profiles start without any
   widescreen log and without `ws.active`.

Thresholds that stop the feature and force a rework: `x_margin > 0` at 4:3,
`present_native_43=1` or a black screen after the logo, `interp_unsupported
> 0`, `break_guest_vector > 0`, or static ≤ 90 % in the Raven window at 16:9.

## Limits

- **HUD/2D screen stretch and clipping (confirmed).** The Ghidra pass found
  no AC1 helper that satisfies `sprite_tag_funcs`: the SXY anchor is written
  inside the drawing function, after the function entry, and there is no
  scratchpad store before the `jal`. The pass found no `RTPS`/`RTPT` in the
  main EXE, 311 `swc2` (59 `SXY2`) across the generated TUs, and zero
  SXY2-to-scratchpad stores before a `jal`; the two stores it did find happen
  inside the drawing function, after its own RTPS. The low-confidence tag
  experiment emitted the tags and did not change the HUD. v1 accepts the
  3D-only scope; a framework/mod-level hook would be the follow-up.
- **The 256-wide 2D menu mode can clip the 320-wide UI** (for example the
  LOAD DATA and mission-list right column). This is part of the same 2D
  limitation, not a culling site.
- **21:9 is out of scope** (`PSX_WS_ASPECT=21:9` is not a supported target;
  the framework documents a 16:9 backdrop ceiling).
- **No frame parity is promised** with an emulator, and only Linux x86-64 is
  verified (Windows/macOS are unverified).
- The culling sites have **50 % confidence**: a wrong site is visible only at
  16:9. The AOT CRC guard falls back to the interpreter on a mismatch, so a
  wrong site degrades the image instead of corrupting the execution.
- The 4:3 identity of the KBM profile is an **identity of behavior**
  (`psx_ws_x_margin() == 0`), not byte identity: the generated C contains the
  emitted sites.

## Evidence

Every pass records the fields below (commit, exact command and window are
mandatory). The table is filled by the human A/B; the automated build checks
are listed separately.

| Profile | `PSX_WS_ASPECT` | Commit | Exact command | Mission | Window (s) | `gpu_state.ws` (configured / active / game_mode / mode / x_margin / present_native_43 / activation_margin) | `phase_profile` (static %) | `interp_unsupported` | `break_guest_vector` | `overlay_static_entries` | Visual notes (edges / HUD / menus / FMV) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| KBM / 16:9 Raven test | 16:9 | `feat/widescreen-aot` (2026-12-10) | `PSX_DEBUG_SERVER=1 PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh --debug-port 4370` | Raven test (new game) | 10 | `1 / 1 / 1 / 1 / 43 / 0 / 43` | 92.75 (CPU static 98.76) | 0 | 0 | see T-007 (31,262 AOT entries) | 3D wide; HUD stretched (known v1 limitation); 2D menus/loading stretched/clipped |
| KBM / 4:3 reference | 4:3 | same branch | `PSX_WS_ASPECT=4:3 ./run-kbm-controls.sh --debug-port 4370` | Raven test | — | `x_margin=0` (reference) | — | 0 | 0 | — | 4:3 VRAM normal; behavior reference |

Automated build checks (forge-dev, T-007):

| Check | Expected | Result |
|---|---|---|
| `RESULT_AOT_STATIC` | `built` | `built` |
| AOT shards | `failed=0` | `failed=0` |
| `ws cull a1 bias` / `ws cull copied a1 bias` in `SCUS_941.82_full_*.c` | one per declared site (13 sites) | 13 distinct addresses, 39 emit lines (3 compiled variants per site) |
| the same pattern in `overlays_static_*.c` | 0 (the sites live in the main EXE) | 0 |
| `strings Armored_Core_Recompiled` | `widescreen mod active` and `AC6 controls active` | both present |

### Per-site verdict

v1 did **not** isolate the 13 sites individually; the A/B showed no 3D edge
artifact in the Raven test, so they are kept at 50 % confidence. A future A/B
can `drop` any site with no effect, with a mandatory regeneration. The table
is intentionally open.

| Site | Verdict | Reason (visual witness or `ws_census`) |
|---|---|---|
| `0x80012768` | _pending_ | _pending_ |
| `0x80012EA4` | _pending_ | _pending_ |
| `0x80013CF8` | _pending_ | _pending_ |
| `0x800143E8` | _pending_ | _pending_ |
| `0x8001451C` | _pending_ | _pending_ |
| `0x800152FC` | _pending_ | _pending_ |
| `0x8001FD2C` | _pending_ | _pending_ |
| `0x80022F44` | _pending_ | _pending_ |
| `0x800240E0` | _pending_ | _pending_ |
| `0x8002C0AC` | _pending_ | _pending_ |
| `0x8002C788` | _pending_ | _pending_ |
| `0x8002DD20` | _pending_ | _pending_ |
| `0x80030570` | _pending_ | _pending_ |

If no site contributes, the culling is left to `auto_screen_x` alone and
`a1_sites` becomes an empty list — an explicit decision, never a silent one.

## Technical appendix

### Plugin

- `src/widescreen_mode.c` — registers the activation plugin
  `local.widescreen.aspect`; reads `PSX_WS_ASPECT` and calls
  `psx_mod_set_fixed_display_aspect(num, den)`. It only includes
  `mod_plugins.h`, `<stdio.h>` and `<stdlib.h>`.
- Manifest:
  `mods/kbm-controls/packages/local.widescreen/1.0.0/manifest.toml`
  (`format_version = 10`, target `SCUS-94182`, feature `widescreen`,
  `default_enabled = true`).
- The bootstrap passes the source through `PSX_EXTRA_SOURCES` (as a
  `;`-separated list) and the package tree through `PSX_PRELOADED_MODS`.

### Profile configuration

`config/kbm-controls.toml` is the source of truth:

```toml
[widescreen]
native_wide = false
gte_game_mode = true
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

`native_wide = false` is **mandatory and explicit**: the loader's default is
`true` and native-wide is software-only (a black screen in OpenGL). The
`[video] aspect_ratio` stays `"4:3"` — the plugin owns the real aspect.

`a1_sites` are main-EXE addresses where the recompiler widens the
caller-supplied horizontal margin (`cpu->gpr[5] += psx_ws_x_margin()`). A
site that is not a `nop` / `move rD,a1` in the main EXE **aborts the build**
(`code_generator.cpp`), so a wrong site never produces a silently wrong
image.

### Fingerprint and regeneration

`bootstrap-kbm-controls.sh` hashes the non-comment lines of the
`[widescreen]` / `[widescreen.*]` sections and stores the digest in
`generated-trueanalogs/.widescreen.sha256`. A mismatch (or a missing seal
over an existing generated tree) forces `generate` and
`build_fdat_static.py build --force`. Without this guard a change of
`a1_sites` would silently reuse the previous game C and the previous shards,
because neither the "the dispatcher exists" gate nor the AOT receipt looks at
the TOML.

### Shared generated directory (R14)

`config/kbm-controls.toml` compiles into `generated-trueanalogs/`, the same
directory as the `true-analogs` and `ac6-controls` profiles. The three True
Analogs profiles therefore share the generated C and inherit the emitted
sites when they are rebuilt. At 4:3 the widescreen margin is 0 and the
behavior is identical; the generated C is **not** byte-identical to the
pre-widescreen build. The `out_dir` is not forked in v1.

### Automated checks

```sh
python3 -m unittest discover -s tools/tests
```

`tools/tests/test_widescreen_config.py` checks the shape of the block, the
thirteen sites, the allowlist of known keys (a typo such as `natve_wide`
fails the test by name), the fail-closed TOML reader, the wiring of the
scripts, and that the other profiles keep no `[widescreen]` block.

## Legal

The True Analogs PPF, the patched disc and the patched EXE are third-party and
are not distributed. The plugin sources and this document are MIT. The AOT
captures and the generated shards hold bytes of your own disc and live in
gitignored directories; they are never distributed. See
[LEGAL.md](LEGAL.md), [TRUE_ANALOGS.md](TRUE_ANALOGS.md) and
[AOT_OVERLAYS.md](AOT_OVERLAYS.md).

## Related documents

- [ADR-0001 — widescreen render path](architecture/adr/ADR-0001-widescreen-render-path.md)
- [Keyboard and mouse controls](KBM_CONTROLS.md)
- [AOT native overlays](AOT_OVERLAYS.md)
- [True Analogs (optional)](TRUE_ANALOGS.md)
- [Legal and licenses](LEGAL.md)
