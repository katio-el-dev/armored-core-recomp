[English](../STATUS_AND_FAQ.md) | **Español**

# Estado y FAQ

## Verificado en este corte

- Arranque, OpenBIOS (LLE), splash, intro, demo y pantalla de título en Linux
  x86-64.
- El mismo C de `generated/` es reproducible byte a byte desde el mismo
  volcado.
- Un clon limpio desde GitHub compila y arranca con los submódulos fijados.
- El EXE de arranque y los digests del disco coinciden con la revisión retail
  USA.

## Aún no verificado

- Paridad determinista de frames contra un emulador de referencia.
- Gameplay completo (misiones, menús, partidas entre sesiones).
- Sesiones largas y rendimiento con vsync.
- Mandos y el perfil `ENHANCED`.
- Windows, macOS, WSL y Steam Deck.

Esto es un bring-up temprano, no un port terminado. Espere asperezas.

## Desarrollo

Este proyecto se desarrolla con agentes de IA bajo revisión humana y está en
desarrollo activo. La lista verificada de arriba es la superficie estable
actual; el resto puede cambiar sin aviso.

## FAQ

**¿Necesito una BIOS?**
No. OpenBIOS se copia y se usa por defecto. Una BIOS retail es opcional y
nunca se distribuye.

**¿Puedo usar un ISO?**
Sí, pero se normaliza a MODE2/2352, el ECC se pone a cero y se pierden las
pistas de audio. Use CHD o CUE+BIN para un volcado fiel.

**¿Por qué compila?**
El código recompilado del juego es una obra derivada de su propio disco.
Distribuirlo sería distribuir el código del juego. La compilación ocurre en su
máquina.

**¿Dónde están las partidas?**
`build/saves/` por defecto. Use `--memcard-dir` para un directorio aislado.

**¿Por qué no hay launcher?**
`run.sh` pasa `--no-launcher` para arrancar directo. El launcher del framework
existe, pero no forma parte del flujo verificado en este corte. Puede lanzar
`build/Armored_Core_Recompiled --launcher` manualmente para ajustes.

**¿Debo usar ENHANCED?**
No, salvo que esté probando. `REFERENCE` es el perfil por defecto y el
verificado.

**¿Qué rendimiento debo esperar?**
Ninguna garantía. Los conteos de frames en headless no son una métrica de
gameplay, y la paridad está pendiente.

**¿Puedo compartir mi build?**
No. `generated/` y el binario contienen una traducción del juego; comparta el
repositorio fuente y deje que cada usuario compile desde su propio volcado.

**¿Cómo reporto un bug?**
Use la plantilla de issue. Incluya commit, submódulos, SO, comando, fase,
error exacto y un run report revisado. Nunca adjunte el disco, la BIOS, las
partidas ni `generated/`.
