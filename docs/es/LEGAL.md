[English](../LEGAL.md) | **Español**

# Legal y licencias

Este es un proyecto fan no oficial. No está afiliado, respaldado ni
patrocinado por FromSoftware, Inc. ni por Sony Interactive Entertainment.

## Qué no se distribuye

- Código del juego, código generado, assets, audio, texturas, fuentes y
  vídeos.
- Imágenes de disco (`.chd`, `.cue`, `.bin`, `.iso`) y volcados de BIOS.
- Partidas guardadas y estado capturado del juego.

`generated/` se produce localmente con `bootstrap.sh` a partir del disco del
usuario y está ignorado por git. Es una obra derivada de ese disco; no lo
redistribuya.

## Licencias

| Componente | Licencia |
|---|---|
| Glue de este repositorio (scripts, configs, docs) | MIT, véase `LICENSE` |
| [psxrecomp](https://github.com/RetroPortingToolKit/psxrecomp) (submódulo) | PolyForm Noncommercial 1.0.0, véase `psxrecomp/LICENSE` |
| [recomp-ui](https://github.com/RetroPortingToolKit/recomp-ui) (submódulo) | MIT, véase `recomp-ui/LICENSE` |
| OpenBIOS (copiado por el framework) | MIT, autores de PCSX-Redux; véase `psxrecomp/bios/OpenBIOS.LICENSE` |

El framework es no comercial. No monetice una distribución que lo incluya sin
revisar su licencia.

## Marcas

“Armored Core” y las marcas relacionadas son marcas de FromSoftware, Inc.
“PlayStation” y “PSX” son marcas de Sony Interactive Entertainment. El nombre
del proyecto es descriptivo; no se usa logo, carátula ni arte del juego.

## Qué puede compartir

- Su propia configuración y scripts.
- Logs redactados y capturas que no contengan assets del juego.
- Pasos para reproducir un bug.
- La URL del repositorio, para que otros compilen desde sus propios volcados.

## Qué no debe compartir

- Discos, BIOS, partidas, `generated/`, `build/` ni `psx_crash.txt`.
- Enlaces a sitios de descarga de ROMs/BIOS.
- Builds modificadas que embeban código o assets del juego.

## Sin garantía

El software se proporciona “tal cual”, sin garantía de ningún tipo. Véase
`LICENSE`.

Este documento no es asesoría legal. Si el proyecto crece, consulte a un
abogado de propiedad intelectual.
