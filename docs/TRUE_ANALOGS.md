**English** | [Español](es/TRUE_ANALOGS.md)

# True Analogs (optional)

Optional build based on **VanLaser's third-party True Analogs PPF patch** for
Armored Core (USA), SCUS-94182.

**The patch and the patched disc/EXE are not distributed with this
repository.** Obtain the patch from its author, apply it to a copy of your own
legally dumped Track 01, and keep the original intact.

> **Development status:** this profile and the project are under active
> development, built with AI agents under human review. Expect changes.

## What the patch does

- Player 1 only.
- Left stick: movement and strafe. Right stick: camera and aiming.
- Face buttons are freed from camera control.
- It is a disc/EXE patch, not a runtime option: the patched EXE is recompiled.
- The stock profile requires a DualShock-compatible gamepad. The optional
  `kbm-controls` profile provides keyboard stick directions and mouse look;
  see [KBM_CONTROLS.md](KBM_CONTROLS.md).

## Known limitations

- Player 1 only.
- Recorded replays are broken by the patch.
- Offline only.
- Save compatibility with the stock build is untested.
- Camera control was confirmed in the original test; movement/strafe was not
  independently validated.
- The verified revision is VanLaser v1.53. Other versions may work but are
  unverified.

## Source and credits

The True Analogs PPF is by **VanLaser**. Source repository:
<https://github.com/VanLaser/analog-controls-for-armored-core-ps2>

- Pack: `Armored-Core-PS1-enhancements-VanLaser-v1.53.zip`
- File: `AC1/AC1-USA-SCUS-94182-True-Analogs-Patch-VanLaser.ppf`
- SHA-256: `00cb11f5ea805cf6272c327dbaa0b96268dcd403a869230f9e40fa8509332156`
- Format: PPF3, block check `0x9320`, 5,677 bytes
- The pack also includes USA reprint (SLUS-01323), Japan (SLPS-00900),
  Europe (SCES-00842), inverted-look variants and AC1-PP/MoA patches.

This project does not host or mirror the PPF. Obtain it from the author's
repository and apply it to a copy of your own Track 01. Respect its author's
terms.

## Prepare the patched disc

1. Dump your own Armored Core (USA) Track 01.
2. Obtain the True Analogs PPF for SCUS-94182 from VanLaser's repository
   (see [Source and credits](#source-and-credits)).
3. Apply the PPF to a **copy** of the Track 01. The PPF3 block check is at
   `0x9320`; it must match the original before patching.
4. Keep the patched `.cue` and `.bin` together.

This project does not host or mirror the patch; it is available from the
author's repository. Respect its author's terms.

## Build

```sh
./bootstrap-true-analogs.sh --disc "/path/to/Armored Core (USA) [TrueAnalogs].cue"
```

This creates three separate, gitignored directories:

- `disc/trueanalogs/` — patched working image
- `generated-trueanalogs/` — separate C translation
- `build-trueanalogs/` — separate runtime

The stock `generated/` and `build/` are untouched. The script checks the
extracted patched EXE against the known v1.53 SHA-256 and warns if it differs.

## Run

```sh
./run-true-analogs.sh
```

The launcher may appear so you can map the gamepad. Make sure the selected
disc is the patched `[TrueAnalogs]` cue. The config forces analog mode and
locks it; the patch only affects player 1.

Useful variants:

```sh
./run-true-analogs.sh --disc "/path/to/patched.cue"
./run-true-analogs.sh --build-dir build-trueanalogs
./run-true-analogs.sh --launcher
```

The script accepts the same run flags as the stock script; see
[RUNNING.md](RUNNING.md#run-flags). `-h`/`--help` prints the script usage.

## Do not mix builds

| | Stock | True Analogs |
|---|---|---|
| Build | `./bootstrap.sh` | `./bootstrap-true-analogs.sh` |
| Run | `./run.sh` | `./run-true-analogs.sh` |
| Generated C | `generated/` | `generated-trueanalogs/` |
| Runtime | `build/` | `build-trueanalogs/` |
| Controller | `default_mode = "digital"` | `default_mode = "analog"`, locked |

Do not copy `generated/` between them. Back up saves before testing the
patched build; save compatibility is untested.

## Legal

The PPF patch, the patched disc, the patched EXE, `generated-trueanalogs/` and
`build-trueanalogs/` are not part of this repository and must not be
redistributed. The project only provides scripts and documentation. The patch
is third-party; follow its author's terms.
