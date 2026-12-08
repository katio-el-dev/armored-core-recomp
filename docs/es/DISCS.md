[English](../DISCS.md) | **Español**

# Formatos de disco y verificación

Solo se soporta **Armored Core (USA)**, serial **SCUS-94182**. El repositorio
no incluye el disco; `bootstrap.sh` lee su propio volcado localmente.

## Entradas soportadas

| Entrada | Verificación | Notas |
|---|---|---|
| `.chd` (recomendado) | libchdr decodifica el track; los digests se comparan con `prepare_disc.known_*` | debe ser un CHD de CD raw; un CHD hecho desde un ISO cocido no coincidirá |
| `.cue` + `.bin` | se hashea el primer track BINARY y se compara | conserve todos los BIN referenciados por el CUE; no renombre los tracks |
| `.iso` (2048) | se normaliza a MODE2/2352; se comprueba el SHA-1 del EXE de arranque | el ECC se pone a cero y las pistas de audio no existen |
| `.bin` solo | se hashea el track 2352 y se compara | es preferible un CUE |

Los hashes de `game.toml` son del **track de datos decodificado**
(MODE2/2352), no del contenedor `.chd`. No compare `sha1sum file.chd` con
ellos.

## Verificar primero

```sh
python3 psxrecomp/psxrecomp_cli.py verify-disc \
  --config game.toml \
  --disc "/ruta/Armored Core (USA).chd"
```

Códigos de salida: 0 OK, 1 runtime, 2 uso, 3 fallo de verificación del disco.

## Qué significan los números

`prepare_disc.known_*` en `game.toml` contiene los digests de Redump para el
track de datos USA:

- tamaño `524759424`
- md5 `9a1e568c12e921ec51fd65dbe8ed8c53`
- sha1 `13ca2ba5279ddf6cef410bea1d2184d5afb1c284`
- crc32 `f0e0806d`

Para un CHD, la herramienta lee el track descomprimido a través de libchdr y
hashea eso, así que el digest del contenedor es irrelevante. Para un CUE/BIN,
hashea el primer track BINARY. Para un ISO, la conversión no puede coincidir
con esos digests (ECC a cero), así que la identidad se comprueba contra el EXE
de arranque extraído (`SCUS_941.82`, SHA-1
`ee884a2cb3ce30bc13255142fecd5a2f02ba04ad`).

## Si la verificación falla

1. Confirme la región: solo USA, SCUS-94182.
2. Confirme que el volcado no es una imagen cocida/recortada.
3. Para CUE+BIN, confirme que el CUE apunta a los BIN existentes y que están
   todas las pistas.
4. Vuelva a volcar si los hashes se acercan pero no son iguales.
5. No use `--skip-hash-check` para forzar un volcado incorrecto.
   `bootstrap.sh` lo usa solo internamente para la ruta ISO, después de la
   comprobación del EXE de arranque.

## Advertencia sobre ISO

Un ISO cocido se acepta por comodidad, no por preservación. La conversión:

- reconstruye sectores MODE2/2352 con sync/header/subheader/EDC,
- pone el ECC a cero,
- no puede transportar pistas CDDA.

Use CHD o CUE+BIN para un volcado fiel.

## Rutas con espacios

Cite siempre:

```sh
./bootstrap.sh --disc "/home/me/Roms/Armored Core (USA).chd"
```

## Dónde va el disco

`bootstrap.sh` prepara la imagen de trabajo en `disc/`, que está ignorado por
git. No lo commitee. El volcado original nunca se modifica.
