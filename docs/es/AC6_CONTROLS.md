[English](../AC6_CONTROLS.md) | **Español**

# Controles estilo AC6 (opcional, tercer perfil)

Perfil opcional: **True Analogs** (parche de terceros de VanLaser) más un
plugin pequeño de runtime que traduce los gatillos físicos a acciones de AC1.

El parche y el disco/EXE parcheados no se distribuyen. El plugin es MIT y vive
en este repositorio (`src/ac6_controls.c`).

> **Estado de desarrollo:** este perfil y el proyecto están en desarrollo
> activo, construidos con agentes de IA bajo revisión humana. Espere cambios.

Para teclado y mouse, véase [KBM_CONTROLS.md](KBM_CONTROLS.md). El perfil AC6
está pensado para mando; el perfil KBM añade apuntado con mouse y layout WASD
sobre el mismo plugin de gatillos.

## Requisitos

- Un disco parcheado True Analogs preparado desde su propio volcado. Véase
  [TRUE_ANALOGS.md](TRUE_ANALOGS.md).
- Un mando compatible con DualShock. El parser parcheado rechaza paquetes
  digitales.
- Los mismos requisitos de Linux x86-64 que el build stock.

## Compilar

```sh
./bootstrap-ac6-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
```

Reutiliza `generated-trueanalogs/` (mismo EXE parcheado) y compila en
`build-ac6-controls/`. Los builds stock y True Analogs no se tocan.

## Ejecutar

```sh
./run-ac6-controls.sh
```

Puede aparecer el launcher para mapear el mando. El plugin AC6 está activo por
defecto; desactive **AC6-style triggers** en Mods para volver al pad True
Analogs stock.

`run-ac6-controls.sh` acepta `--disc`, `--build-dir` y las flags del runtime
de [RUNNING.md](RUNNING.md#flags-de-ejecucion); `-h`/`--help` imprime la
ayuda.

## Mapeo

| Entrada | Botón invitado | Acción AC1 |
|---|---|---|
| RT / R2 | Square | FIRE WEAPON |
| LT / L2 | Cross | BOOST |
| R1 | Circle | ACTION/SWORD (blade) |
| L1 | Triangle | CHANGE WEAPON |
| Palo izquierdo | — | mover/strafe (True Analogs) |
| Palo derecho | — | cámara (True Analogs) |
| D-pad, botones de cara, Start/Select | — | sin cambios |

Solo jugador 1. En menús y en el demo de atracción el plugin no hace nada: el
pad stock pasa intacto. L2/R2 se liberan en combate para que los gatillos no
pulsen también LOOK UP/DOWN.

## Lo que no hace

- No hay armas izquierda/derecha separadas: AC1 tiene un FIRE, un blade, un
  boost y un cambio.
- No hay hard/soft lock, quick boost, assault boost ni weapon bays.
- El palo izquierdo es de 8 direcciones con umbral, no proporcional.
- El HUD mantiene los botones PSX; el plugin no reescribe el keymap.

## Limitaciones

- Solo offline; el build parcheado no es compatible con netplay.
- Las repeticiones grabadas quedan rotas por el parche True Analogs.
- La compatibilidad de partidas con el build stock no está probada.
- La detección de combate se validó en una misión stock; garaje/arena no.
- Solo P1; P2 mantiene el esquema stock.

## Apéndice técnico

### Parser de pad

- El parser stock en `0x80016A3C` acepta paquetes digitales
  (`byte1 & 0xF0 == 0x40`).
- True Analogs cambia la comprobación a `byte1 & 0xD0 == 0x50`, aceptando solo
  DualShock analógico (`0x73`). Si el pad cae a digital, ningún botón llega al
  juego. El plugin mantiene `type = DUALSHOCK`.
- El paquete crudo está en `0x8005A268`; RX/RY/LX/LY en
  `0x8005A26C..0x8005A26F`.

### Detección de combate

- Firma del poll en `0x80079524`: `0x27BDFFE8`, `0xAFB00010`, `0x3C108004`.
- El timer de gameplay en `0x801A5DC4` debe ser distinto de cero.
- Los menús y el demo de atracción no cumplen ambas condiciones. Ante la duda,
  el plugin devuelve el pad stock (fallo seguro hacia menú).

### Plugin

- `src/ac6_controls.c`; manifest en
  `mods/ac6-controls/packages/local.ac6-controls/1.0.0/manifest.toml`.
- Usa `psx_mod_set_pad_transform(0, ...)` de
  `psxrecomp/runtime/include/mod_plugins.h`; no escribe RAM del juego.
- Umbral de gatillo: pulsa por encima de 96, suelta por debajo de 64
  (histéresis).
- El strafe de L1/R1 se suprime en combate; el palo izquierdo hace el strafe.

### Nota sobre el keymap

AC1 tiene un solo keymap de combate de 12 acciones; los menús leen el pad
crudo. La pantalla `CONTROL CONFIG` no ofrece L1/L2/R1/R2, así que el plugin
pulsa botones de cara estándar en vez de reescribir el keymap. Si cambia el
keymap interno, la salida del plugin cambia con él.

## Legal

El PPF de True Analogs, el disco parcheado, el EXE parcheado y las salidas
generadas/compiladas son de terceros/derivadas y no se distribuyen. El plugin
de este repositorio es MIT. Véase [LEGAL.md](LEGAL.md) y
[TRUE_ANALOGS.md](TRUE_ANALOGS.md).
