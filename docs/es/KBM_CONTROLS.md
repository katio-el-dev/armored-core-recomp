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

## Estado (2026-12-08)

- Build: `bootstrap-kbm-controls.sh` compila y reutiliza
  `generated-trueanalogs/`.
- Arranque headless: `local.ac6-controls.pad` y `local.kbm-controls.mouse` se
  activan; P1 reporta `type=1` (DualShock) y `analog=true`; el juego llega a
  `game_entry` en el frame 98.
- P1 permanece en el teclado y un mando conectado queda aparcado en P2
  (`p2_device = "auto"`).
- Última ejecución en ventana: 11208 frames, salida por cierre de ventana,
  59,28 % nativo, 0 instrucciones sin soporte y 0 break vectors. El estado del
  pad en debug mostró la política de mouse moviendo el stick derecho de P1
  mientras el mando de P2 permanecía centrado.
- El replay ejercitó disparo (Square), blade (Circle), boost (Cross), mouse
  look, movimiento WASD, cambio de arma (Triangle/R) y L3 (Espacio). El macro
  de Espacio produjo pares de Cross separados unos cuatro frames (por ejemplo
  frames 4722/4726 y 4778/4782).
- La captura en cualquier pantalla y el macro de doble boost están en este run;
  falta confirmar si el doble boost dispara el vuelo y validar la sensación de
  cámara.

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
| Espacio | Cross (menús) / L3 (combate) | Confirmar en menús; doble boost / volar en combate |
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

- El puntero queda **confinado a la ventana del juego mientras tenga foco**
  (rect del mouse de SDL), incluso antes de que LMB lo capture para la mirada
  relativa. Esto evita que se escape al escritorio en ventana o borderless.
  Alt-tab o la pérdida de foco libera el confinamiento;
  `PSX_KBM_CONFINE_WINDOW=0` lo desactiva.
- El **primer LMB en la ventana del juego** captura el puntero para la mirada
  relativa; ese clic se consume y no dispara.
- En combate el mouse capturado mueve la cámara; los menús y el demo de
  atracción conservan el pad stock y un stick derecho neutro, así que el
  puntero queda capturado pero nada se mueve.
- Tras la captura, LMB dispara, RMB usa el blade, LShift hace boost y R cambia
  de arma.
- **Escape** libera la captura relativa (el puntero sigue confinado a la
  ventana). La pérdida de foco, un menú del host y una pulsación nativa del
  stick derecho también la liberan.
- La captura persiste entre menús, cinemáticas y Start mientras la salida está
  suspendida, así que volver al combate no exige otro clic.

Si libera la captura, el siguiente LMB vuelve a capturar y no dispara; púlselo
otra vez para disparar.

## Doble boost (Espacio)

El lanzador KBM exporta `PSX_KBM_DOUBLE_BOOST=1`; el plugin AC6 vigila la
entrada virtual L3 en combate. Espacio está enlazado dos veces en
`keybinds.ini`: `cross` mantiene el confirm de menús y `l3` es la entrada del
macro.

En combate, una pulsación de Espacio emite dos pulsos de Cross. Por defecto:
2 frames de primer pulso, 2 frames de separación y 6 frames de segundo pulso
(60 Hz); el macro avanza una vez por VBlank del guest, así que es exacto en
frames y no depende del reloj del host. El segundo pulso es más largo para que
el juego tenga tiempo de registrar el vuelo/flotación. El Cross directo de la
misma tecla se suprime. Suelte y vuelva a pulsar para otro doble boost;
mantener Espacio no lo repite. En menús el plugin está inactivo, así que Espacio
conserva su binding Cross y confirma.

El timing es configurable en frames del guest:

| Variable | Valor por defecto | Significado |
|---|---|---|
| `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` | `2` | Primer pulso de Cross |
| `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` | `2` | Separación entre los dos pulsos |
| `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` | `6` | Segundo pulso de Cross |
| `PSX_KBM_DOUBLE_BOOST` | `1` | `0` desactiva el macro |

Ejemplo:

```sh
PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES=10 ./run-kbm-controls.sh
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
psxrecomp: KBM mouse look active (P1, True Analogs; sens=0.010 tau=120ms)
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

- `src/ac6_controls.c` — gatillos estilo AC6; `local.ac6-controls.pad`.
- `src/mouse_look.c` — apuntado con mouse relativo; `local.kbm-controls.mouse`.
- Manifiesto: `mods/kbm-controls/packages/local.kbm-controls/1.0.0/manifest.toml`.
- El build pasa ambas fuentes por `PSX_EXTRA_SOURCES` y el árbol de paquetes por
  `PSX_PRELOADED_MODS`.

### Política de mouse

`src/mouse_look.c` registra `psx_mod_set_local_mouse_policy()` con:

- `eligible` = la captura se permite en cualquier punto de la ventana del
  juego y confina el puntero a esa ventana mientras tenga foco (rect del mouse
  de SDL, con grab como respaldo), para que el cursor no escape de una sesión
  con ventana o borderless. La política sigue controlando foco, menús del host
  y una pulsación nativa del stick derecho.
- `event` / `sample` = salida solo en combate. Fuera de combate el plugin limpia
  el acumulador y emite el stick derecho neutro; el puntero sigue capturado.
- En combate, `event` acumula `dx/dy` en una deflexión virtual del stick
  derecho; `sample` la decae con `exp(-dt/tau)` y emite
  `rx = 128 + clamp(mx*127)`, `ry = 128 + clamp(my*127)` (0..255).

Activa `psx_mod_set_local_mouse_persistent_capture(1)` y
`psx_mod_set_local_mouse_capture_across_transitions(1)`. El runtime controla la
captura relativa, el orden de eventos y las compuertas del host; el plugin
nunca escribe RAM del juego.

### Doble boost

`src/ac6_controls.c` lee `PSX_KBM_DOUBLE_BOOST` al activarse; el script de
lanzamiento KBM lo exporta como `1`, y el perfil AC6 no lo define. En combate,
una pulsación de la entrada virtual L3 pide un macro que avanza una vez por
VBlank del guest y emite dos pulsos de Cross:

- primer pulso: `PSX_KBM_DOUBLE_BOOST_PRESS_FRAMES` (2 frames por defecto)
- separación: `PSX_KBM_DOUBLE_BOOST_GAP_FRAMES` (2 frames por defecto)
- segundo pulso: `PSX_KBM_DOUBLE_BOOST_HOLD_FRAMES` (6 frames por defecto)
- después: liberado

El Cross directo de la misma tecla se suprime, así que Espacio no envía además
un boost simple. Mantener la tecla no repite el macro; suelte y vuelva a pulsar.
`keybinds.ini` enlaza `cross = Space` para confirmar menús y `l3 = Space` para el
macro; el plugin está inactivo en menús.

### Teclas

`config/kbm-keybinds.ini` es el layout recomendado. El runtime lee
`keybinds.ini` junto al ejecutable; el bootstrap copia la plantilla solo si el
directorio de build aún no tiene archivo. La página Controls del lanzador puede
redefinir los mismos valores en vivo.

## Legal

El PPF True Analogs, el disco/EXE parcheados y las salidas generadas/build son
de terceros/derivadas y no se distribuyen. Las fuentes de los plugins de este
repo son MIT. Véase [LEGAL.md](LEGAL.md) y [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
