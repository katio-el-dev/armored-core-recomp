[English](README.md) | **Español**

# armored-core-recomp

Recompilación no oficial a nivel de código de **Armored Core (USA)**
(SCUS-94182) para PC, construida sobre el framework
[psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp).

**No se incluye ningún dato del juego.** Necesita su propio volcado del disco,
obtenido legalmente. `bootstrap.sh` lo lee localmente, genera la traducción a C
y compila el runtime en su máquina. Nada del juego se sube ni se redistribuye.

## Estado

Bring-up temprano. Verificado en Linux x86-64:

- arranque, OpenBIOS (LLE), splash, intro, demo y pantalla de título;
- el mismo C de `generated/` es reproducible byte a byte desde el mismo volcado;
- un clon limpio desde GitHub compila y arranca con los submódulos fijados.

Aún no verificado: paridad determinista de frames contra un emulador de
referencia, gameplay completo, tarjetas de memoria entre sesiones, sesiones
largas, mandos y el perfil `ENHANCED`. Espere asperezas. Esto no es un port
terminado.

## Desarrollo

Este proyecto se desarrolla con agentes de IA bajo revisión humana y está en
desarrollo activo. Espere cambios en scripts, configs y comportamiento; la
lista verificada de arriba es la superficie estable actual.

## Requisitos

- Linux x86-64 (Windows/WSL/macOS no probados en este corte)
- Python 3.10+, git
- ~6 GB libres (staging del disco + C generado + build)
- Red en la primera compilación (toolchain/SDL3 fijados si faltan)
- Toolchain de C/C++; si faltan CMake/Ninja/Clang, la build descarga un pack
  `cmake-clang-v1` fijado
- Su propio volcado de Armored Core (USA): `.chd`, `.cue` + `.bin` o `.iso`

## Inicio rápido

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
./run.sh
```

La primera ejecución tarda aproximadamente 10–30 minutos según la CPU (unos
5–10 en un 6 núcleos moderno; compila ~1,45 M de líneas de C generado). Las
siguientes omiten la compilación; la verificación del disco y la generación
son incrementales.

Use `./bootstrap.sh --help` para ver las opciones, incluidas `--jobs`,
`--build-dir`, `--profile` y `--clean`.

## Entradas soportadas

| Entrada | Verificación | Notas |
|---|---|---|
| `.chd` (recomendado) | track decodificado y comparado con los digests de Redump | debe ser un CHD de CD raw, no una imagen cocida de 2048 bytes |
| `.cue` + `.bin` | track de datos comparado con los digests de Redump | conserve todos los BIN referenciados por el CUE |
| `.iso` (cocido 2048) | normalizado a MODE2/2352; identidad por SHA-1 del boot EXE | la conversión pone ECC a cero y pierde pistas de audio |
| `.bin` solo | track de datos comparado con los digests de Redump | es preferible un CUE |

Solo se soporta Armored Core (USA), serial **SCUS-94182**. Otras
regiones/revisiones se rechazan. Véase [docs/DISCS.md](docs/DISCS.md).

## Qué hace bootstrap.sh

1. Inicializa los submódulos fijados.
2. Verifica su volcado.
3. Normaliza/prepara la imagen del disco localmente en `disc/` (ignorado).
4. Ejecuta `psxrecomp_cli.py generate` en `generated/` (ignorado).
5. Compila el runtime en `build/`.
6. Guarda la ruta del disco para `run.sh`.

## True Analogs (opcional)

Build opcional basado en el parche PPF True Analogs de VanLaser, de terceros.
El parche y el disco/EXE parcheados no se incluyen; prepare un cue parcheado
desde su propio volcado. La fuente del parche y los detalles del PPF están en
[docs/es/TRUE_ANALOGS.md](docs/es/TRUE_ANALOGS.md#fuente-y-creditos); el
proyecto no lo aloja ni lo espeja.

```sh
./bootstrap-true-analogs.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-true-analogs.sh
```

Usa `generated-trueanalogs/` y `build-trueanalogs/`; el build stock no se toca.
Requiere mando. Véase [docs/es/TRUE_ANALOGS.md](docs/es/TRUE_ANALOGS.md).

Un tercer perfil añade gatillos estilo AC6 sobre True Analogs:

```sh
./bootstrap-ac6-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-ac6-controls.sh
```

Reutiliza `generated-trueanalogs/` y compila en `build-ac6-controls/`. Véase
[docs/es/AC6_CONTROLS.md](docs/es/AC6_CONTROLS.md).

Un cuarto perfil añade teclado y mouse sobre True Analogs y el plugin de
gatillos AC6:

```sh
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

Reutiliza `generated-trueanalogs/` y compila en `build-kbm-controls/`. WASD
mueve, el mouse apunta, LMB dispara, RMB usa el blade, LShift hace boost, R
cambia de arma y Espacio hace doble boost y mantiene mientras se sostiene. El
puntero permanece dentro de la ventana del juego mientras tenga foco; haga un
clic para capturarlo para la mirada. No hace falta mando. Véase
[docs/es/KBM_CONTROLS.md](docs/es/KBM_CONTROLS.md).

## Documentación

Documentación detallada en español:

- [Primeros pasos](docs/es/GETTING_STARTED.md)
- [Formatos de disco y verificación](docs/es/DISCS.md)
- [Ejecución, controles, partidas y BIOS](docs/es/RUNNING.md)
- [Solución de problemas](docs/es/TROUBLESHOOTING.md)
- [Estado y FAQ](docs/es/STATUS_AND_FAQ.md)
- [Legal y licencias](docs/es/LEGAL.md)
- [Documentación del framework](docs/es/FRAMEWORK_DOCS.md)
- [True Analogs (opcional)](docs/es/TRUE_ANALOGS.md)
- [Controles estilo AC6 (opcional)](docs/es/AC6_CONTROLS.md)
- [Teclado y mouse (opcional)](docs/es/KBM_CONTROLS.md)
- [Widescreen 16:9 (experimental, 3D-only, opt-in; limitación conocida en HUD/2D, True Analogs/teclado)](docs/es/WIDESCREEN.md)
- [Overlays nativos AOT (avanzado, solo True Analogs)](docs/es/AOT_OVERLAYS.md)
- [Notas de la versión v0.5.0](docs/es/RELEASE_NOTES_v0.5.0.md)
- [Notas de la versión v0.4.0](docs/es/RELEASE_NOTES_v0.4.0.md)

Versiones originales en inglés: [docs/](docs/).

## Legal

Es un proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. La
salida generada es una obra derivada de su propio disco; no la redistribuya.
Véase [NOTICE](NOTICE) y [docs/LEGAL.md](docs/LEGAL.md).

## Créditos

- [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) — PolyForm
  Noncommercial 1.0.0
- [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) — MIT
- OpenBIOS — MIT (autores de PCSX-Redux)
