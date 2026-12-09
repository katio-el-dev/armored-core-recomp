[English](../TRUE_ANALOGS.md) | **Español**

# True Analogs (opcional)

Build opcional basado en el **parche PPF True Analogs de VanLaser**, de
terceros, para Armored Core (USA), SCUS-94182.

**El parche y el disco/EXE parcheados no se distribuyen con este repositorio.**
Obtenga el parche de su autor, aplíquelo a una copia de su propio Track 01
volcado legalmente y conserve el original intacto.

> **Estado de desarrollo:** este perfil y el proyecto están en desarrollo
> activo, construidos con agentes de IA bajo revisión humana. Espere cambios.

## Qué hace el parche

- Solo jugador 1.
- Stick izquierdo: movimiento y strafe. Stick derecho: cámara y apuntado.
- Los botones de cara quedan liberados del control de cámara.
- Es un parche de disco/EXE, no una opción del runtime: el EXE parcheado se
  recompila.
- El perfil stock requiere un mando compatible con DualShock. El perfil
  opcional `kbm-controls` aporta direcciones de stick por teclado y apuntado
  con mouse; véase [KBM_CONTROLS.md](KBM_CONTROLS.md).

## Limitaciones conocidas

- Solo jugador 1.
- Las repeticiones grabadas quedan rotas por el parche.
- Solo offline.
- La compatibilidad de partidas con el build stock no se probó.
- La cámara se confirmó en la prueba original; el movimiento/strafe no se
  validó de forma independiente.
- La revisión verificada es VanLaser v1.53. Otras versiones pueden funcionar,
  pero no están verificadas.

## Fuente y creditos

El PPF True Analogs es de **VanLaser**. Repositorio fuente:
<https://github.com/VanLaser/analog-controls-for-armored-core-ps2>

- Pack: `Armored-Core-PS1-enhancements-VanLaser-v1.53.zip`
- Archivo: `AC1/AC1-USA-SCUS-94182-True-Analogs-Patch-VanLaser.ppf`
- SHA-256: `00cb11f5ea805cf6272c327dbaa0b96268dcd403a869230f9e40fa8509332156`
- Formato: PPF3, block check `0x9320`, 5.677 bytes
- El pack también incluye USA reprint (SLUS-01323), Japón (SLPS-00900),
  Europa (SCES-00842), variantes invertidas y parches AC1-PP/MoA.

Este proyecto no aloja ni espeja el PPF. Obténgalo del repositorio del autor y
aplíquelo a una copia de su propio Track 01. Respete sus términos.

## Preparar el disco parcheado

1. Vuelque su propio Track 01 de Armored Core (USA).
2. Obtenga el PPF True Analogs para SCUS-94182 del repositorio de VanLaser
   (véase [Fuente y creditos](#fuente-y-creditos)).
3. Aplique el PPF a una **copia** del Track 01. El block check PPF3 está en
   `0x9320`; debe coincidir con el original antes de parchear.
4. Mantenga juntos el `.cue` y el `.bin` parcheados.

Este proyecto no aloja ni espeja el parche; está disponible en el repositorio
del autor. Respete sus términos.

## Compilar

```sh
./bootstrap-true-analogs.sh --disc "/ruta/Armored Core (USA) [TrueAnalogs].cue"
```

Esto crea tres directorios separados, ignorados por git:

- `disc/trueanalogs/` — imagen de trabajo parcheada
- `generated-trueanalogs/` — traducción a C separada
- `build-trueanalogs/` — runtime separado

El `generated/` y el `build/` stock no se tocan. El script comprueba el EXE
parcheado extraído contra el SHA-256 conocido de v1.53 y avisa si difiere.

## Ejecutar

```sh
./run-true-analogs.sh
```

Puede aparecer el launcher para mapear el mando. Asegúrese de que el disco
seleccionado sea el cue parcheado `[TrueAnalogs]`. La config fuerza el modo
analógico y lo bloquea; el parche solo afecta al jugador 1.

Variantes útiles:

```sh
./run-true-analogs.sh --disc "/ruta/parcheado.cue"
./run-true-analogs.sh --build-dir build-trueanalogs
./run-true-analogs.sh --launcher
```

El script acepta las mismas flags de ejecución que el script stock; véase
[RUNNING.md](RUNNING.md#flags-de-ejecucion). `-h`/`--help` imprime la ayuda.

## No mezclar builds

| | Stock | True Analogs |
|---|---|---|
| Compilar | `./bootstrap.sh` | `./bootstrap-true-analogs.sh` |
| Ejecutar | `./run.sh` | `./run-true-analogs.sh` |
| C generado | `generated/` | `generated-trueanalogs/` |
| Runtime | `build/` | `build-trueanalogs/` |
| Control | `default_mode = "digital"` | `default_mode = "analog"`, bloqueado |

No copie `generated/` entre ambos. Haga copia de las partidas antes de probar
el build parcheado; la compatibilidad no está verificada.

## Legal

El PPF, el disco parcheado, el EXE parcheado, `generated-trueanalogs/` y
`build-trueanalogs/` no forman parte de este repositorio y no deben
redistribuirse. El proyecto solo proporciona scripts y documentación. El
parche es de terceros; siga los términos de su autor.
