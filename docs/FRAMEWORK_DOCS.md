**English** | [Español](es/FRAMEWORK_DOCS.md)

# Framework documentation

`psxrecomp` and `recomp-ui` are submodules. A relative link such as
`psxrecomp/docs/...` returns 404 on GitHub because the submodule content is
not in the parent tree. Use the pinned URLs below.

- psxrecomp: `36c2e27e335c8b946ed1d73fcd5ab585305ccd8b`
- recomp-ui: `5c4af8d103678a9a21ed56abc5351fed6353cfd8`

## psxrecomp

- [Building](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/BUILDING.md)
- [Execution model](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/EXECUTION_MODEL.md)
- [BIOS selection](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/BIOS_SELECTION.md)
- [Controller mode](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/CONTROLLER_MODE.md)
- [Player settings](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/PLAYER_SETTINGS.md)
- [Config schema](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/config_schema.md)
- [Original disc policy](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/ORIGINAL_DISC_POLICY.md)
- [Launch disc path](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/LAUNCH_DISC_PATH.md)
- [Local codegen SDK](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/LOCAL_CODEGEN_SDK.md)
- [Run report: start](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/RUN_REPORT_START.md)
- [Run report: interpreter detail](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/RUN_REPORT_INTERP_DETAIL.md)
- [SDL backends](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/SDL_BACKENDS.md)
- [Widescreen](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/WIDESCREEN.md)

## recomp-ui

- [Controller mode](https://github.com/RetroPortingToolKit/recomp-ui/blob/5c4af8d103678a9a21ed56abc5351fed6353cfd8/docs/PSX_CONTROLLER_MODE.md)
- [Card manager](https://github.com/RetroPortingToolKit/recomp-ui/blob/5c4af8d103678a9a21ed56abc5351fed6353cfd8/docs/card-manager.md)
- [Host card paths](https://github.com/RetroPortingToolKit/recomp-ui/blob/5c4af8d103678a9a21ed56abc5351fed6353cfd8/docs/HOST_CARD_PATHS.md)

## Do not follow as this project's flow

- `GETTING_STARTED.md` (Windows and retired scaffolding scripts).
- `GAME_PROJECT_SETUP.md` (instructions for `setup_project.sh`, which no
  longer exists in this framework revision).
- `RELEASING_A_TITLE.md` and `ci/BUNDLED_RELEASES.md` (they package generated
  game code; this project is source-only).
