[English](../WIDESCREEN.md) | **Español**

# Investigación de widescreen (rama `feat/widescreen`)

Estado: **rama de investigación experimental**. `main` mantiene los perfiles
stock en 4:3. Esta rama no está fusionada y el 16:9 **aún no está aceptado**.
21:9 es solo un selector de runtime; no se ha evaluado.

> **Estado de desarrollo:** esta rama es investigación asistida por IA y está
> en desarrollo activo. Espere cambios; no está fusionada.

La rama parte de `main` en el commit del release `v0.3.0` y contiene el perfil
widescreen, el mod de aspecto y estas notas. El C generado y los builds están
ignorados por git; se regeneran con `bootstrap-widescreen.sh`.

## Por qué una rama

Widescreen es un trabajo de ingeniería inversa por título, no un toggle de
configuración:

- El widescreen de PSX es **mod-owned**. `game.toml [video] aspect_ratio` se
  clampa a 4:3 en el runtime; un mod debe llamar a
  `psx_mod_set_fixed_display_aspect()`.
- La detección de gameplay 3D necesita un helper de tags por prim
  (`sprite_tag_funcs`, encontrado con Ghidra) o el genérico `gte_game_mode`.
- Culling, HUD, fondos 2D y FMVs necesitan validación por título.

Dejar esto en `main` implicaría que el port está listo para 16:9 cuando no lo
está, y expondría un perfil experimental antes de terminar la investigación.

## Qué hay en la rama

| Archivo | Propósito |
|---|---|
| `config/widescreen.toml` | Perfil stock con bloques `[widescreen]` y `[widescreen.cull]`; `generated-widescreen/` separado |
| `bootstrap-widescreen.sh` | Genera y compila `generated-widescreen/` + `build-widescreen/` |
| `run-widescreen.sh` | Lanza el perfil; `PSX_WS_ASPECT=16:9` (default) o `21:9` |
| `src/widescreen_mode.c` | Plugin de activación `local.widescreen.aspect`; llama a `psx_mod_set_fixed_display_aspect()` |
| `mods/widescreen/packages/local.widescreen/1.0.0/manifest.toml` | Paquete del mod; feature activa por defecto |
| `docs/WIDESCREEN.md`, `docs/es/WIDESCREEN.md` | Este registro de investigación |

Los perfiles stock, True Analogs y AC6 no se tocan. El build widescreen usa el
**EXE stock** y el disco original; no se apila sobre True Analogs.

## Cómo se selecciona el aspecto

`psxrecomp` registra esto cuando la config pide 16:9 sin mod:

```
psxrecomp: widescreen is mod-owned on PSX; clamping display aspect 16:9 -> 4:3
```

El plugin `local.widescreen.aspect` se ejecuta en la activación y llama a:

```c
psx_mod_set_fixed_display_aspect(16, 9);
```

`run-widescreen.sh` exporta `PSX_WS_ASPECT` (default `16:9`); el plugin lo
parsea y selecciona el aspecto fijo. El runtime registra:

```
psxrecomp: mod selected fixed display aspect 16:9
psxrecomp: widescreen mod active (16:9)
```

`game.toml [video] aspect_ratio` queda en `"4:3"` como fallback; el mod manda.

## Rutas de renderer: native-wide vs squash

El framework tiene dos rutas anchas, y no son equivalentes:

| | Native-wide (`native_wide = true`) | Squash/proyección (`native_wide = false`) |
|---|---|---|
| Qué hace | Renderiza un FOV más ancho en una superficie host más ancha, presenta 1:1 | Comprime el FOV ancho en el frame de 320, presenta estirado |
| Renderer | **Solo software** (oculto en OpenGL) | OpenGL y software |
| HUD | **No** aplasta el HUD | `hud_sprt_squash` / `auto_ui_squash` |
| Estado aquí | Rechazado: pantalla negra tras el logo de FromSoftware en OpenGL; texto desubicado | Perfil actual; OpenGL; corrección de HUD |

Por eso la config actual usa:

```toml
[widescreen]
native_wide = false
```

## Perfil actual

