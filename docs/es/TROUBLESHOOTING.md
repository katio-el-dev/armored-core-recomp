[English](../TROUBLESHOOTING.md) | **Español**

# Solución de problemas

Antes de preguntar, reúna:

- comando exacto y fase (`bootstrap`, `generate`, `build`, `run`),
- error exacto y código de salida,
- commit (`git rev-parse HEAD`) y submódulos
  (`git submodule status --recursive`),
- SO, CPU, GPU y driver,
- `build/psx_last_run_report.json` **revisado** por si contiene rutas
  personales.

No adjunte el disco, la BIOS, las partidas, `generated/`, `build/` ni
`psx_crash.txt` a un issue. Véase la plantilla de bug.

## Bootstrap y compilación

| Síntoma | Causa / solución |
|---|---|
| `error: no disc given` | pase `--disc "<su volcado>"` |
| `error: disc not found` | revise la ruta; cite espacios/paréntesis |
| `error: boot EXE SHA1 mismatch` | región/revisión equivocada; solo USA SCUS-94182 |
| `error: prepare_disc failed` | lea las líneas anteriores; volcado corrupto o sin espacio |
| `disc digests not in prepare_disc.known_*` | volcado equivocado o CHD cocido; ejecute `verify-disc` |
| `PSXRecomp runtime is missing` | submódulos sin inicializar: `git submodule update --init --recursive` |
| `Game C is missing (generated/)` | no ejecute CMake directamente; use `./bootstrap.sh` |
| compilador matado / OOM | baje `--jobs` (2–3) |
| `error: --jobs must be a positive integer` | use `--jobs 4`, no `--jobs four` |
| falla la compilación por SDL/OpenGL | instale `libgl1-mesa-dev`; pruebe `--renderer software` al ejecutar |
| la primera build necesita red | descarga de toolchain/SDL3; conéctese o preinstálelos |

Códigos de salida: 0 OK, 1 runtime/generación/build, 2 uso, 3 verificación del
disco.

## Disco

- **Hash mismatch**: región equivocada, volcado dañado, CUE apuntando al BIN
  incorrecto, CHD cocido, o comparar el hash del contenedor `.chd` con el del
  track. Véase [DISCS.md](DISCS.md).
- **ISO**: se acepta pero se normaliza; ECC a cero y audio perdido. Use CHD o
  CUE+BIN.
- **Rutas**: cite la ruta completa; no renombre los BIN dentro de un CUE.

## Runtime

| Síntoma | Solución |
|---|---|
| `error: runtime not built` | ejecute `./bootstrap.sh` (o compile) |
| `error: disc not found` | relance bootstrap o pase `--disc` |
| la ventana no se abre | `./run.sh --renderer software`; revise GPU/driver |
| sin sonido | revise el mezclador del host; el audio es parte del framework |
| controles incorrectos | edite `build/keybinds.ini` y reinicie |
| faltan partidas | busque en `build/saves/`; no mezcle perfiles |

## Limpieza segura

- `./bootstrap.sh --disc "..." --clean` elimina solo `build/`.
- Borre `generated/` para forzar una regeneración limpia; es reproducible
  desde su volcado.
- No borre `disc/` si quiere evitar volver a preparar la imagen.
- Copie `build/saves/` antes de borrar `build/`.

## Actualizar

```sh
git pull
git submodule update --init --recursive
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
```

Si la actualización cambió los pins de los submódulos, la regeneración y la
recompilación son esperables. Véase [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md)
para las limitaciones conocidas.
