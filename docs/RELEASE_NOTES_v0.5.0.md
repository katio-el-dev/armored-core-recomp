**English** | [Español](es/RELEASE_NOTES_v0.5.0.md)

# v0.5.0 — native AOT overlays from the disc

Source-only release. **No game data is included.** You need your own Armored
Core (USA) dump (SCUS-94182). The AOT overlay build requires the disc patched
with the third-party **True Analogs** patch and a True Analogs-based profile
(`trueanalogs`, `ac6-controls` or `kbm-controls`).

## Added

- **AOT native overlays (FDAT)**: `tools/build_fdat_static.py` compiles the
  FDAT members the game loads into native shards at build time, from the
  player's own disc. `aot/re/true-analogs.slots.json` is the RE table (62
  non-empty members, 50 with a confirmed load address; 12 unmapped).
- `PSX_AOT_STATIC` in `CMakeLists.txt` and the True Analogs/KBM bootstraps;
  the runtime links the static dispatcher only when the flag is ON. The stock
  profile is unchanged and stays interpreted.
- Runtime capture merge: the runtime stores executed overlay pages in
  `overlay_captures.json` (schema v3); `--runtime-captures` folds them into the
  static build. Captures are local, gitignored and never redistributed.
- The build now indexes **94 variants** (50 FDAT + 44 runtime images) from
  the merged capture history; 99 static C files, 78 MB binary.
- New AOT documentation: `docs/AOT_OVERLAYS.md` and `docs/es/AOT_OVERLAYS.md`
  (§7.9).

## Verified

- Whole session (boot, title, garage, save load, mission `Eliminate
  Squatters`, ranking):
  - **99.962 % native**, 0.0375 % interpreted;
  - **4,555 interpreted overlay hits** (was 1.12 M);
  - **31,262 registered static entries**;
  - 0 `interp_unsupported`, 0 `break_guest_vector`.
- 10 s active-mission window: **97.26 % static of guest CPU**.
- The save-menu loop `0x80068848` is now static (14.9 M hits in the window).
- The 12 unmapped FDAT members did not appear among the hot interpreted
  addresses of the session; the residual is almost entirely BIOS/kernel and
  EXE text plus a few low-count overlay variants.

## Not verified / limits

- The 12 unmapped FDAT members (2 data, 10 code) remain out of the static
  build; they were not observed in this disc's tested paths. They are
  documented, not a blocker.
- The `0x801C4B40` window is runtime-derived; the static dispatcher's CRC guard
  falls back to the interpreter when the live bytes do not match. A wrong
  variant cannot corrupt execution.
- The AOT path is validated on Armored Core (USA) with True Analogs; it does
  not change other titles or the stock profile.
- No frame-parity claim; the KBM profile remains experimental.

## Install / reproduce

```sh
./bootstrap-kbm-controls.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

The bootstrap builds the static overlays automatically. To rebuild with the
merged capture history:

```sh
python3 tools/build_fdat_static.py build \
  --disc "disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --runtime-captures .cache/aot-static/runtime-captures-merged.json \
  --jobs 6
```

The merged store is built from the gitignored `build-*/overlay_captures.json`
and `build-*/overlay_captures.json.d/*.json` snapshots. Copy it to
`build-kbm-controls/overlay_captures.json` before a bootstrap rebuild if you
want the bootstrap to use it.

## Legal

Unofficial fan project, not affiliated with FromSoftware or Sony. No game
code, assets, audio, textures, BIOS or disc images are distributed. The True
Analogs PPF and the patched disc/EXE are not distributed. The AOT captures and
generated shards are derived from your own disc; do not redistribute them.

## Links

- [AOT native overlays](AOT_OVERLAYS.md)
- [Keyboard and mouse controls](KBM_CONTROLS.md)
- [True Analogs (optional)](TRUE_ANALOGS.md)
- [Legal and licenses](LEGAL.md)
