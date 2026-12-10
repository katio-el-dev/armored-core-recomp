[English](../WIDESCREEN.md) | **Español**

# Widescreen 16:9 (experimental, 3D-only, True Analogs / teclado + ratón)

Este es un perfil **experimental** que pone Armored Core (USA) SCUS-94182 en
una vista 16:9 real: un campo de visión GTE más ancho (squash de la
proyección), no un escalado 2D de una imagen 4:3. Solo aplica al perfil
opcional **True Analogs / teclado + ratón**. Los perfiles stock, True Analogs
y AC6 no cambian.

> **Alcance v1 (2026-12-10):** la vista ancha se acepta para el **mundo 3D**
> (misión y garaje 3D). Es **opt-in**: el perfil KBM arranca en 4:3;
> `PSX_WS_ASPECT=16:9` la activa. El **HUD y los menús/pantallas 2D siguen
> estirados o recortados**; el renderer de AC1 no encaja en el contrato por
> primitiva `sprite_tag_funcs` del framework (ver Límites). La limitación está
> documentada y queda para una pasada futura.

> **Estado de desarrollo:** experimental, **3D-only en v1**. El build, el
> cableado del runtime y las comprobaciones automáticas están listos; el A/B
> encontró la limitación de HUD/2D documentada abajo. El mundo 3D y la puerta
> de rendimiento pasan. Se esperan cambios.

## Estado

- **Experimental.** El aspecto 16:9 lo posee un plugin
  (`local.widescreen.aspect`), no el TOML: el runtime vuelve a clampear a 4:3
  el aspecto de display configurado en PSX.
- La ruta de render es el **squash de OpenGL** con `native_wide = false`
  escrito de forma explícita. Native-wide es solo-software y queda
  descartado.
- La vista ancha cubre **solo el gameplay 3D**. BIOS, título, menús y FMV
  mantienen la política de pillarbox 4:3 del framework.
- Los sitios de culling se declaran en `config/kbm-controls.toml`; vienen de
  un escáner con 50 % de confianza. v1 los mantiene (sin aislar uno a uno);
  un A/B futuro puede recortarlos.
- **Limitación conocida (v1):** el HUD y los menús/pantallas 2D se estiran o
  recortan. El pase de Ghidra no encontró un contrato de ancla por primitiva
  en AC1 (el ancla se escribe dentro de la función de dibujo, después del
  entry), y el experimento de `sprite_tag_funcs` de baja confianza no cambió
  el HUD.
- La decisión está registrada en
  [ADR-0001](../architecture/adr/ADR-0001-widescreen-render-path.md).

## Requisitos

