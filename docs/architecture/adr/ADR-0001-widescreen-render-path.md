---
id: ADR-0001
title: "Widescreen render path for Armored Core (USA): OpenGL squash with a mod-owned fixed aspect"
status: Accepted
date: 2026-12-10
deciders:
  - armored-core-recomp maintainers (human review required)
framework: "psxrecomp 36c2e27e (v0.3.2-alpha-3207)"
related:
  - "Feature spec: widescreen-aot (internal FlowForge workspace; FR-002, FR-008)"
  - "docs/WIDESCREEN.md"
---

# ADR-0001 — Widescreen render path: OpenGL squash with a mod-owned fixed aspect

## Context

Armored Core (USA) (`SCUS-94182`) is a 4:3 title. The project wants a real
16:9 view (a wider GTE field of view, not a 2D stretch of a 4:3 image) on the
optional **True Analogs / keyboard + mouse** profile, without changing the
stock, True Analogs or AC6 profiles.

Four facts constrain the design. All of them come from the pinned framework
revision `psxrecomp` `36c2e27e`.

1. **The display aspect is mod-owned on PSX.** The runtime clamps whatever
   the generic settings hold back to 4:3 and says so in the log:

   ```
   psxrecomp: widescreen is mod-owned on PSX; clamping display aspect 16:9 -> 4:3
   ```

   (`psxrecomp/runtime/src/main.cpp:20842-20848`). Writing
   `[video] aspect_ratio = "16:9"` in `game.toml` therefore does **not** give a
   16:9 window; it only produces that warning. A trusted plugin has to ask for
   the aspect explicitly with `psx_mod_set_fixed_display_aspect()`
   (`psxrecomp/runtime/include/mod_plugins.h:693`).

2. **Two wide paths exist: native-wide and squash.**
   * *native-wide* renders the wider field of view into a wider framebuffer and
     presents it 1:1 (no GTE squash). It is **software-only**: the OpenGL
     backend does not implement the wide draw area, and the branch where it
     was tried (`feat/widescreen`) produced a black screen after the logo.
   * *squash* keeps the native 4:3 raster, squashes the GTE projection
     horizontally and stretches the result to the wide frame. The HUD is not
     corrected by the projection; the framework offers
     `hud_sprt_squash` / `auto_ui_squash`, but they did not cover AC1's HUD
     text (see Consequences).

3. **The loader's default is native-wide.** `ws_native_wide` defaults to
   `true` (`psxrecomp/recompiler/src/config_loader.h:1426`), so a
   `[widescreen]` block that forgets the key selects the broken path. The key
   must always be written explicitly.

4. **The AOT pipeline consumes `[widescreen]` in two places.** The recompiler
   emits the culling helpers into the game C (main EXE and, through
   `compile_overlays.py --static --ws-config`, the overlay shards), and the
   runtime reads the same block at boot for the projection and the HUD. A
   change in the block invalidates the generated C **and** the overlay shards;
   neither the "the dispatcher exists" gate nor the AOT receipt (keyed on the
   sha256 of the captures, which do not depend on the TOML) notices that on
   its own.

