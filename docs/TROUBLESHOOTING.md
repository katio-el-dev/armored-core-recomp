**English** | [Español](es/TROUBLESHOOTING.md)

# Troubleshooting

Before asking, collect:

- exact command and phase (`bootstrap`, `generate`, `build`, `run`),
- exact error and exit code,
- commit (`git rev-parse HEAD`) and submodules
  (`git submodule status --recursive`),
- OS, CPU, GPU and driver,
- `build/psx_last_run_report.json` **reviewed** for personal paths.

Do not attach the disc, BIOS, saves, `generated/`, `build/` or
`psx_crash.txt` to an issue. See the bug report template.

## Bootstrap and build

| Symptom | Cause / fix |
|---|---|
| `error: no disc given` | pass `--disc "<your dump>"` |
| `error: disc not found` | check the path; quote spaces/parentheses |
| `error: boot EXE SHA1 mismatch` | wrong region/revision; only USA SCUS-94182 |
| `error: prepare_disc failed` | read the lines above; corrupted dump or no disk space |
| `disc digests not in prepare_disc.known_*` | wrong dump or cooked CHD; run `verify-disc` |
| `PSXRecomp runtime is missing` | submodules not initialized: `git submodule update --init --recursive` |
| `Game C is missing (generated/)` | do not run CMake directly; run `./bootstrap.sh` |
| compiler killed / OOM | lower `--jobs` (2–3) |
| `error: --jobs must be a positive integer` | use `--jobs 4`, not `--jobs four` |
| build fails on SDL/OpenGL | install `libgl1-mesa-dev`; try `--renderer software` at runtime |
| first build needs network | toolchain/SDL3 download; connect or pre-install them |

Exit codes: 0 OK, 1 runtime/generation/build, 2 usage, 3 disc verification.

## Disc

- **Hash mismatch**: wrong region, damaged dump, CUE pointing to the wrong
  BIN, cooked CHD, or comparing the `.chd` container hash with the track
  hash. See [DISCS.md](DISCS.md).
- **ISO**: accepted but normalized; ECC zeroed and audio lost. Use CHD or
  CUE+BIN.
- **Paths**: quote the whole path; do not rename BINs inside a CUE.

## Runtime

| Symptom | Fix |
|---|---|
| `error: runtime not built` | run `./bootstrap.sh` (or compile) |
| `error: disc not found` | rerun bootstrap or pass `--disc` |
| window does not open | `./run.sh --renderer software`; check GPU/driver |
| no sound | check the host mixer; audio is part of the framework |
| controls wrong | edit `build/keybinds.ini` and restart |
| saves missing | look in `build/saves/`; do not mix profiles |

## Safe cleanup

- `./bootstrap.sh --disc "..." --clean` removes `build/` only.
- Delete `generated/` to force a clean regeneration; it is reproducible from
  your dump.
- Do not delete `disc/` if you want to avoid re-staging the image.
- Back up `build/saves/` before deleting `build/`.

## Update

```sh
git pull
git submodule update --init --recursive
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
```

If the update changed submodule pins, the regeneration and rebuild are
expected. See [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md) for known limitations.
