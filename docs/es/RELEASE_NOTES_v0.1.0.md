[English](../RELEASE_NOTES_v0.1.0.md) | **Español**

# v0.1.0 — bring-up temprano

Release **solo de código fuente**. **No se incluye ningún dato del juego.**
Necesita su propio volcado de Armored Core (USA) (SCUS-94182).

## Qué funciona

- Compila desde su propio `.chd`, `.cue` + `.bin` o `.iso`.
- Verificado en Linux x86-64: arranque, OpenBIOS (LLE), splash, intro, demo y
  pantalla de título.
- El C generado es reproducible byte a byte desde el mismo volcado.
- Un clon limpio compila y arranca con los submódulos fijados.

## Aún no verificado

- Paridad determinista de frames contra un emulador de referencia.
- Gameplay completo, partidas entre sesiones, sesiones largas.
- Mandos y el perfil `ENHANCED`.
- Windows, macOS, WSL y Steam Deck.

## Instalación

```sh
git clone --recursive https://github.com/katio-el-dev/armored-core-recomp.git
cd armored-core-recomp
./bootstrap.sh --disc "/ruta/Armored Core (USA).chd"
./run.sh
```

## Legal

Proyecto fan no oficial, no afiliado a FromSoftware ni a Sony. No se
distribuye código, assets, audio, texturas, BIOS ni imágenes del juego. No
redistribuya `generated/` ni builds.
