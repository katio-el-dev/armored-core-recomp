[English](../KBM_CONTROLS.md) | **Español**

# Controles de teclado y mouse (opcional, cuarto perfil)

Este es un cuarto perfil opcional: **True Analogs** (parche de terceros de
VanLaser), el plugin de gatillos estilo AC6 y un plugin local de apuntado con
mouse relativo. Reutiliza el mismo EXE parcheado y el mismo C generado que los
perfiles True Analogs y AC6; el build stock no se toca.

El parche y el disco/EXE parcheados no se distribuyen. Los plugins y la
plantilla de teclas de este repositorio son MIT.

> **Estado de desarrollo:** este perfil y el proyecto están en desarrollo
> activo, construidos con agentes de IA bajo revisión humana. Espere cambios.

## Estado (2026-12-09)

- **Confirmado por el usuario** (2026-12-09): la captura del mouse se mantiene
  al sostener LMB y mover cámara/controles; el cursor ya no pasa al escritorio.
  Space (tap + mantener) dispara el vuelo/doble boost de forma fiable.
- Build: `bootstrap-kbm-controls.sh` compila y reutiliza
  `generated-trueanalogs/`; el arranque headless llega a `game_entry` en el
  frame 98 con P1 en teclado y un mando aparcado en P2 (`p2_device = "auto"`).
- El mouse está integrado en `local.ac6-controls.pad` mediante modo relativo de
  SDL (sin política local de mouse ni rect de ventana). El clic de captura se
  consume; Escape o la pérdida de foco liberan; los menús quedan neutros.
- El doble boost es un macro de VBlank: tap de Cross de 2 frames, gap de 2
  frames y luego Cross mantenido mientras Space esté pulsado (mínimo 4 frames).
- Mapa: LMB disparo, RMB blade, LShift boost/dash, R cambio de arma, Space doble
  boost + mantener. Todo es remapeable en `keybinds.ini`.
- Las ejecuciones en ventana llegaron al gameplay con 0 instrucciones sin
  soporte y 0 break vectors; la rama sigue siendo experimental.

## Requisitos

