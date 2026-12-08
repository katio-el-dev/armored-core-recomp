**English** | [Español](es/GETTING_STARTED.md)

# Getting started

This guide takes you from a clean Linux machine to the title screen using your
own Armored Core (USA) disc dump. No game data is included in the repository.

## 1. Requirements

| Item | Minimum |
|---|---|
| OS | Linux x86-64 (tested). Windows/WSL/macOS not tested in this cut. |
| Python | 3.10+ |
| Git | any recent version with submodule support |
| Disk | ~6 GB free (disc staging + generated C + build) |
| Network | first build only, if the pinned toolchain or SDL3 is missing |
| Disc | your own Armored Core (USA), SCUS-94182: `.chd`, `.cue`+`.bin` or `.iso` |

On Debian/Ubuntu, the base packages are:

```sh
sudo apt install build-essential cmake ninja-build pkg-config libgl1-mesa-dev
```

You do not need to install Clang: if CMake/Ninja/Clang are missing,
`bootstrap.sh` lets `psxrecomp_cli.py` download the pinned `cmake-clang-v1`
pack. SDL3 is fetched automatically when the distro does not provide it.

## 2. Clone with submodules

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
```

Do not use the "Download ZIP" button: it omits submodules. If you cloned
without `--recursive`:

```sh
git submodule update --init --recursive
git submodule status --recursive
```

A line starting with `-` means the submodule is not initialized.

## 3. Verify your dump

```sh
python3 psxrecomp/psxrecomp_cli.py verify-disc \
  --config game.toml \
  --disc "/path/to/Armored Core (USA).chd"
```

The hashes in `game.toml` are for the **decoded data track**, not for the
`.chd` container. A CHD must be a raw CD image, not a cooked 2048-byte image.
See [DISCS.md](DISCS.md) for the full decision tree.

## 4. Generate and build

```sh
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
```

What happens:

1. Submodules are initialized if needed.
2. The dump is verified.
3. The disc is prepared locally in `disc/` (gitignored).
4. `psxrecomp_cli.py generate` writes `generated/` (gitignored).
5. The runtime is compiled into `build/`.
6. The disc path is saved for `run.sh`.

Options:

```sh
./bootstrap.sh --help
./bootstrap.sh --disc "..." --jobs 3
./bootstrap.sh --disc "..." --build-dir build-lowmem --jobs 2
./bootstrap.sh --disc "..." --profile ENHANCED --build-dir build-enhanced
./bootstrap.sh --disc "..." --clean
./bootstrap.sh --disc "..." --skip-build
```

`--jobs` defaults to `min(nproc, 6)`. If the compiler is killed for lack of
RAM, lower it to 2–3. `--clean` removes only `build/`; `generated/` and
`disc/` are kept.

## 5. Run

```sh
./run.sh
```

The script uses the saved disc path, starts the runtime from `build/` and
passes `--no-launcher`. To use another dump or build directory:

```sh
./run.sh --disc "/path/to/Armored Core (USA).cue"
./run.sh --build-dir build-lowmem
```

## 6. What success looks like

- `build/Armored_Core_Recompiled` exists.
- The window opens at 320×240 (upscaled by the renderer).
- After the BIOS/splash, the intro and demo render and the title screen
  appears.
- `build/saves/` is created when the game first writes a memory card.

This is an early bring-up: frame parity and full gameplay are not yet
verified. See [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md).

## 7. Controls and saves

Defaults are in [RUNNING.md](RUNNING.md). In short: arrows move, `X` is Cross,
`Enter` is Start, `F3` toggles Analog when the game allows it. Saves live in
`build/saves/`.

## 8. Updating

```sh
git pull
git submodule update --init --recursive
./bootstrap.sh --disc "/path/to/Armored Core (USA).chd"
```

If the submodule pins changed, `bootstrap.sh` regenerates and rebuilds. If
something is stale, add `--clean`.

## If something fails

See [TROUBLESHOOTING.md](TROUBLESHOOTING.md). Include the exact command, the
phase, the error and the exit code when asking for help. Never attach the
disc, BIOS, saves or `generated/` to an issue.
