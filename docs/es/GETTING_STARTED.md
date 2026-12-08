[English](../GETTING_STARTED.md) | **Español**

# Primeros pasos

Esta guía lleva desde una máquina Linux limpia hasta la pantalla de título
usando su propio volcado de Armored Core (USA). El repositorio no incluye
ningún dato del juego.

## 1. Requisitos

| Elemento | Mínimo |
|---|---|
| SO | Linux x86-64 (probado). Windows/WSL/macOS no probados en este corte. |
| Python | 3.10+ |
| Git | cualquier versión reciente con soporte de submódulos |
| Disco | ~6 GB libres (staging del disco + C generado + build) |
| Red | solo en la primera compilación, si falta el toolchain o SDL3 fijados |
| Disco del juego | su propio Armored Core (USA), SCUS-94182: `.chd`, `.cue`+`.bin` o `.iso` |

En Debian/Ubuntu, los paquetes base son:

```sh
sudo apt install build-essential cmake ninja-build pkg-config libgl1-mesa-dev
```

No hace falta instalar Clang: si faltan CMake/Ninja/Clang, `bootstrap.sh`
deja que `psxrecomp_cli.py` descargue el pack `cmake-clang-v1` fijado. SDL3 se
descarga automáticamente cuando la distribución no lo proporciona.

## 2. Clonar con submódulos

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
```

No use el botón "Download ZIP": omite los submódulos. Si clonó sin
`--recursive`:

```sh
git submodule update --init --recursive
git submodule status --recursive
```

Una línea que empieza con `-` significa que el submódulo no está inicializado.

## 3. Verificar el volcado

```sh
python3 psxrecomp/psxrecomp_cli.py verify-disc \
  --config game.toml \
  --disc "/ruta/Armored Core (USA).chd"
```

Los hashes de `game.toml` son del **track de datos decodificado**, no del
contenedor `.chd`. Un CHD debe ser una imagen de CD raw, no una imagen cocida
de 2048 bytes. Véase [DISCS.md](DISCS.md) para el árbol de decisión completo.

## 4. Generar y compilar

```sh
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
```

Qué ocurre:

1. Se inicializan los submódulos si hace falta.
2. Se verifica el volcado.
3. El disco se prepara localmente en `disc/` (ignorado por git).
4. `psxrecomp_cli.py generate` escribe `generated/` (ignorado por git).
5. El runtime se compila en `build/`.
6. Se guarda la ruta del disco para `run.sh`.

Opciones:

```sh
./bootstrap.sh --help
./bootstrap.sh --disc "..." --jobs 3
./bootstrap.sh --disc "..." --build-dir build-lowmem --jobs 2
./bootstrap.sh --disc "..." --profile ENHANCED --build-dir build-enhanced
./bootstrap.sh --disc "..." --clean
./bootstrap.sh --disc "..." --skip-build
```

`--jobs` usa por defecto `min(nproc, 6)`. Si el compilador muere por falta de
RAM, bájelo a 2–3. `--clean` elimina solo `build/`; `generated/` y `disc/` se
conservan.

## 5. Ejecutar

```sh
./run.sh
```

El script usa la ruta de disco guardada, arranca el runtime desde `build/` y
pasa `--no-launcher`. Para usar otro volcado u otro directorio de build:

```sh
./run.sh --disc "/ruta/Armored Core (USA).cue"
./run.sh --build-dir build-lowmem
```

## 6. Cómo se ve el éxito

- Existe `build/Armored_Core_Recompiled`.
- La ventana se abre a 320×240 (escalada por el renderer).
- Tras la BIOS/splash, se renderizan el intro y el demo, y aparece la pantalla
  de título.
- `build/saves/` se crea cuando el juego guarda por primera vez una tarjeta de
  memoria.

Esto es un bring-up temprano: la paridad de frames y el gameplay completo aún
no están verificados. Véase [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md).

## 7. Controles y partidas

Los valores por defecto están en [RUNNING.md](RUNNING.md). En resumen: las
flechas mueven, `X` es Cross, `Enter` es Start, `F3` alterna Analog cuando el
juego lo permite. Las partidas viven en `build/saves/`.

## 8. Actualizar

```sh
git pull
git submodule update --init --recursive
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
```

Si cambiaron los pins de los submódulos, `bootstrap.sh` regenera y recompila.
Si algo quedó obsoleto, añada `--clean`.

## Si algo falla

Véase [TROUBLESHOOTING.md](TROUBLESHOOTING.md). Incluya el comando exacto, la
fase, el error y el código de salida al pedir ayuda. Nunca adjunte el disco,
la BIOS, las partidas ni `generated/` a un issue.
