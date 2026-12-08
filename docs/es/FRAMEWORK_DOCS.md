[English](../FRAMEWORK_DOCS.md) | **Español**

# Documentación del framework

`psxrecomp` y `recomp-ui` son submódulos. Un enlace relativo como
`psxrecomp/docs/...` devuelve 404 en GitHub porque el contenido del submódulo
no está en el árbol del repo padre. Use las URLs fijadas de abajo.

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

## No seguir como flujo de este proyecto

- `GETTING_STARTED.md` (Windows y scripts de scaffolding retirados).
- `GAME_PROJECT_SETUP.md` (instrucciones para `setup_project.sh`, que ya no
  existe en esta revisión del framework).
- `RELEASING_A_TITLE.md` y `ci/BUNDLED_RELEASES.md` (empaquetan código
  generado del juego; este proyecto es solo código fuente).
