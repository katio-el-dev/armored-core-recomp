[English](../RUNNING.md) | **Español**

# Ejecución, controles, partidas y BIOS

## Lanzar

```sh
./run.sh
```

`run.sh` arranca `build/Armored_Core_Recompiled` desde el directorio de build
con el `game.toml` staged, la ruta de disco guardada y `--no-launcher`.

Variantes útiles:

```sh
./run.sh --disc "/ruta/Armored Core (USA).cue"
./run.sh --build-dir build-lowmem
./run.sh --renderer software
./run.sh --memcard-dir "/ruta/saves-test"
```

`run.sh` pasa los argumentos desconocidos al runtime. Use
`./bootstrap.sh --help` para las opciones de compilación; `run.sh` solo
interpreta `--disc` y `--build-dir`.

## Flags de ejecucion

Todos los scripts de ejecución aceptan `--disc` y `--build-dir` y pasan el
resto al runtime. `-h`/`--help` imprime la ayuda del script.

| Flag | Significado |
|---|---|
| `--disc PATH` | Usar otra imagen de disco |
| `--build-dir DIR` | Usar otro directorio de build |
| `--launcher` | Forzar el launcher (anula `--no-launcher`) |
| `--no-launcher` | Omitir el launcher |
| `--renderer software\|opengl` | Renderer (por defecto `opengl`) |
| `--memcard-dir DIR` | Directorio de tarjetas de memoria |
| `--bios FILE` | BIOS retail opcional (avanzado) |
| `--headless` | Diagnóstico sin ventana |
| `--debug-port PORT` | Puerto del servidor de debug (127.0.0.1) |
| `--window-title T` | Sobrescribir el título de la ventana |
| `-h`, `--help` | Ayuda del script |

Valores por defecto: `run.sh` omite el launcher y usa `build/`; los scripts
True Analogs y AC6 usan `build-trueanalogs/` y `build-ac6-controls/` y
muestran el launcher por defecto.

`--help` no es un flag del runtime: pasarlo directamente a
`Armored_Core_Recompiled` arranca el juego. Use el `--help` del script.

## Teclado por defecto

El runtime lee `build/keybinds.ini`. Los valores por defecto son:

| PlayStation | Tecla |
|---|---|
| D-pad | Flechas |
| Triángulo | A |
| Círculo | S |
| Cross | X |
| Cuadrado | Z |
| L1 | Q |
| L2 | E |
| R1 | W |
| R2 | R |
| L3 | T |
| R3 | Y |
| Start | Enter |
| Select | Shift derecho |

El stick izquierdo se mapea al D-pad mientras el mando está en digital. Pulse
**F3** para alternar el botón Analog cuando el juego lo permita (algunos
títulos bloquean el modo). Edite `build/keybinds.ini` y reinicie para
reasignar.

El framework soporta mandos, pero no se verificaron en este corte; trate el
teclado como la ruta probada.

### Perfil de teclado y mouse

El perfil opcional `kbm-controls` usa su propio layout en
`build-kbm-controls/keybinds.ini`: las flechas llevan el D-pad y los menús, WASD
lleva el stick izquierdo, el mouse lleva el stick derecho, LMB dispara, RMB usa
el blade, LShift hace boost, R cambia de arma y Espacio hace doble boost en
combate. El primer LMB en la ventana del juego captura el puntero y lo mantiene
dentro de una sesión con ventana o borderless; la mirada solo actúa en combate y
Escape libera. Véase [KBM_CONTROLS.md](KBM_CONTROLS.md).

La sensibilidad del mouse se fija antes de lanzar el perfil:

```sh
PSX_KBM_MOUSE_SENS=0.02 PSX_KBM_MOUSE_TAU_MS=120 ./run-kbm-controls.sh
```

Los valores por defecto son `0.01` unidades de stick por cuenta del mouse y un
decaimiento de `120 ms`.

## Partidas

Las tarjetas de memoria y las opciones viven en `build/saves/` por defecto
(`memcard_dir = "saves"` en `game.toml`, resuelto desde el directorio de
build). El directorio se crea en el primer guardado. Haga copia de seguridad
con el juego cerrado.

Use un directorio aislado para pruebas:

```sh
./run.sh --memcard-dir "/tmp/opencode/ac-saves"
```

No mezcle partidas entre builds `REFERENCE` y `ENHANCED`.

## BIOS

OpenBIOS se copia automáticamente a `build/bios/` y es el valor por defecto.
No necesita una BIOS retail. El log del runtime informa
`bios_backend=LLE (recompiled BIOS)` e `image=OPENBIOS`.

Una BIOS retail es opcional y nunca se distribuye. Los usuarios avanzados
pueden apuntar a una con:

```sh
./run.sh --bios "/ruta/SCPH1001.BIN"
```

Hágalo solo si tiene un volcado legal y una razón; el valor por defecto es
suficiente.

## Perfiles

`REFERENCE` es el perfil por defecto y el usado para la verificación. Prioriza
la precisión.

`ENHANCED` es experimental para este título y no se verificó:

```sh
./bootstrap.sh --disc "..." --profile ENHANCED --build-dir build-enhanced
./run.sh --build-dir build-enhanced
```

Use un directorio de build y partidas separados.

## Renderer

El valor por defecto es `opengl`. Si la ventana no se crea o el driver da
problemas:

```sh
./run.sh --renderer software
```

Vulkan no se ofrece en esta build; compila como stub de software.

## Headless y debug (solo diagnóstico)

```sh
./run.sh --headless --debug-port 4370
```

`--headless` y el servidor de debug son para diagnóstico, no para juego
normal. No exponga el puerto de debug a redes no confiables.

## Rendimiento

No hay garantía de rendimiento. Los conteos de frames en headless no
sustituyen al gameplay limitado por vsync, y la paridad de frames sigue
pendiente. Véase [STATUS_AND_FAQ.md](STATUS_AND_FAQ.md).
