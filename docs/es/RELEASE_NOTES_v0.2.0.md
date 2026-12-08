[English](../RELEASE_NOTES_v0.2.0.md) | **Español**

# v0.2.0 — build opcional True Analogs

Release **solo de código fuente**. **No se incluye ningún dato del juego.**
Necesita su propio volcado de Armored Core (USA) (SCUS-94182).

## Añadido

- Build opcional **True Analogs** basado en el parche PPF de VanLaser, de
  terceros. El parche y el disco/EXE parcheados no se incluyen; usted aporta
  el cue parcheado y el proyecto genera/compila en directorios separados.
- `bootstrap-true-analogs.sh`, `run-true-analogs.sh`,
  `config/true-analogs.toml`.
- Documentación True Analogs bilingüe (inglés/español).
- Parametrización de CMake (`PSX_GAME_C_DIR`, `PSX_STAGED_GAME_CONFIG`) para
  que los builds stock y True Analogs no se mezclen.
- El build stock y su documentación no cambian.

## Verificado

- Stock: arranque, OpenBIOS (LLE), splash, intro, demo y pantalla de título;
  un clon limpio compila y arranca.
- True Analogs: el C generado es byte a byte idéntico al árbol de referencia
  (44/44 archivos); el EXE parcheado extraído coincide con VanLaser v1.53; el
  build público arranca headless con OpenBIOS y reporta pad analógico.
- El build stock se re-verificó tras la parametrización de CMake.

## Aún no verificado

- Paridad determinista de frames contra un emulador de referencia.
- Gameplay completo, partidas entre sesiones, sesiones largas.
- Movimiento/strafe de True Analogs (la cámara se confirmó en la prueba
  original).
- Mandos en este corte público; `ENHANCED`; Windows, macOS, WSL y Steam Deck.

## Instalación (stock)

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
./run.sh
```

## Instalación (True Analogs)

1. Obtenga el PPF True Analogs para SCUS-94182 de su autor.
2. Aplíquelo a una **copia** de su propio Track 01; conserve el original
   intacto.
3. Compile y ejecute:

```sh
./bootstrap-true-analogs.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

Requiere mando. Véase `docs/es/TRUE_ANALOGS.md`.

## Legal

Proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. El
parche True Analogs es de terceros y no lo distribuye este proyecto. No
redistribuya `generated/`, `generated-trueanalogs/` ni builds.
