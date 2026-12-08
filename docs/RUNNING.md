**English** | [Español](es/RUNNING.md)

# Running, controls, saves and BIOS

## Launch

```sh
./run.sh
```

`run.sh` starts `build/Armored_Core_Recompiled` from the build directory with
the staged `game.toml`, the saved disc path and `--no-launcher`.

Useful variants:

```sh
./run.sh --disc "/path/to/Armored Core (USA).cue"
./run.sh --build-dir build-lowmem
./run.sh --renderer software
./run.sh --memcard-dir "/path/to/test-saves"
```

`run.sh` passes unknown arguments to the runtime. Use `./bootstrap.sh --help`
for build options; `run.sh` only handles `--disc` and `--build-dir` itself.

## Keyboard defaults

The runtime reads `build/keybinds.ini`. The defaults are:

| PlayStation | Key |
|---|---|
| D-pad | Arrow keys |
| Triangle | A |
| Circle | S |
| Cross | X |
| Square | Z |
| L1 | Q |
| L2 | E |
| R1 | W |
| R2 | R |
| L3 | T |
| R3 | Y |
| Start | Enter |
| Select | Right Shift |

The left stick maps to the D-pad while the controller is digital. Press
**F3** to toggle the Analog button when the game allows it (some titles lock
the mode). Edit `build/keybinds.ini` and restart to rebind.

Gamepads are supported by the framework but were not verified in this cut;
treat keyboard as the tested path.

## Saves

Memory cards and options live in `build/saves/` by default
(`memcard_dir = "saves"` in `game.toml`, resolved from the build directory).
The directory is created on the first save. Back it up with the game closed.

Use an isolated directory for tests:

```sh
./run.sh --memcard-dir "/tmp/opencode/ac-saves"
```

Do not mix saves between `REFERENCE` and `ENHANCED` builds.

## BIOS

OpenBIOS is staged into `build/bios/` automatically and is the default. You
do not need a retail BIOS. The runtime log reports
`bios_backend=LLE (recompiled BIOS)` and `image=OPENBIOS`.

A retail BIOS is optional and never distributed. Advanced users can point to
one with:

```sh
./run.sh --bios "/path/to/SCPH1001.BIN"
```

Only do this if you have a legal dump and a reason; the default is fine.

## Profiles

`REFERENCE` is the default and the profile used for verification. It favors
accuracy.

`ENHANCED` is experimental for this title and was not verified:

```sh
./bootstrap.sh --disc "..." --profile ENHANCED --build-dir build-enhanced
./run.sh --build-dir build-enhanced
```

Use a separate build directory and separate saves.

## Renderer

The default is `opengl`. If the window fails to create or the driver is
problematic:

```sh
./run.sh --renderer software
```

Vulkan is not offered for this build; it compiles as a software stub.

## Headless and debug (diagnostics only)

```sh
./run.sh --headless --debug-port 4370
```

`--headless` and the debug server are for diagnostics, not normal play. Do not
expose the debug port to untrusted networks.

## Performance

There is no performance guarantee. Headless frame counts are not a
replacement for vsync-limited gameplay, and frame parity is still pending.
See [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md).
