**English** | [Español](es/LEGAL.md)

# Legal and licenses

This is an unofficial fan project. It is not affiliated with, endorsed by or
sponsored by FromSoftware, Inc. or Sony Interactive Entertainment.

## What is not distributed

- Game code, generated code, assets, audio, textures, fonts and movies.
- Disc images (`.chd`, `.cue`, `.bin`, `.iso`) and BIOS dumps.
- Save files and captured game state.

`generated/` is produced locally by `bootstrap.sh` from the user's own disc
and is gitignored. It is a derivative of that disc; do not redistribute it.

## Licenses

| Component | License |
|---|---|
| This repository's glue (scripts, configs, docs) | MIT, see `LICENSE` |
| [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) (submodule) | PolyForm Noncommercial 1.0.0, see `psxrecomp/LICENSE` |
| [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) (submodule) | MIT, see `recomp-ui/LICENSE` |
| OpenBIOS (staged by the framework) | MIT, PCSX-Redux authors; see `psxrecomp/bios/OpenBIOS.LICENSE` |

The framework is noncommercial. Do not monetize a distribution that includes
it without reviewing its license.

## Trademarks

"Armored Core" and related marks are trademarks of FromSoftware, Inc.
"PlayStation" and "PSX" are trademarks of Sony Interactive Entertainment.
The project name is descriptive; no logo, box art or game art is used.

## What you can share

- Your own configuration and scripts.
- Redacted logs and screenshots that do not contain game assets.
- Steps to reproduce a bug.
- The repository URL, so others can build from their own dumps.

## What you must not share

- Discs, BIOS, saves, `generated/`, `build/` or `psx_crash.txt`.
- Links to ROM/BIOS download sites.
- Modified builds that embed game code or assets.

## No warranty

The software is provided "as is", without warranty of any kind. See `LICENSE`.

This document is not legal advice. If the project grows, consult an IP lawyer.
