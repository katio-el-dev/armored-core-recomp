[English](../RELEASE_NOTES_v0.3.0.md) | **Español**

# v0.3.0 — perfil opcional de controles estilo AC6

Release **solo de código fuente**. **No se incluye ningún dato del juego.**
Necesita su propio volcado de Armored Core (USA) (SCUS-94182).

## Añadido

- Tercer perfil opcional: **`ac6-controls`**, sobre True Analogs.
- Plugin de gatillos contextual `local.ac6-controls.pad`:
  RT disparo, LT boost, R1 blade, L1 cambio; menús y demo conservan el pad
  stock.
- `bootstrap-ac6-controls.sh`, `run-ac6-controls.sh`,
  `config/ac6-controls.toml`, `src/ac6_controls.c` y el manifest del mod.
- El perfil AC6 reutiliza `generated-trueanalogs/` (mismo EXE parcheado) y
  compila en `build-ac6-controls/`.
- Cache vars de CMake `PSX_PRELOADED_MODS` / `PSX_EXTRA_SOURCES` para aislar
  el plugin; los builds stock y True Analogs no se tocan.
- Documentación bilingüe: `docs/AC6_CONTROLS.md` y
  `docs/es/AC6_CONTROLS.md`.

## Verificado

- Stock: re-verificado con 7 paquetes del framework, 0 game-owned, pad
  digital.
- True Analogs: C generado idéntico 44/44; EXE parcheado coincide con VanLaser
  v1.53; compila y arranca.
- Perfil AC6: 8 paquetes (1 game-owned + 7 framework); el plugin se activa;
  pad analógico; frame 1722, 68,5 % nativo, 0 instrucciones sin soporte,
  0 divergencias de text-guard.
- El mapeo del plugin y la inercia en menús se validaron en la prueba de
  referencia; el build público usa el mismo código de plugin y el mismo C
  generado.

## Aún no verificado

- Paridad determinista de frames, gameplay completo, partidas entre sesiones,
  sesiones largas.
- Re-prueba del mapeo en misión en el build público (activación y arranque sí
  se verificaron; la prueba de referencia validó el mapeo).
- Detección combate en garaje/arena; mandos distintos al de referencia;
  `ENHANCED`; Windows, macOS, WSL y Steam Deck.

## Instalación (stock)

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
./run.sh
```

## Instalación (True Analogs)

```sh
./bootstrap-true-analogs.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

## Instalación (controles AC6)

```sh
./bootstrap-ac6-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-ac6-controls.sh
```

Requiere mando. El parche True Analogs es de terceros y no se distribuye;
prepárelo desde su propio disco.

## Legal

Proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. El PPF
de True Analogs es de terceros y no lo distribuye este proyecto. El plugin de
controles AC6 es MIT. No redistribuya `generated/`, `generated-trueanalogs/` ni
builds.