Two further constraints come from the title: the mission/garage 3D view is
the only place where a wide view makes sense (BIOS, title, menus and FMVs
follow the framework's 4:3 pillarbox policy), and the billboard/character
primitives have no per-primitive correction without a Ghidra pass
(`sprite_tag_funcs` / `sprite_anchor_addr`), which is out of scope for v1.

## Decision

1. **The render path is the OpenGL squash**, with `native_wide = false`
   written **explicitly** in `config/kbm-controls.toml`. The key is never left
   to the loader default.
2. **The aspect is owned by a plugin, not by the TOML.** The profile ships
   `src/widescreen_mode.c`, which registers the activation plugin
   `local.widescreen.aspect` and calls `psx_mod_set_fixed_display_aspect()`
   with the aspect read from `PSX_WS_ASPECT` (`"W:H"`, default `4:3`; set
   `16:9` to opt into the experimental wide view). `[video] aspect_ratio`
   stays `"4:3"` — it only sizes the launcher default.
3. **The plugin never touches the guest**: no RAM writes, no pad transform,
   no vblank hook. It selects the host aspect and logs it. An invalid
   `PSX_WS_ASPECT` degrades to 4:3 with a warning; it never aborts the boot.
4. **The wide view is limited to 3D gameplay.** `gte_game_mode = true` is the
   generic gameplay detector. The HUD and the 2D menus/loading screens are
   **not corrected in v1** and are documented as a known limitation; a
   future framework/mod-level hook would be needed. Menus, BIOS, title and
   FMVs are intended to stay 4:3 pillarboxed (`full_2d` is not used).
5. **The culling sites are declared in the profile TOML**
   (`[widescreen.cull] a1_sites`), never patched into the generated C. A site
   that is not a `nop`/`move rD,a1` in the main EXE aborts the build
   (`psxrecomp/recompiler/src/code_generator.cpp:1894-1918`).
6. **A fingerprint of the `[widescreen*]` sections forces regeneration.**
   `bootstrap-kbm-controls.sh` hashes the non-comment lines of those sections
   and seals the result in `generated-trueanalogs/.widescreen.sha256`. A
   change in the fingerprint (or a missing seal over an existing generated
   tree) forces `generate` **and** `build_fdat_static.py build --force`. This
   closes the silent-reuse hole described in point 4 of the Context.
7. **The profile keeps sharing `generated-trueanalogs/`** with the
   `true-analogs` and `ac6-controls` profiles (R14). At 4:3 the widescreen
   margin is 0, so the runtime behaviour is identical; the generated C is
   **not** byte-identical to the pre-widescreen build. The `out_dir` is not
   forked in v1.

## Consequences

* **Known limitation (v1):** the HUD and the 2D menus/loading screens are
  stretched and, in the 256-wide menu mode, clipped. The Ghidra pass found no
  AC1 per-primitive anchor contract, and the low-confidence
  `sprite_tag_funcs` experiment did not change the HUD. The accepted v1
  scope is the 3D world; a framework/mod-level hook is the follow-up.
* The thirteen `a1_sites` come from a scanner with **50 % confidence**. A
  wrongly declared site would add the widescreen margin to a register that
  was not a margin, which is visible only at 16:9. The AOT CRC guard falls
  back to the interpreter on a mismatch, so a wrong site degrades the image
  instead of corrupting the execution. The sites are re-evaluated by the A/B
  and, if a site does not contribute, it is removed from the TOML together
  with a mandatory regeneration.
* Menus, BIOS, title and FMVs stay 4:3 pillarboxed. This is deliberate: wide
  menus are out of scope.
* Billboards and characters are **not** corrected per primitive in v1. The
  Ghidra pass (`sprite_tag_funcs` / `sprite_anchor_addr`) was executed; AC1
  writes the SXY anchor inside the drawing function, after the entry, and
  there is no scratchpad store before the `jal`, so the framework contract
  does not fit. The low-confidence tag experiment did not change the HUD.
  Evidence: the 2026-12-10 Ghidra pass; the public summary is in
  `docs/WIDESCREEN.md` (Limits).
* 21:9 is out of scope; the framework documents a 16:9 ceiling for the
  backdrops.
* The `true-analogs` and `ac6-controls` profiles inherit the emitted sites
  when they are rebuilt against the same `generated-trueanalogs/` directory
  (R14). At 4:3 this is an identity, but their generated C is not
  byte-identical to the previous release.
* The `a1_sites` contract is enforced by the build: an invalid site aborts
  the regeneration instead of producing a silently wrong image.

## Alternatives rejected

| Alternative | Why it was rejected | Evidence |
|---|---|---|
| Activate 16:9 with `[video] aspect_ratio = "16:9"` | The runtime clamps the display aspect back to 4:3; the TOML only sizes the launcher default. | `psxrecomp/runtime/src/main.cpp:20842-20848` (clamp log), `psxrecomp/runtime/src/main.cpp:2211` (`g_video_aspect_*` is only the *configured* aspect) |
| Native-wide (`native_wide = true`) | Software-only path; on the OpenGL backend it produced a black screen after the logo and it does not correct the HUD. The loader default (`true`) is the trap this ADR closes by writing `native_wide = false` explicitly. | `psxrecomp/recompiler/src/config_loader.h:1426` (default `true`), `psxrecomp/runtime/src/main.cpp:2215` (mode 2 = native-wide), observed in the `feat/widescreen` branch |
| Wide menus (`full_2d`) | Contradicts the accepted scope: menus, BIOS, title and FMVs keep the framework's 4:3 pillarbox policy. Wide menus are a separate decision. | `psxrecomp/docs/WIDESCREEN.md` (BIOS/FMV/menus keep 4:3), decision B3 of the feature spec |
| 21:9 (`PSX_WS_ASPECT=21:9`) | Out of scope; the framework documents a 16:9 backdrop ceiling and the acceptance criteria are written for 16:9. | feature spec O8, `psxrecomp/docs/WIDESCREEN.md` |
| Forking `out_dir` for the widescreen profile | The three True Analogs profiles would stop sharing the generated C; the cost is duplicated builds and drift, with no benefit while the profile stays experimental. | feature spec R14 / decision P-6 |
| Per-primitive HUD correction via `sprite_tag_funcs` | The Ghidra pass found no AC1 helper that satisfies the framework contract (the anchor is written inside the drawing function, after entry), and the low-confidence tag experiment did not change the HUD. v1 accepts the 3D-only scope; a framework/mod-level hook is the follow-up. | 2026-12-10 Ghidra pass (local report); `docs/WIDESCREEN.md` Limits |

## Status

**Accepted** — 2026-12-10. The decision is validated against `psxrecomp`
`36c2e27e`. The A/B that measures the visual result (PM-1…PM-5) is the
human-run gate of the feature; its evidence is published in
`docs/WIDESCREEN.md`.