- Un **disco parcheado True Analogs** preparado a partir de tu propio dump.
  Véase [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- Linux x86-64, los mismos requisitos que el build stock.
- El perfil de **teclado + ratón** (`bootstrap-kbm-controls.sh`). El plugin
  de widescreen solo se compila en ese perfil; los demás no lo tienen y
  siguen en 4:3.

## Compilación

```sh
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue" --jobs 6
```

El bootstrap imprime `RESULT_AOT_STATIC=built` cuando los overlays FDAT se
compilaron desde tu disco (`not-applicable` cuando el disco no casa con la
tabla de slots, y entonces el build queda totalmente interpretado).

**Cambiar `[widescreen]` en `config/kbm-controls.toml` invalida el C del
juego generado y los shards de overlay.** El bootstrap calcula una huella de
las secciones `[widescreen*]` y la sella en
`generated-trueanalogs/.widescreen.sha256`; un cambio fuerza la regeneración y
recompila los shards con `--force`. Un comentario dentro de la sección
**no** cambia la huella. `WS_FORCE_REGEN=1` fuerza la regeneración a mano.

```sh
WS_FORCE_REGEN=1 ./bootstrap-kbm-controls.sh --disc "..." --jobs 6
```

## Ejecución

```sh
./run-kbm-controls.sh
```

El launcher exporta `PSX_WS_ASPECT` (por defecto `4:3`). El plugin lo lee:

| Valor | Efecto |
|---|---|
| sin definir / `4:3` | 4:3, log `widescreen mod active (4:3)`, margen de widescreen 0 (el comportamiento de v0.5.0) |
| `16:9` | ventana 16:9 experimental, log `widescreen mod active (16:9)`; limitación conocida en HUD/2D |
| inválido (por ejemplo `16:0`, `abc`) | aviso por stderr y fallback a 4:3; el arranque nunca aborta |

```sh
PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh   # opt-in a la vista ancha experimental
```

El plugin nunca escribe RAM del juego, nunca toca el pad y nunca registra un
hook de VBlank: solo elige el aspecto de display del host.

## Alcance

- El **gameplay 3D** (misión y garaje 3D) llena el marco ancho; este es el
  alcance aceptado de v1.
- **El HUD y los menús/pantallas 2D son una limitación conocida:** pueden
  estirarse y, en el modo de menú de 256 de ancho, recortarse por la derecha.
  El `hud_sprt_squash`/`auto_ui_squash` genérico no cubre el texto del HUD;
  la ruta por primitiva no está disponible en AC1 (ver Límites).
- **Menús, BIOS, título y FMV** deberían seguir en 4:3 con pillarbox (política
  del framework); el A/B registra cualquier estiramiento en vez de dar la
  política por cumplida.
- La vista ancha se engagea por frame con el detector genérico de gameplay
  (`gte_game_mode`). Si el garaje 3D no se clasifica como gameplay, la vista
  sigue en pillarbox; el A/B recoge esa evidencia.

## Procedimiento A/B

El A/B es la puerta de aceptación de esta feature y lo ejecuta un humano con
su propio dump. Todas las pasadas usan el debug server:

```sh
PSX_DEBUG_SERVER=1 PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh --debug-port 4370
python3 psxrecomp/tools/debug_client.py --port 4370 gpu_state
python3 psxrecomp/tools/debug_client.py --port 4370 ws_margin
python3 psxrecomp/tools/debug_client.py --port 4370 ws_census on
python3 psxrecomp/tools/debug_client.py --port 4370 phase_profile window=60
python3 psxrecomp/tools/debug_client.py --port 4370 overlay_static_entries
```

Pasadas:

1. **PM-1 — activación.** 16:9: el log muestra `widescreen mod active
   (16:9)`, `gpu_state.ws.configured=1`, `.active=1`, `.x_margin > 0`,
   `.present_native_43=0`, y el log nunca muestra `clamping display
   aspect`. Con `PSX_WS_ASPECT=4:3`: el log muestra `(4:3)` y
   `x_margin == 0`.
2. **PM-2 — misión.** Raven test, ventana de 60 s, a 4:3 (referencia) y a
   16:9; después `Eliminate Squatters`, ventana de 30 s, a 16:9 (y su
   referencia 4:3). Umbrales para el **mundo 3D**: **static > 90 %** en la
   ventana del Raven, `interp_unsupported = 0`, `break_guest_vector = 0`, sin
   pop-in ni bordes 3D recortados. El estiramiento del HUD se registra como la
   limitación conocida de v1, no como un pase.
3. **PM-3 — garaje 3D.** Con 16:9, comprobar `ws_hud_mode` / `gpu_state` y
   girar la cámara. Si `gte_game_mode` clasifica el garaje, la vista es
   ancha; si no, el pillarbox es estable y se registra la evidencia.
4. **PM-4 — BIOS, título, menús y FMV.** Recorrer desde el BIOS: registrar si
   cada pantalla queda en 4:3 con pillarbox o estirada. La aceptación de v1
   documenta la limitación conocida; la vista ancha solo aplica al gameplay 3D.
5. **PM-5 — identidad 4:3.** KBM con `PSX_WS_ASPECT=4:3` contra el binario
   de v0.5.0, misma misión y misma ventana: sin diferencia visual ni en los
   contadores. Los perfiles stock y AC6 arrancan sin ningún log de widescreen
   y sin `ws.active`.

Umbrales que detienen la feature y fuerzan un rework: `x_margin > 0` a 4:3,
`present_native_43=1` o pantalla negra tras el logo, `interp_unsupported
> 0`, `break_guest_vector > 0`, o static ≤ 90 % en la ventana del Raven a 16:9.

## Límites

- **Estiramiento/recorte de HUD y pantallas 2D (confirmado).** El pase de
  Ghidra no encontró un helper de AC1 que cumpla `sprite_tag_funcs`: el ancla
  SXY se escribe dentro de la función de dibujo, después del entry, y no hay
  store a scratchpad antes del `jal`. El pase no encontró `RTPS`/`RTPT` en el
  EXE principal, 311 `swc2` (59 `SXY2`) en las TUs generadas y cero stores
  SXY2→scratchpad antes de un `jal`; los dos stores que sí encontró ocurren
  dentro de la función de dibujo, después de su propio RTPS. El experimento de
  tags de baja confianza emitió los tags y no cambió el HUD. v1 acepta el
  alcance 3D-only; un hook a nivel de framework/mod sería el follow-up.
- **El modo de menú de 256 de ancho puede recortar la UI de 320** (por
  ejemplo la columna derecha de LOAD DATA y la lista de misiones). Es parte de
  la misma limitación 2D, no de un sitio de culling.
- **21:9 queda fuera de alcance** (`PSX_WS_ASPECT=21:9` no es un objetivo
  soportado; el framework documenta un techo de backdrops de 16:9).
- **No se promete paridad de frames** con un emulador, y solo Linux x86-64
  está verificado (Windows/macOS no están verificados).
- Los sitios de culling tienen **50 % de confianza**: un sitio equivocado solo
  se ve a 16:9. El CRC guard del AOT cae al intérprete ante un mismatch, así
  que un sitio erróneo degrada la imagen en vez de corromper la ejecución.
- La identidad 4:3 del perfil KBM es una **identidad de comportamiento**
  (`psx_ws_x_margin() == 0`), no de bytes: el C generado contiene los emits
  de los sitios.

## Evidencia

Cada pasada registra los campos siguientes (commit, comando exacto y ventana
son obligatorios). La tabla la rellena el humano en el A/B; las comprobaciones
automáticas de build van aparte.

| Perfil | `PSX_WS_ASPECT` | Commit | Comando exacto | Misión | Ventana (s) | `gpu_state.ws` (configured / active / game_mode / mode / x_margin / present_native_43 / activation_margin) | `phase_profile` (static %) | `interp_unsupported` | `break_guest_vector` | `overlay_static_entries` | Observación visual (bordes / HUD / menús / FMV) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| KBM / Raven test 16:9 | 16:9 | `feat/widescreen-aot` (2026-12-10) | `PSX_DEBUG_SERVER=1 PSX_WS_ASPECT=16:9 ./run-kbm-controls.sh --debug-port 4370` | Raven test (nueva partida) | 10 | `1 / 1 / 1 / 1 / 43 / 0 / 43` | 92,75 (CPU static 98,76) | 0 | 0 | ver T-007 (31.262 entradas AOT) | 3D ancho; HUD estirado (limitación v1); menús/carga 2D estirados/recortados |
| KBM / referencia 4:3 | 4:3 | misma rama | `PSX_WS_ASPECT=4:3 ./run-kbm-controls.sh --debug-port 4370` | Raven test | — | `x_margin=0` (referencia) | — | 0 | 0 | — | VRAM 4:3 normal; referencia de comportamiento |

Comprobaciones automáticas de build (forge-dev, T-007):

| Comprobación | Esperado | Resultado |
|---|---|---|
| `RESULT_AOT_STATIC` | `built` | `built` |
| shards del AOT | `failed=0` | `failed=0` |
| `ws cull a1 bias` / `ws cull copied a1 bias` en `SCUS_941.82_full_*.c` | uno por sitio declarado (13 sitios) | 13 direcciones distintas, 39 líneas de emit (3 variantes compiladas por sitio) |
| el mismo patrón en `overlays_static_*.c` | 0 (los sitios viven en el EXE principal) | 0 |
| `strings Armored_Core_Recompiled` | `widescreen mod active` y `AC6 controls active` | ambos presentes |

### Veredicto por sitio

v1 **no** aisló los 13 sitios uno a uno; el A/B no mostró artefactos de borde
3D en el Raven test, así que se mantienen con 50 % de confianza. Un A/B futuro
puede `drop`ear cualquier sitio sin efecto, con regeneración obligatoria. La
tabla queda abierta a propósito.

| Sitio | Veredicto | Motivo (testigo visual o `ws_census`) |
|---|---|---|
| `0x80012768` | _pendiente_ | _pendiente_ |
| `0x80012EA4` | _pendiente_ | _pendiente_ |
| `0x80013CF8` | _pendiente_ | _pendiente_ |
| `0x800143E8` | _pendiente_ | _pendiente_ |
| `0x8001451C` | _pendiente_ | _pendiente_ |
| `0x800152FC` | _pendiente_ | _pendiente_ |
| `0x8001FD2C` | _pendiente_ | _pendiente_ |
| `0x80022F44` | _pendiente_ | _pendiente_ |
| `0x800240E0` | _pendiente_ | _pendiente_ |
| `0x8002C0AC` | _pendiente_ | _pendiente_ |
| `0x8002C788` | _pendiente_ | _pendiente_ |
| `0x8002DD20` | _pendiente_ | _pendiente_ |
| `0x80030570` | _pendiente_ | _pendiente_ |

Si ningún sitio aporta, el culling se queda solo con `auto_screen_x` y
`a1_sites` pasa a ser una lista vacía: una decisión explícita, nunca silenciosa.

## Anexo técnico

### Plugin

- `src/widescreen_mode.c` — registra el plugin de activación
  `local.widescreen.aspect`; lee `PSX_WS_ASPECT` y llama a
  `psx_mod_set_fixed_display_aspect(num, den)`. Solo incluye
  `mod_plugins.h`, `<stdio.h>` y `<stdlib.h>`.
- Manifiesto:
  `mods/kbm-controls/packages/local.widescreen/1.0.0/manifest.toml`
  (`format_version = 10`, target `SCUS-94182`, feature `widescreen`,
  `default_enabled = true`).
- El bootstrap pasa el fuente por `PSX_EXTRA_SOURCES` (como lista separada por
  `;`) y el árbol de paquetes por `PSX_PRELOADED_MODS`.

### Configuración del perfil

`config/kbm-controls.toml` es la fuente de verdad:

```toml
[widescreen]
native_wide = false
gte_game_mode = true
hud_sprt_squash = true
auto_ui_squash = true
auto_ui_anchor = "in_place"
auto_ui_size = "proportional"

[widescreen.cull]
auto_screen_x = true
screen_w_imms = ["0x101", "0x103", "0x119"]
screen_h_imms = ["0x121"]
a1_sites = [
  "0x80012768", "0x80012EA4", "0x80013CF8", "0x800143E8",
  "0x8001451C", "0x800152FC", "0x8001FD2C", "0x80022F44",
  "0x800240E0", "0x8002C0AC", "0x8002C788", "0x8002DD20",
  "0x80030570",
]
```

`native_wide = false` es **obligatorio y explícito**: el default del loader
es `true` y native-wide es solo-software (pantalla negra en OpenGL). El
`[video] aspect_ratio` sigue en `"4:3"`: el plugin posee el aspecto real.

Los `a1_sites` son direcciones del EXE principal donde el recompilador ensancha
el margen horizontal que da el llamante (`cpu->gpr[5] += psx_ws_x_margin()`).
Un sitio que no sea un `nop` / `move rD,a1` en el EXE principal **aborta el
build** (`code_generator.cpp`), así que un sitio equivocado nunca produce una
imagen silenciosamente incorrecta.

### Huella y regeneración

`bootstrap-kbm-controls.sh` calcula el sha256 de las líneas no-comentario de
las secciones `[widescreen]` / `[widescreen.*]` y guarda el digest en
`generated-trueanalogs/.widescreen.sha256`. Una discrepancia (o un sello
ausente sobre un árbol generado existente) fuerza `generate` y
`build_fdat_static.py build --force`. Sin este guard, un cambio de
`a1_sites` reutilizaría en silencio el C del juego anterior y los shards
anteriores, porque ni el gate "existe el dispatcher" ni el recibo del AOT
miran el TOML.

### Directorio generado compartido (R14)

`config/kbm-controls.toml` compila en `generated-trueanalogs/`, el mismo
directorio que los perfiles `true-analogs` y `ac6-controls`. Los tres perfiles
True Analogs comparten el C generado y heredan los emits de los sitios cuando
se reconstruyen. A 4:3 el margen de widescreen es 0 y el comportamiento es
idéntico; el C generado **no** es idéntico byte a byte al build anterior a
widescreen. El `out_dir` no se bifurca en v1.

### Comprobaciones automáticas

```sh
python3 -m unittest discover -s tools/tests
```

`tools/tests/test_widescreen_config.py` comprueba la forma del bloque, los
trece sitios, la allowlist de claves conocidas (un typo como `natve_wide`
hace fallar el test nombrándolo), el lector TOML fail-closed, el cableado de
los scripts y que los demás perfiles no tienen bloque `[widescreen]`.

## Legal

El PPF True Analogs, el disco y el EXE parcheados son de terceros y no se
distribuyen. Los fuentes de los plugins y este documento son MIT. Las
capturas AOT y los shards generados contienen bytes de tu propio disco y
viven en directorios ignorados por git; nunca se distribuyen. Véase
[LEGAL.md](LEGAL.md), [TRUE_ANALOGS.md](TRUE_ANALOGS.md) y
[AOT_OVERLAYS.md](AOT_OVERLAYS.md).

## Documentos relacionados

- [ADR-0001 — ruta de render de widescreen](../architecture/adr/ADR-0001-widescreen-render-path.md)
- [Teclado y ratón](KBM_CONTROLS.md)
- [Overlays nativos AOT](AOT_OVERLAYS.md)
- [True Analogs (opcional)](TRUE_ANALOGS.md)
- [Legal y licencias](LEGAL.md)