- Un disco parcheado con True Analogs preparado desde su propio volcado. Véase
  [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- Linux x86-64, los mismos requisitos que el build stock.
- Teclado y mouse. No hace falta mando; este perfil está pensado para el
  asiento de teclado, no para un control físico.
- P1 debe presentarse como DualShock analógico: `config/kbm-controls.toml` fija
  `default_mode = "analog"` y `lock_mode = true`. El dispositivo P1 por defecto
  del runtime es el teclado. Si el lanzador pregunta, elija **Keyboard**.
- El perfil mantiene P1 en el teclado y aparca un mando conectado en el asiento
  P2 sin usar (`p1_device = "keyboard"`, `p2_device = "auto"`), para que el
  mando no tome el stick derecho ni bloquee la captura del mouse. Un
  `settings.toml` guardado sigue anulando estos valores: elija Keyboard para P1
  y Auto/none para P2 en el lanzador si hace falta.

## Compilar

```sh
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
```

Reutiliza `generated-trueanalogs/` (mismo EXE parcheado), construye
`build-kbm-controls/` e instala `config/kbm-keybinds.ini` como
`build-kbm-controls/keybinds.ini` **solo si ese archivo no existe**. Borre
`build-kbm-controls/keybinds.ini` para reinstalar el layout KBM.

## Ejecutar

```sh
./run-kbm-controls.sh
```

El lanzador se omite por defecto. Use `--launcher` para mostrarlo. El script
acepta `--disc`, `--build-dir` y los flags del runtime de
[RUNNING.md](RUNNING.md#flags-de-ejecucion); `-h`/`--help` imprime su uso.

El lanzador también exporta `PSX_WS_ASPECT` (por defecto `4:3`) para el
plugin opcional de widescreen: en PSX el aspecto de display lo posee el mod,
y `4:3` conserva el comportamiento de v0.5.0. Use `PSX_WS_ASPECT=16:9` para
optar a la vista ancha experimental. El perfil widescreen es **3D-only** en
v1: el HUD y los menús 2D son una limitación conocida. Véase
[WIDESCREEN.md](WIDESCREEN.md).

## Mapeo

| Entrada | Entrada PSX | Acción |
|---|---|---|
| Flechas | D-pad | Menús y respaldo |
| W / A / S / D | Stick izquierdo | Mover y strafe |
| Mouse | Stick derecho | Giro/pitch de cámara |
| LMB | R2 → Square (plugin AC6) | FIRE |
| RMB | R1 → Circle (plugin AC6) | BLADE / cuerpo a cuerpo |
| LShift | L2 → Cross (plugin AC6) | BOOST / dash |
| R | L1 → Triangle (plugin AC6) | CAMBIAR ARMA |
| MMB | — | Libre; asígnelo en `keybinds.ini` si quiere |
| Espacio | Cross (menús) / L3 (combate) | Confirmar en menús; doble boost + mantener en combate |
| Retroceso | Circle | Cancelar / blade alternativo |
| Z | Square | Disparo alternativo |
| V | Triangle | Cambio alternativo |
| Return | Start | Inicio / pausa |
| Right Shift | Select | Select |
| Escape | host | Liberar captura del mouse |

Solo jugador 1. Las flechas quedan en el D-pad porque los menús del juego leen
el D-pad, no los sticks; WASD mueve el stick izquierdo durante el gameplay. Los
bindings del stick derecho quedan deliberadamente en `None`: el plugin de mouse
los controla, y una pulsación nativa del stick derecho libera la captura.

El plugin AC6 traduce R1/L1/L2/R2 a botones de cara del juego; `keybinds.ini`
elige qué tecla o botón del mouse los pulsa. Para cambiar una acción, edite las
líneas `l1`/`l2`/`r1`/`r2` de `build-kbm-controls/keybinds.ini` y reinicie, o
use la página Controls del lanzador. Para el doble boost, edite `l3` (y
mantenga `cross` en la misma tecla si también quiere confirmar menús). El
bootstrap nunca sobrescribe un archivo existente; bórrelo para reinstalar la
plantilla.

## Captura del mouse

- El **primer LMB en la ventana del juego** captura el puntero en modo relativo;
  SDL lo oculta y lo confina mientras esté capturado. Un clic que solo enfoque
  la ventana puede no capturar; vuelva a hacer clic si el cursor sigue visible.
- En combate el mouse capturado mueve la cámara; los menús y el demo de
  atracción conservan el pad stock y un stick derecho neutro, así que el
  puntero queda capturado pero nada se mueve.
- Tras la captura, LMB dispara, RMB usa el blade, LShift hace boost y R cambia
  de arma. El clic que adquiere la captura se consume y no dispara.
- **Escape** libera la captura relativa. La pérdida de foco y un menú del host
  también la liberan.
- La captura persiste entre menús, cinemáticas y Start mientras la salida está
  suspendida, así que volver al combate no exige otro clic.

Si libera la captura, el siguiente LMB vuelve a capturar y no dispara; púlselo
otra vez para disparar.

## Doble boost (Espacio)

El lanzador KBM exporta `PSX_KBM_DOUBLE_BOOST=1`; el plugin AC6 vigila la
entrada virtual L3 en combate. Espacio está enlazado dos veces en
`keybinds.ini`: `cross` mantiene el confirm de menús y `l3` es la entrada del
macro.

En combate, la entrada de vuelo del juego es "boost dos veces y mantener el
segundo pulso". Una sola pulsación de Espacio hace exactamente eso:

- 2 frames: Cross pulsado (primer toque)
- 2 frames: Cross liberado
- después: Cross pulsado y **mantenido mientras Espacio esté pulsado**

Si suelta Espacio antes, el segundo pulso dura como mínimo
`PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` (4 frames por defecto). Suelte Espacio para
detener el boost mantenido. El Cross directo de la misma tecla se suprime; el
macro está inactivo en menús, así que Espacio conserva su binding Cross y
confirma.

El timing es configurable en frames del guest:

| Variable | Valor por defecto | Significado |
|---|---|---|
| `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` | `2` | Primer toque de Cross |
| `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` | `2` | Liberación entre el toque y el mantenido |
| `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` | `4` | Segundo pulso mínimo; mantener Espacio mantiene Cross |
| `PSX_KBM_DOUBLE_BOOST` | `1` | `0` desactiva el macro |

Ejemplo:

```sh
PSX_KBM_DOUBLE_BOOST_GAP_FRAMES=1 ./run-kbm-controls.sh
```

Para remapearlo, cambie `l3`; mantenga `cross` en la misma tecla si quiere que
el mismo botón confirme menús.

## Sensibilidad

El plugin lee estas variables de entorno al activarse:

| Variable | Valor por defecto | Significado |
|---|---|---|
| `PSX_KBM_MOUSE_SENS` | `0.01` | Unidades de stick por cuenta del mouse |
| `PSX_KBM_MOUSE_TAU_MS` | `120` | Constante de decaimiento en milisegundos |
| `PSX_KBM_MOUSE_INVERT_Y` | `0` | `1` invierte la mirada vertical |

Ejemplo:

```sh
PSX_KBM_MOUSE_SENS=0.02 ./run-kbm-controls.sh
PSX_KBM_MOUSE_SENS=0.005 PSX_KBM_MOUSE_TAU_MS=200 ./run-kbm-controls.sh
```

La línea de activación informa los valores efectivos:

```
psxrecomp: KBM mouse look active (integrated; sens=0.010 tau=120ms)
```

## Lo que no hace

- No es free-look: el stick derecho de True Analogs modula giro/pitch, no es
  una cámara libre ni un apuntado absoluto.
- Sin soporte de mando en este perfil. Use el perfil True Analogs o AC6 para un
  control físico.
- Solo P1; solo offline; las repeticiones grabadas quedan rotas por el parche
  True Analogs.
- El detector de combate es la misma firma/temporizador que usa el plugin AC6.
  Garaje y arena no están verificados; ante la duda los plugins devuelven el
  pad stock.
- Sin armas izquierda/derecha separadas, quick boost, assault boost ni weapon
  bays.
- El doble boost es un macro fijo de dos pulsos, no una acción separada del
  juego; su timing puede necesitar ajuste en otros builds o parches.
- El HUD conserva los botones PSX; el plugin no reescribe el keymap interno del
  juego.

## Apéndice técnico

### Plugins

- `src/ac6_controls.c` — gatillos estilo AC6 más mouse KBM integrado;
  `local.ac6-controls.pad`.
- `src/widescreen_mode.c` — el aspecto de display fijo propiedad del mod
  (`local.widescreen.aspect`); véase [WIDESCREEN.md](WIDESCREEN.md).
- Manifiesto: `mods/kbm-controls/packages/local.kbm-controls/1.0.0/manifest.toml`.
- El build pasa esa fuente por `PSX_EXTRA_SOURCES` y el árbol de paquetes por
  `PSX_PRELOADED_MODS`.

### Mouse integrado

`src/ac6_controls.c` gestiona la captura y el muestreo relativo en el pad
transform cuando `PSX_KBM_MOUSE=1` (el lanzador KBM lo exporta):

- el primer LMB en la ventana enfocada llama a
  `SDL_SetWindowRelativeMouseMode(true)`; el R2/Square de ese clic se suprimen
  para que no dispare;
- `SDL_GetRelativeMouseState` alimenta una deflexión del stick derecho con
  decaimiento (`PSX_KBM_MOUSE_SENS`, `_TAU_MS`, `_INVERT_Y`);
- Escape o la pérdida de foco liberan la captura; los menús emiten stick
  derecho neutro;
- no se usa la política local de mouse ni el rect de ventana. Así se evitan los
  resets por timestamps de eventos que tiraban la captura con movimiento
  rápido.

El plugin nunca escribe RAM del juego.

### Doble boost

`src/ac6_controls.c` lee `PSX_KBM_DOUBLE_BOOST` al activarse; el script de
lanzamiento KBM lo exporta como `1`, y el perfil AC6 no lo define. En combate,
una pulsación de la entrada virtual L3 pide un macro que avanza una vez por
VBlank del guest:

- primer toque: `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` (2 frames por defecto)
- separación: `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` (2 frames por defecto)
- segundo pulso: mantenido mientras L3/Espacio esté pulsado, con un mínimo de
  `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` frames (4 por defecto)
- suelte Espacio para liberar Cross

El Cross directo de la misma tecla se suprime, así que Espacio no envía además
un boost simple. `keybinds.ini` enlaza `cross = Space` para confirmar menús y
`l3 = Space` para el macro; el plugin está inactivo en menús.

### Teclas

`config/kbm-keybinds.ini` es el layout recomendado. El runtime lee
`keybinds.ini` junto al ejecutable; el bootstrap copia la plantilla solo si el
directorio de build aún no tiene archivo. La página Controls del lanzador puede
redefinir los mismos valores en vivo.

## Legal

El PPF True Analogs, el disco/EXE parcheados y las salidas generadas/build son
de terceros/derivadas y no se distribuyen. Las fuentes de los plugins de este
repo son MIT. Véase [LEGAL.md](LEGAL.md) y [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
