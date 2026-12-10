[English](../RELEASE_NOTES_v0.5.0.md) | **Español**

# v0.5.0 — overlays nativos AOT desde el disco

Release **solo de código fuente**. **No se incluye ningún dato del juego.**
Necesita su propio volcado de Armored Core (USA) (SCUS-94182). El build de
overlays AOT requiere el disco parcheado con **True Analogs**, un parche de
terceros, y un perfil basado en True Analogs (`trueanalogs`, `ac6-controls` o
`kbm-controls`).

## Añadido

- **Overlays nativos AOT (FDAT)**: `tools/build_fdat_static.py` compila en el
  build los miembros FDAT que el juego carga como shards nativos, desde el
  disco del propio jugador. `aot/re/true-analogs.slots.json` es la tabla de
  RE (62 miembros no vacíos, 50 con dirección de carga confirmada; 12 no
  mapeados).
- `PSX_AOT_STATIC` en `CMakeLists.txt` y en los bootstraps de True Analogs/KBM;
  el runtime enlaza el dispatcher static solo con el flag en ON. El perfil
  stock no cambia y sigue interpretado.
- Fusión de captures runtime: el runtime guarda las páginas de overlay
  ejecutadas en `overlay_captures.json` (schema v3); `--runtime-captures` las
  incorpora al build static. Las capturas son locales, gitignored y nunca se
  redistribuyen.
- El build indexa ahora **94 variantes** (50 FDAT + 44 imágenes runtime) desde
  el historial consolidado; 99 ficheros C static y un binario de 78 MB.
- Documentación AOT nueva: `docs/AOT_OVERLAYS.md` y
  `docs/es/AOT_OVERLAYS.md` (§7.9).

## Verificado

- Sesión completa (boot, título, garaje, carga de partida, misión
  `Eliminate Squatters`, ranking):
  - **99,962 % nativo**, 0,0375 % interpretado;
  - **4.555 hits overlay interpretados** (antes 1,12 M);
  - **31.262 entradas static registradas**;
  - 0 `interp_unsupported`, 0 `break_guest_vector`.
- Ventana de misión activa de 10 s: **97,26 % static de CPU de guest**.
- El bucle del menú de guardado `0x80068848` ya es static (14,9 M hits en la
  ventana).
- Los 12 miembros FDAT no mapeados no aparecieron entre las direcciones
  interpretadas calientes de la sesión; el residual es casi todo BIOS/kernel y
  texto del EXE, más unas pocas variantes de overlay con pocos hits.

## Aún no verificado / límites

- Los 12 miembros FDAT no mapeados (2 de datos, 10 de código) siguen fuera del
  build static; no se observaron en las rutas probadas de este disco. Quedan
  documentados, no como bloqueante.
- La ventana `0x801C4B40` es derivada en runtime; el CRC guard del dispatcher
  static cae al intérprete cuando los bytes vivos no coinciden. Una variante
  equivocada no puede corromper la ejecución.
- La ruta AOT está validada en Armored Core (USA) con True Analogs; no cambia
  otros títulos ni el perfil stock.
- Sin afirmación de paridad de frames; el perfil KBM sigue siendo experimental.

## Instalación / reproducción

```sh
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

El bootstrap construye los overlays static automáticamente. Para reconstruir
con el historial de capturas consolidado:

```sh
python3 tools/build_fdat_static.py build \
  --disc "disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --runtime-captures .cache/aot-static/runtime-captures-merged.json \
  --jobs 6
```

El store consolidado se construye desde los snapshots gitignored
`build-*/overlay_captures.json` y `build-*/overlay_captures.json.d/*.json`.
Cópielo a `build-kbm-controls/overlay_captures.json` antes de un rebuild con
bootstrap si quiere que el bootstrap lo use.

## Legal

Proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. El PPF
de True Analogs y el disco/EXE parcheados no los distribuye este proyecto. Las
capturas AOT y los shards generados derivan de su propio disco; no los
redistribuya.

## Enlaces

- [Overlays nativos AOT](AOT_OVERLAYS.md)
- [Controles de teclado y mouse](KBM_CONTROLS.md)
- [True Analogs (opcional)](TRUE_ANALOGS.md)
- [Legal y licencias](LEGAL.md)