```toml
[video]
renderer = "opengl"
aspect_ratio = "4:3"      # clampeado; el mod selecciona el aspecto real

[widescreen]
native_wide = false
gte_game_mode = true      # detector genérico de gameplay 3D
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

`auto_ui_anchor = "in_place"` mantiene el texto de mitad de pantalla donde lo
pone el layout 4:3; `"edges"` es la alternativa para HUD de esquina.
`auto_ui_size = "proportional"` deja el HUD igual hasta 16:9 y lo encoge más
allá.

## Qué se verificó

### El runtime selecciona el mod

```
psxrecomp: mod selected fixed display aspect 16:9
psxrecomp: widescreen mod active (16:9)
psxrecomp: widescreen 16:9 (GTE X-squash + stretched present + HUD squash;
           engages at game entry)
```

Staging del build: **8 paquetes = 1 game-owned + 7 framework-owned**.

### `gpu_state` en el intro (ruta squash)

```
mode = 1
configured = 1
squash = [3, 4]            # GTE X-squash 0.75x
active = 0
x_margin = 0
present_native_43 = 1      # intro/título/menú fijados a 4:3
game_mode = 0
auto_ui.configured = 1
auto_ui.in_place = 1
```

El intro/título/menú siguen en 4:3 **por diseño**: BIOS, FMV, título y menús
se pillarboxean; el widescreen entra solo en gameplay 3D. A 24 s y 60 s las
capturas son el intro del mech, 320×240, 4:3.

### `gpu_state` en native-wide (ruta rechazada)

```
mode = 2
x_margin = 43   (16:9) / 96 (21:9)
nw_extra = 0
present_native_43 = 1
```

La ventana quedó negra tras el logo de FromSoftware en OpenGL, y el texto
desubicado. Coincide con la nota del framework: native-wide 16:9 es solo
software y no aplasta el HUD.

### Escaneo estático de widescreen

`psxrecomp-analyze --scan-widescreen` sobre `disc/SCUS_941.82`:

- 52 funciones GTE.
- 2 funciones llevan la firma auto-detectada de screen-extent con
  `screen_w_imms = [0x101, 0x103, 0x119]`, `screen_h_imms = [0x121]`.
  El analizador avisa de que no coinciden con un modo de display de consola;
  tratarlos como un guess.
- Con imms explícitos 320×240 (`0x140,0x141` / `0xF0,0xE0`) el escaneo
  encuentra **0** funciones auto_screen_x.
- 0 `bias_sites`, 0 `range_sites`, 0 `screen_x_sites` explícitos.
- **13 `a1_sites`** al 50 % de confianza (nops reutilizables antes de un margen
  X del caller): los candidatos reales de culling de mundo.

El escaneo es solo estático: no leyó runtime, traza ni captura de overlays. No
escanea los overlays de `COM/FDAT.T`.

### `gte_game_mode`

Sin `sprite_tag_funcs`, un frame 3D no tiene prims etiquetados y el
`ws_game_mode` del runtime lo clasifica como 2D/menú, dejándolo 4:3.
`gte_game_mode` marca un frame como gameplay cuando proyecta al menos 3
vértices GTE, con histéresis de 45 frames. El build squash anterior no lo
tenía; el actual sí. **La prueba en misión sigue pendiente** (ver abajo).

### 21:9

El mismo mod acepta `PSX_WS_ASPECT=21:9`:

```
x_margin = 96 en el intro de 256 de ancho; la fórmula da ~120 a 320
```

No hay evaluación visual. El framework documenta que su generación de
fondos/parallax puede no llegar a 21:9; espere bordes negros/voids en fondos
2D. 21:9 es trabajo futuro, después de aceptar 16:9.

## Qué se probó y se rechazó

- **Native-wide 16:9 en OpenGL**: pantalla negra tras el logo; HUD/texto no
  aplastados. El native-wide 16:9 del framework es solo software.
- **Squash sin `gte_game_mode`**: el intro/título quedaron 4:3 (esperado) y la
  misión 3D también se clasificó como 2D, así que quedó 4:3. `gte_game_mode`
  es el arreglo genérico; falta validar la misión.
- **`[video] aspect_ratio = "16:9"` solo**: se clampa a 4:3; hace falta un mod.

## Tareas de investigación abiertas

1. **Validación en misión.** Entrar a una misión y comprobar `gpu_state`:
   `game_mode = 1`, `present_native_43 = 0`, `active = 1`,
   `x_margin ≈ 53` (320 de ancho), `squash = [3, 4]`. Si la misión sigue en
   4:3, revisar `gte_verts` / `last_3d_frame` / `game_mode`; puede que las
   proyecciones GTE no se cuenten o que el 3D llegue por un overlay.
2. **`sprite_tag_funcs` / `sprite_anchor_addr`.** Necesarios para la corrección
   de proporción por prim (personajes/billboards no se estiran) y para la ruta
   de game-mode por tags. Requiere una pasada de Ghidra: encontrar el helper
   compartido por prim llamado con el puntero del prim en `$a0`, el preámbulo
   RTPS/RTPT que guarda el ancla SXY proyectada y la dirección scratchpad del
   ancla. El `WIDESCREEN.md` del framework documenta el ejemplo de Tomba.
3. **Sitios de culling.** Validar los 13 `a1_sites` y los imms auto con
   playtesting; cortar lo que no ayude. Que el escaneo explícito 320×240
   encuentre 0 auto_screen_x es sospechoso; el juego puede usar otra forma de
   reject u otro viewport. El culling de overlays en `COM/FDAT.T` no se
   escanea y puede necesitar sus propios sitios.
4. **HUD/texto.** `auto_ui_anchor` (`in_place` vs `edges`), `auto_ui_size`,
   `hud_sprt_squash`. Título/menús son 4:3 por política; si se quieren menús
   16:9, probar `full_2d = true` o `PSX_WS_FORCE_2D=1`. El título de 512 de
   ancho puede seguir 4:3 igualmente.
5. **Overlays.** El renderer de combate puede vivir en `COM/FDAT.T`; el escaneo
   del boot EXE no lo cubre. Revisar el culling de overlays al llegar a misión.
6. **21:9.** Después de aceptar 16:9, evaluar los límites de fondo/far-backdrop
   y culling; el `WIDESCREEN.md` del framework documenta el techo de 16:9.
7. **Matriz de renderers.** Squash funciona en OpenGL; native-wide es solo
   software. `screenshot_hires` falla en headless con
   `24bpp scanout (unsupported)`; usar una sesión con ventana para la
   verificación visual.

## Retomar el trabajo

```sh
git switch feat/widescreen
./bootstrap-widescreen.sh --disc "/ruta/Armored Core (USA).cue"
PSX_WS_ASPECT=16:9 ./run-widescreen.sh
# o
PSX_WS_ASPECT=21:9 ./run-widescreen.sh
```

Lectura de debug con el juego corriendo (desde `build-widescreen/`):

```sh
python3 ../psxrecomp/tools/debug_client.py --port 4370 gpu
```

`gpu` mapea a `gpu_state`; mirar `ws.mode`, `configured`, `active`, `squash`,
`x_margin`, `game_mode`, `present_native_43`, `auto_ui`.

Repetir el escaneo estático:

```sh
python3 psxrecomp/psxrecomp_cli.py analyze \
  --config game.toml --project-root . \
  --scan-widescreen --out analysis/widescreen
```

La salida cruda del escáner (`analysis/widescreen/`) está ignorada por git. El
TOML de candidatos está reproducido en `config/widescreen.toml`.

## Legal

El perfil usa el disco de Armored Core (USA) del usuario; no se distribuye
código del juego, BIOS, imagen de disco ni C generado. El plugin y los scripts
de widescreen son MIT. `generated-widescreen/` y `build-widescreen/` están
ignorados por git y no deben redistribuirse.

Referencia del framework:
[`psxrecomp/docs/WIDESCREEN.md`](https://github.com/RetroPortingToolKit/psxrecomp/blob/36c2e27e335c8b946ed1d73fcd5ab585305ccd8b/docs/WIDESCREEN.md).
