[English](../RELEASE_NOTES_v0.4.0.md) | **Español**

# v0.4.0 — perfil opcional de teclado y mouse

Release **solo de código fuente**. **No se incluye ningún dato del juego.**
Necesita su propio volcado de Armored Core (USA) (SCUS-94182). Este perfil
además requiere el disco parcheado con **True Analogs**, un parche de terceros.

## Añadido

- Cuarto perfil opcional: **`kbm-controls`**, sobre True Analogs. Combina el
  parche True Analogs, el plugin de gatillos estilo AC6 y una mirada con mouse
  integrada en `local.ac6-controls.pad`.
- Mouse: modo relativo de SDL; el primer LMB captura el puntero; el clic de
  captura se consume (máximo 100 ms); Escape o la pérdida de foco liberan la
  captura; los menús emiten un stick derecho neutro. No usa la política local
  de mouse del framework ni un rect de ventana.
- Doble boost: Space hace un tap de Cross (2 frames), lo libera durante un gap
  (2 frames) y luego mantiene Cross mientras Space esté pulsado (mínimo 4
  frames). Liberar Space corta la pulsación mantenida.
- `bootstrap-kbm-controls.sh`, `run-kbm-controls.sh`,
  `config/kbm-controls.toml`, `config/kbm-keybinds.ini` y el manifest de
  `mods/kbm-controls/`.
- Documentación bilingüe: `docs/KBM_CONTROLS.md` y
  `docs/es/KBM_CONTROLS.md`.

## Mapeo

| Entrada | Acción |
|---|---|
| LMB | Disparo |
| RMB | Blade / melee |
| LShift | Boost / dash |
| R | Cambio de arma |
| Space | Doble boost + mantener |
| W / A / S / D | Mover / desplazarse |
| Mouse | Giro y inclinación de cámara |
| Flechas | Menús |
| MMB | Libre (asígnelo en `keybinds.ini` si quiere) |
| Escape | Liberar la captura del mouse |

P1 usa el teclado; un mando conectado queda aparcado en P2
(`p2_device = "auto"`) para que no tome el stick derecho ni bloquee la captura
del mouse.

## Verificado

- El build compila y reutiliza `generated-trueanalogs/` (mismo EXE parcheado).
- El arranque headless alcanza `game_entry` en el frame 98;
  `local.ac6-controls.pad` está activo y P1 presenta un DualShock analógico.
- En ventana, confirmado por el usuario: la captura del mouse se mantiene
  mientras se sostiene LMB y se mueve la cámara/los controles; Space (tap +
  mantener) dispara el vuelo/doble boost; 0 instrucciones sin soporte y 0 break
  vectors en los runs de prueba.
- Último run representativo de KBM: ~61,5 % nativo / ~38,5 % interpretado. Es
  el **reparto de instrucciones en runtime**, no paridad de frames ni cobertura
  estática; `overlay_loader.loads=0` en ese run.

## Aún no verificado

- Paridad determinista de frames, gameplay completo, partidas entre sesiones,
  sesiones largas.
- Garaje/arena; mandos distintos al de referencia; `ENHANCED`; Windows, macOS,
  WSL y Steam Deck.
- Sin free-look, sin armas separadas izquierda/derecha y sin quick boost. Este
  perfil es experimental.

## Instalación (KBM)

```sh
./bootstrap-kbm-controls.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
./run-kbm-controls.sh
```

El parche True Analogs es de terceros y no se distribuye; prepárelo desde su
propio disco. Los perfiles stock, True Analogs y AC6 no cambian.

## Legal

Proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. El PPF
de True Analogs y el disco/EXE parcheados no los distribuye este proyecto. El
plugin de controles AC6 es MIT. No redistribuya `generated/`,
`generated-trueanalogs/` ni builds.

## Enlaces

- [Controles de teclado y mouse](KBM_CONTROLS.md)
- [True Analogs (opcional)](TRUE_ANALOGS.md)
- [Legal y licencias](LEGAL.md)
