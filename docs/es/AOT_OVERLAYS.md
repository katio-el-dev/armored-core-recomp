[English](../AOT_OVERLAYS.md) | **Español**

# Overlays nativos AOT — ingeniería inversa del cargador y build estático

Este documento recoge la ingeniería inversa del cargador de FDAT de Armored
Core (USA) SCUS-94182 y el build de overlay estático de la fase B que se
deriva de ella (tareas T-01 a T-05 del plan y la revisión D-6 de T-06/T-08).

**§1–§6 son la evidencia de la fase A.** **§7 describe el build de la fase
B**: el generador de nivel de proyecto que convierte la tabla de RE en código
nativo de overlay y el flag de CMake que lo enlaza.

Aquí y en el repositorio solo hay metadatos: offsets, tamaños, hashes y
direcciones. No se commitea ni un byte del juego.

---

## 1. El contenedor

| Dato | Valor |
|---|---|
| Fichero | `GG/COM/FDAT.T` (ISO9660) |
| Tamaño | `0x19AB000` (26 914 816 B) |
| Tabla de miembros | `u16 count` = **205**, luego `205 × {u16 sector_ini, u16 sector_fin}`, sectores de 2048 bytes |
| Miembros no vacíos | **62** |
| Payload de los 62 miembros | `0x21D000` (2 215 936 B, ≈ 2,2 MB) |
| Miembro mayor | `0x46000` (286 720 B, miembro 101) |
| Último `sector_fin` | `0x3356` = tamaño del contenedor / 2048 |
| Miembro 100 | sectores `0x3031`–`0x30BB` → offset `0x1818800`, `0x45000` B |
| Miembro 101 | sectores `0x31C4`–`0x3250` → offset `0x18E2000`, `0x46000` B |

El payload del miembro *i* es el rango de bytes
`[sector_ini × 2048, sector_fin × 2048)` del contenedor. El contenedor contiene
más de lo que la tabla describe: el 94 % de sus bytes está en los huecos
entre miembros, y esos huecos llevan los scripts de misión y los datos del
HUD que el juego también carga en RAM (véase §4).

Disco usado para todo el análisis (PPF True Analogs v1.53, track de datos):

| Digest | Valor |
|---|---|
| SHA-1 | `40e3843a251ef75db90745d507623edb44b11d4d` |
| MD5 | `5b882972164065d8f72bd8a0c64f2fc0` |
| SHA-256 del EXE de arranque | `e7fe7b20b8b385b6372764798dac8f14185d5a51db5cbef94104265c1ecb47f9` |

Todo se reproduce con:

```sh
python3 tools/author_aot_profile.py scan \
  --disc "<tu .cue de True Analogs>" --jal-fit \
  --exe "<tu SCUS_941.82>" \
  --capture build-trueanalogs/overlay_captures.json \
  --capture build-kbm-controls/overlay_captures.json \
  --capture build-ac6-controls/overlay_captures.json \
  --table aot/re/true-analogs.slots.json \
  --json analysis/re/true-analogs.inventory.json
```

`aot/re/true-analogs.slots.json` es la forma legible por máquina de esta
página (esquema `armored-core fdat slots v1`). `analysis/` está ignorado por
git, así que el inventario bruto se queda en local.

---

## 2. El cargador en el EXE de arranque

`SCUS_941.82` (PS-X EXE, texto en `0x80011000`, `0x29000` bytes, entrada
`0x80011E6C`) implementa el formato del contenedor como un cargador de
miembros "mxt" genérico. Los sitios relevantes, todos encontrados por
búsqueda de firmas de bytes (la herramienta imprime la misma
desensamblización):

| PC | Offset de fichero | Qué hace |
|---|---|---|
| `0x80015DA8` | `0x55A8` | Tamaño del miembro: `lhu $v1,0($a1)` / `lhu $v0,2($a1)` / `subu $v0,$v0,$v1` / `sll $v0,$v0,11` → `(fin − ini) << 11` = sectores × **2048** |
| `0x80016628` | `0x5E28` | Cargador de miembros `mxt_load(file_id, member_index, dest)`: lee `{u16 ini, u16 fin}` de la tabla y copia `fin − ini` sectores en `dest` |
| `0x80011E6C` | `0x166C` | Punto de entrada: limpia la tabla propia del cargador `0x80049CB8`–`0x8005ADA0` (constante `0x8005ADA0` con `lui $v1,0x8005` / `addiu $v1,$v1,0xADA0`) |
| `0x800121E8` | `0x1EE8` | Sitio de carga: `lui $a2,0x8001` / `lw $a2,0x12C8($a2)` → destino = `*(0x800112C8)`, miembro `0x65` del id de fichero 1 (`COM\RTIM.T`) |
| `0x80012450` | `0x1C50` | Sitio de carga: misma global de destino, miembro `0xC9` del id 2 (`COM\FDAT.T`) |
| `0x800124D8`, `0x800124EC`, `0x800124FC` | `0x1CD8`, `0x1CEC`, `0x1CFC` | Sitios de carga: misma global de destino, miembros `0xCA`, `0xCB`, `0xCC` de `COM\FDAT.T` |

Del EXE se siguen dos conclusiones directas:

1. **La semántica de la tabla está confirmada por el propio cargador**: un
   miembro es un par de números de sector de 16 bits y su tamaño es el número
   de sectores por 2048. La cabecera de FDAT coincide con ese layout byte a
   byte, y por eso el escaneo no necesita adivinar nada.
2. **El destino lo aporta el llamador**, y el valor canónico es un literal en
   la sección de datos del EXE:

   | Base | Literal en el EXE | Dónde |
   |---|---|---|
   | `0x8004ADA0` | **sí** | offset `0xAC8`, runtime `0x800112C8` — la global que leen los cinco sitios de carga de arriba |
   | `0x801C4B40` | **no** | no aparece en ningún punto del EXE: es una ventana obtenida en tiempo de ejecución |

Así que el EXE aporta **una** ventana canónica (`0x8004ADA0`) y ninguna
fórmula que produzca una dirección por miembro para la otra familia. Las
direcciones por miembro salen del ajuste *jal* (§3) y después se contrastan
con el runtime (§4).

---

## 3. Método 1 — ajuste *jal* por miembro

`tools/author_aot_profile.py scan --jal-fit` reutiliza
`extract_generic.recover_raw_base` y `extract_generic.raw_base_votes` del
submódulo fijado de `psxrecomp` **como librería** (no se copia nada y el
framework no se modifica). Se usa el umbral del framework tal cual: al menos
ocho destinos de llamada distintos, margen 2× sobre el segundo candidato y al
menos el 25 % de los prólogos MIPS aparentes de acuerdo en una base que quepa
en RAM.

Además la herramienta cuenta cuántos objetivos `jal` del miembro caen
*dentro* de la ventana candidata — la comprobación de autoconsistencia que
distingue una dirección de carga real de una coincidencia.

Resultado sobre los 62 miembros no vacíos:

| Resultado | Miembros | Bases |
|---|---|---|
| Umbral estricto superado | **38** | 36 × `0x801C4B40`, 2 × `0x8004ADA0` (miembros 101 y 102, los dos miembros de código más grandes) |
| Por debajo del umbral estricto, pero el ganador es la base de la familia y las llamadas caen dentro | **12** | `0x801C4B40` (confianza baja) |
| Sin consenso utilizable | **12** | — (listados en §6) |

Ningún miembro recibió una base "por defecto": cada dirección de la tabla
está respaldada por los votos registrados.

---

## 4. Método 3 — tres puntos de confirmación

La base `0x8004ADA0` está confirmada por tres fuentes independientes:

| # | Fuente | Qué demuestra |
|---|---|---|
| 1 | **Literal del EXE de arranque** — offset `0xAC8`, runtime `0x800112C8` | La ventana canónica de destino del cargador es `0x8004ADA0`. Es independiente de cualquier ejecución. |
| 2 | **Ejecución True Analogs** — 6 ventanas de `build-trueanalogs/overlay_captures.json` (`0x8004C000`, `0x80067000`, `0x8007B000`, `0x80082000`, `0x80085000`, `0x80089000`) | Cada ventana coincide byte a byte con el miembro 101 e implica la base `0x8004ADA0` (offsets dentro del miembro `+0x1260`, `+0x1C260`, `+0x30260`, `+0x37260`, `+0x3A260`, `+0x3E260`). |
| 3 | **Ejecución KBM + ejecución AC6** — 27 ventanas de `build-kbm-controls/` y `build-ac6-controls/` | Todas coinciden con bytes del contenedor que están *fuera* de cualquier miembro, con un único delta constante `0x7E7ED5A0`. Ese delta sitúa aquella región también en `0x8004ADA0`, en dos ejecuciones más y desde otra región de origen. |

**Segundo miembro, byte a byte** (la alternativa que admite el plan para el
tercer punto): dos ventanas de la ejecución True Analogs (`0x801C5000` y
`0x801C7000`) coinciden byte a byte con el **miembro 0** e implican la base
`0x801C4B40` (offsets dentro del miembro `+0x4C0` y `+0x24C0`). Esto resuelve
la pregunta que estaba abierta sobre la región `0x801C5xxx`/`0x801C7xxx`:
esos bytes *sí* vienen de FDAT, son el miembro 0 cargado en una ventana
asignada en tiempo de ejecución.

Las doce ventanas que no coinciden con ningún byte del contenedor
(`0x80002000`, `0x80011000`, `0x80017000`, `0x8002A000`) son el texto del EXE
y la región residente en BIOS; quedan excluidas correctamente.

Se reproduce con `--capture` tal como se muestra en §1; la herramienta
escribe el resultado por ventana en `aot/re/true-analogs.slots.json`, en la
clave `captures`.

---

## 5. Los 62 miembros

`votos` es el número de destinos de llamada distintos que caen sobre un
prólogo del miembro para la base ganadora, `segundo` es el segundo mejor
candidato, `dentro` es el número de destinos de llamada que caen dentro de la
ventana ganadora.

| # | sectores | offset | tamaño | sha256 | dir. carga | método | conf. | votos | segundo | prólogos | jal | dentro |
|---|----------|--------|--------|--------|------------|--------|-------|-------|--------|-----------|-----|--------|
| 0 | `0x0001`–`0x0011` | `0x800` | `0x8000` | `b052d16e66ff6fa7…` | `0x801C4B40` | jal-fit+capture | high | 19 | 3 | 36 | 101 | 23 |
| 1 | `0x007F`–`0x0085` | `0x3F800` | `0x3000` | `226eeccf7383d32d…` | `0x801C4B40` | jal-fit | medium | 8 | 2 | 28 | 57 | 9 |
| 2 | `0x01BF`–`0x01C5` | `0xDF800` | `0x3000` | `9775d798210bdb62…` | `0x801C4B40` | jal-fit | low | 5 | 3 | 29 | 54 | 5 |
| 3 | `0x024E`–`0x0252` | `0x127000` | `0x2000` | `a9c980a96086a1da…` | `0x801C4B40` | jal-fit | low | 4 | 2 | 21 | 44 | 7 |
| 4 | `0x034B`–`0x035C` | `0x1A5800` | `0x8800` | `dc6c17c563bd8d4c…` | `0x801C4B40` | jal-fit | medium | 27 | 4 | 57 | 120 | 31 |
| 5 | `0x044D`–`0x0452` | `0x226800` | `0x2800` | `910c3d2e4ab063d8…` | `0x801C4B40` | jal-fit | low | 3 | 2 | 26 | 43 | 4 |
| 6 | `0x04D3`–`0x04DB` | `0x269800` | `0x4000` | `01ccfa4428fc88f8…` | `0x801C4B40` | jal-fit | low | 4 | 2 | 38 | 61 | 5 |
| 7 | `0x0587`–`0x0590` | `0x2C3800` | `0x4800` | `414fd0a71b45a8e7…` | `0x801C4B40` | jal-fit | medium | 16 | 4 | 58 | 76 | 18 |
| 8 | `0x069E`–`0x06B3` | `0x34F000` | `0xA800` | `0ffab22d36baa64c…` | `0x801C4B40` | jal-fit | medium | 26 | 4 | 69 | 137 | 32 |
| 9 | `0x07FE`–`0x0806` | `0x3FF000` | `0x4000` | `3ee79d9d8be9cefb…` | `0x801C4B40` | jal-fit | low | 12 | 3 | 51 | 76 | 14 |
| 10 | `0x08A8`–`0x08B6` | `0x454000` | `0x7000` | `34476581291812a2…` | `0x801C4B40` | jal-fit | medium | 19 | 3 | 34 | 102 | 23 |
| 11 | `0x0937`–`0x093E` | `0x49B800` | `0x3800` | `9ff8abcdf390f584…` | `0x801C4B40` | jal-fit | low | 5 | 3 | 32 | 57 | 6 |
| 12 | `0x09F6`–`0x09FC` | `0x4FB000` | `0x3000` | `e1e90f93a8538ca5…` | `0x801C4B40` | jal-fit | low | 7 | 2 | 35 | 53 | 8 |
| 13 | `0x0A97`–`0x0AA5` | `0x54B800` | `0x7000` | `e5e62f8fd94cd3a1…` | `0x801C4B40` | jal-fit | medium | 19 | 3 | 35 | 106 | 24 |
| 14 | `0x0B90`–`0x0B97` | `0x5C8000` | `0x3800` | `010cdd264d160f22…` | `0x801C4B40` | jal-fit | low | 8 | 2 | 33 | 65 | 9 |
| 15 | `0x0C05`–`0x0C0D` | `0x602800` | `0x4000` | `24a10ac37e6e47da…` | `0x801C4B40` | jal-fit | medium | 18 | 4 | 49 | 74 | 19 |
| 17 | `0x0D05`–`0x0D16` | `0x682800` | `0x8800` | `aa2b5ab80c2cd2a8…` | `0x801C4B40` | jal-fit | medium | 25 | 5 | 59 | 125 | 31 |
| 18 | `0x0DB2`–`0x0DB9` | `0x6D9000` | `0x3800` | `826da7c1c86c71c5…` | `0x801C4B40` | jal-fit | medium | 11 | 3 | 40 | 68 | 12 |
| 19 | `0x0ECE`–`0x0ED3` | `0x767000` | `0x2800` | `f71e0056cbba6506…` | `0x801C4B40` | jal-fit | low | 4 | 2 | 23 | 42 | 6 |
| 20 | `0x0F8E`–`0x0FA0` | `0x7C7000` | `0x9000` | `299fb9668cea8e79…` | `0x801C4B40` | jal-fit | medium | 23 | 4 | 57 | 127 | 29 |
| 21 | `0x1156`–`0x1169` | `0x8AB000` | `0x9800` | `d73c06c3d42fb4b2…` | `0x801C4B40` | jal-fit | medium | 25 | 4 | 64 | 121 | 29 |
| 22 | `0x129F`–`0x12B0` | `0x94F800` | `0x8800` | `560bef0a78fa902d…` | `0x801C4B40` | jal-fit | medium | 23 | 3 | 52 | 126 | 27 |
| 23 | `0x138B`–`0x139B` | `0x9C5800` | `0x8000` | `87ed0c253838d9db…` | `0x801C4B40` | jal-fit | medium | 19 | 3 | 42 | 105 | 23 |
| 24 | `0x148B`–`0x149A` | `0xA45800` | `0x7800` | `b12859d452856dfb…` | `0x801C4B40` | jal-fit | medium | 20 | 3 | 46 | 108 | 25 |
| 25 | `0x1537`–`0x154A` | `0xA9B800` | `0x9800` | `0af7685ff897d37f…` | `0x801C4B40` | jal-fit | medium | 25 | 4 | 62 | 124 | 30 |
| 26 | `0x15F8`–`0x160D` | `0xAFC000` | `0xA800` | `bf92625d60e7983f…` | `0x801C4B40` | jal-fit | medium | 23 | 4 | 54 | 120 | 27 |
| 27 | `0x16EA`–`0x16F8` | `0xB75000` | `0x7000` | `ab2a65aaa85f76da…` | `0x801C4B40` | jal-fit | medium | 20 | 3 | 37 | 102 | 24 |
| 28 | `0x179C`–`0x17AF` | `0xBCE000` | `0x9800` | `b3b7b2c68c1afe83…` | `0x801C4B40` | jal-fit | medium | 26 | 4 | 60 | 124 | 33 |
| 30 | `0x1890`–`0x18A1` | `0xC48000` | `0x8800` | `97c006446f8efe93…` | `0x801C4B40` | jal-fit | medium | 26 | 4 | 56 | 113 | 30 |
| 31 | `0x195D`–`0x196E` | `0xCAE800` | `0x8800` | `ff559329b02d1b2b…` | `0x801C4B40` | jal-fit | medium | 25 | 3 | 51 | 111 | 29 |
| 32 | `0x1A17`–`0x1A1D` | `0xD0B800` | `0x3000` | `1576e74115491579…` | `0x801C4B40` | jal-fit | medium | 8 | 2 | 29 | 62 | 9 |
| 33 | `0x1AD0`–`0x1AE0` | `0xD68000` | `0x8000` | `546ba7fb20963f55…` | `0x801C4B40` | jal-fit | medium | 20 | 3 | 47 | 110 | 24 |
| 34 | `0x1BC9`–`0x1BD9` | `0xDE4800` | `0x8000` | `19de56868884e976…` | `0x801C4B40` | jal-fit | medium | 20 | 3 | 50 | 113 | 25 |
| 35 | `0x1CA6`–`0x1CA9` | `0xE53000` | `0x1800` | `6f5b853f8951cfb3…` | — | jal-fit | none | 2 | 2 | 12 | 31 | 2 |
| 36 | `0x1D47`–`0x1D4D` | `0xEA3800` | `0x3000` | `ddc4936fdd909201…` | `0x801C4B40` | jal-fit | low | 3 | 2 | 22 | 44 | 3 |
| 37 | `0x1DA9`–`0x1DAF` | `0xED4800` | `0x3000` | `ad2a6a43de83f262…` | `0x801C4B40` | jal-fit | low | 7 | 4 | 30 | 58 | 8 |
| 38 | `0x1E52`–`0x1E61` | `0xF29000` | `0x7800` | `a8d8692dfcf8e372…` | `0x801C4B40` | jal-fit | medium | 19 | 3 | 40 | 107 | 24 |
| 40 | `0x1F2E`–`0x1F3F` | `0xF97000` | `0x8800` | `796ff396b2099d67…` | `0x801C4B40` | jal-fit | medium | 23 | 4 | 57 | 118 | 28 |
| 41 | `0x1FFE`–`0x2011` | `0xFFF000` | `0x9800` | `1a55280c353b9d92…` | `0x801C4B40` | jal-fit | medium | 27 | 4 | 62 | 124 | 33 |
| 42 | `0x2164`–`0x216B` | `0x10B2000` | `0x3800` | `d9e61c7559644b4d…` | `0x801C4B40` | jal-fit | low | 10 | 3 | 49 | 71 | 13 |
| 43 | `0x2287`–`0x229A` | `0x1143800` | `0x9800` | `7f15f46b65fe490f…` | `0x801C4B40` | jal-fit | medium | 26 | 4 | 63 | 122 | 31 |
| 44 | `0x2379`–`0x238A` | `0x11BC800` | `0x8800` | `7e917851faff693d…` | `0x801C4B40` | jal-fit | medium | 20 | 3 | 48 | 118 | 25 |
| 45 | `0x24B7`–`0x24C9` | `0x125B800` | `0x9000` | `d36fd863b549e9ac…` | `0x801C4B40` | jal-fit | medium | 24 | 4 | 63 | 124 | 29 |
| 46 | `0x2635`–`0x2647` | `0x131A800` | `0x9000` | `ada8d5db034cd02d…` | `0x801C4B40` | jal-fit | medium | 23 | 4 | 57 | 123 | 30 |
| 47 | `0x278F`–`0x27A1` | `0x13C7800` | `0x9000` | `0d161eda52d076b8…` | `0x801C4B40` | jal-fit | medium | 19 | 3 | 46 | 107 | 23 |
| 48 | `0x28F7`–`0x290B` | `0x147B800` | `0xA000` | `85fef5a847277c0f…` | `0x801C4B40` | jal-fit | medium | 22 | 3 | 54 | 117 | 27 |
| 49 | `0x2A32`–`0x2A47` | `0x1519000` | `0xA800` | `9c40a54e5ff0ce84…` | `0x801C4B40` | jal-fit | medium | 24 | 5 | 68 | 124 | 30 |
| 60 | `0x2B70`–`0x2B7E` | `0x15B8000` | `0x7000` | `d5cefbaa5e889706…` | `0x801C4B40` | jal-fit | medium | 19 | 2 | 32 | 101 | 23 |
| 70 | `0x2C0D`–`0x2C1D` | `0x1606800` | `0x8000` | `41b11c59de809404…` | `0x801C4B40` | jal-fit | medium | 19 | 2 | 34 | 102 | 23 |
| 80 | `0x2C8B`–`0x2C8E` | `0x1645800` | `0x1800` | `81dc7f57e9b7187f…` | — | jal-fit | none | 1 | 1 | 7 | 13 | 1 |
| 81 | `0x2CBE`–`0x2CC1` | `0x165F000` | `0x1800` | `ce29c8556295bfdf…` | — | jal-fit | none | 2 | 1 | 7 | 11 | 3 |
| 82 | `0x2D4A`–`0x2D4D` | `0x16A5000` | `0x1800` | `f4278cf17bab87b8…` | — | jal-fit | none | 1 | 1 | 5 | 9 | 2 |
| 83 | `0x2D7D`–`0x2D7F` | `0x16BE800` | `0x1000` | `d009001bef6f5d5a…` | — | jal-fit | none | 1 | 1 | 2 | 2 | 1 |
| 84 | `0x2DDD`–`0x2DDF` | `0x16EE800` | `0x1000` | `d009001bef6f5d5a…` | — | jal-fit | none | 1 | 1 | 2 | 2 | 1 |
| 90 | `0x2E12`–`0x2E14` | `0x1709000` | `0x1000` | `e9cacaa117783ca8…` | — | jal-fit | none | 1 | 1 | 8 | 5 | 1 |
| 91 | `0x2E77`–`0x2E7A` | `0x173B800` | `0x1800` | `a64fbaaabf5cf9fb…` | — | jal-fit | none | 1 | 1 | 9 | 11 | 2 |
| 92 | `0x2F02`–`0x2F04` | `0x1781000` | `0x1000` | `c4780a8755871f33…` | — | jal-fit | none | 1 | 1 | 5 | 10 | 2 |
| 93 | `0x2F65`–`0x2F67` | `0x17B2800` | `0x1000` | `f705978a40a963d2…` | — | jal-fit | none | 1 | 1 | 6 | 11 | 2 |
| 94 | `0x2FB9`–`0x2FBB` | `0x17DC800` | `0x1000` | `1d9618b786de7585…` | — | jal-fit | none | 0 | 0 | 0 | 0 | 0 |
| 100 | `0x3031`–`0x30BB` | `0x1818800` | `0x45000` | `b6a0cb03b7e1377e…` | — | jal-fit | none | 0 | 0 | 0 | 3002 | 0 |
| 101 | `0x31C4`–`0x3250` | `0x18E2000` | `0x46000` | `7ed94d5f5da71201…` | `0x8004ADA0` | jal-fit+capture | high | 319 | 15 | 434 | 652 | 497 |
| 102 | `0x32D3`–`0x3356` | `0x1969800` | `0x41800` | `4cc0425c29f4e4a4…` | `0x8004ADA0` | jal-fit+caller | high | 292 | 19 | 408 | 602 | 463 |
---

## 6. Gate T-05 — veredicto

### Veredicto: **`PASS_DEGRADADO`**

**50 de los 62 miembros no vacíos tienen dirección de carga; 12 no la
tienen.** El gate **no** cierra 62/62, así que no se puede autorar un perfil
AOT a partir de esta tabla hasta que una persona decida lo contrario.

**La degradación es 50/62 mapeados, no una colisión.** El motivo por el que
el esquema del perfil no servía está en el bloque 5 de abajo: 34 de los 50
miembros mapeados comparten su par `(dirección, tamaño)` con otro miembro,
porque el juego carga un miembro cada vez en una ventana compartida. Es una
propiedad del juego, no un hueco en la tabla de RE. La desviación **D-6**
(aprobada) lo resuelve descartando el perfil y generando las capturas de
overlay directamente desde esta tabla — ver §7.

### Condiciones de cierre (spec §4.2)

| # | Condición | Resultado |
|---|---|---|
| 1 | Los 62 miembros tienen dirección y las direcciones no solapan | **PARCIAL** — 50/62. Las 50 direcciones forman dos ventanas (`0x8004ADA0` y `0x801C4B40`); los miembros de la misma ventana se solapan a propósito, porque el juego carga un miembro cada vez en un búfer compartido. |
| 2 | El ajuste *jal* llega a ≥ 62/62 con un acomodo consistente con el llamador | **PARCIAL** — 38/62 superan el umbral estricto del framework, 12 más coinciden con la base de la familia con confianza baja, 12 no tienen consenso. Las dos bases que salen del ajuste (`0x8004ADA0`, `0x801C4B40`) son justo las que señalan el EXE y las capturas, así que el ajuste no contradice al llamador. |
| 3 | Tercer punto de confirmación registrado | **SÍ** — tres puntos independientes para `0x8004ADA0` (§4) más una confirmación byte a byte de un segundo miembro (el miembro 0). |
| 4 | Muestreo anti-compresión (todos los miembros revisados) | **SÍ** — los 62 miembros se hashearon y se ajustaron; los que encajan lo hacen con los bytes del disco tal cual (coincidencia byte a byte contra las capturas del runtime para los miembros 0 y 101), es decir, clase A, sin compresión ni relocalización observadas. |
| 5 | El perfil generado pasa el extract del pipeline contra el disco real | **PENDIENTE** — el perfil todavía no existe; lo bloquea este gate (tarea T-08). |

### Miembros no mapeados

| # | Tamaño | Prólogos | Destinos de llamada | Motivo |
|---|--------|----------|---------------------|--------|
| 35 | `0x1800` | 12 | 31 | jal-fit ambiguo: mejor candidato con 2 votos (segundo 2); sin base verificable |
| 80 | `0x1800` | 7 | 13 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 81 | `0x1800` | 7 | 11 | jal-fit no-mapeable: mejor candidato con 2 votos (segundo 1); sin base verificable |
| 82 | `0x1800` | 5 | 9 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 83 | `0x1000` | 2 | 2 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 84 | `0x1000` | 2 | 2 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 90 | `0x1000` | 8 | 5 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 91 | `0x1800` | 9 | 11 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 92 | `0x1000` | 5 | 10 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 93 | `0x1000` | 6 | 11 | jal-fit ambiguo: mejor candidato con 1 votos (segundo 1); sin base verificable |
| 94 | `0x1000` | 0 | 0 | jal-fit no-mapeable: mejor candidato con 0 votos (segundo 0); sin base verificable |
| 100 | `0x45000` | 0 | 3002 | jal-fit no-mapeable: mejor candidato con 0 votos (segundo 0); sin base verificable |

Cuenta del payload:

| Métrica | Valor |
|---|---|
| Payload total de los 62 miembros | `0x21D000` (2 215 936 B) |
| Payload mapeado | `0x1CA800` (1 878 016 B, 84,8 %) |
| Payload no mapeado | `0x52800` (337 920 B, 15,2 %) |
| Payload no mapeado **con al menos un prólogo MIPS** | `0xC800` (51 200 B, 2,3 %) |
| Payload no mapeado con **cero** prólogos | `0x46000` (286 720 B, 12,9 %) |

El payload no mapeado está dominado por el miembro 100 (`0x45000` B), una
estructura de datos pura con **cero** prólogos MIPS y 3002 palabras que solo
parecen `jal`: es una tabla de punteros/scripts, no código, y no hay nada en
ella que un compilador AOT pueda traducir. Los miembros no mapeados
restantes tienen entre 0 y 12 prólogos cada uno.

### Bloqueos y decisiones abiertas para la persona

1. **Disparador de aborto R-2.** El plan detiene la fase cuando más del 10 %
   del payload queda sin mapear. Por payload *total* la cifra es 15,2 %
   (por encima del disparador); por payload *con código* es 2,3 % (por
   debajo). La decisión es humana: aceptar la tabla degradada, o extender la
   RE a los miembros solo-datos.
2. **La ventana `0x801C4B40` es obtenida en tiempo de ejecución.** La
   confirman el ajuste *jal* de 48 miembros y byte a byte el miembro 0, pero
   *no* es un literal del EXE de arranque, así que su dirección puede
   depender del asignador. Hay que demostrar que es estable entre ejecuciones
   antes de usarla como dirección estática en un perfil. Los doce miembros
   de confianza baja dependen de ella.
3. **Doce miembros de confianza baja.** Su propia señal está por debajo del
   umbral estricto; están mapeados solo por consenso de familia. Un perfil
   podría incluirlos (el guard CRC del runtime hace que una dirección
   equivocada falle de forma segura) o dejarlos fuera.
4. **Los miembros 201–204 de `COM\FDAT.T` están vacíos.** El EXE carga los
   miembros `0xC9`–`0xCC` de `COM\FDAT.T` en la ventana canónica, pero esas
   entradas están vacías en la tabla; el código de misión que de verdad se
   ejecuta viene del miembro 101 y de las regiones de hueco descritas en §1.
   Por tanto el cargador lee FDAT por más de un mecanismo y la tabla de
   miembros no describe todos los bytes que el juego ejecuta.
5. **El modelo "una dirección por miembro" del perfil no se cumple.** Los 50
   miembros mapeados solo forman **16 pares `(dirección, tamaño)` distintos**:
   los dos de `0x8004ADA0` son únicos, pero los 48 de la familia
   `0x801C4B40` comparten 14 pares, así que **34 miembros colisionarían** bajo
   el esquema del perfil (nota N-1 del plan, que exige que
   `(dirección, tamaño)` sea único por miembro y hace fallar a la herramienta
   de autoría en caso contrario). El motivo es estructural: el juego carga un
   miembro cada vez en una ventana compartida, así que varios miembros
   comparten legítimamente dirección y tamaño. Hoy solo los dos miembros de
   `0x8004ADA0` se pueden expresar como una imagen `fixed_address_extents`
   cada uno. Antes de T-08 hay que cambiar el modelo del perfil, el método del
   pipeline o el alcance de la familia; no es un defecto de la tabla de RE.
   **Resuelto por D-6:** el perfil se descarta y las capturas se generan
   directamente desde esta tabla (§7). El compilador estático identifica cada
   imagen por `(dirección, CRC)`, así que las 34 colisiones dejan de ser un
   problema.

### Traspaso de `re_notes` (tarea T-08)

D-6 sustituye el perfil por el generador de §7, así que no hay
`aot/profiles/true-analogs.json` que rellenar. La tabla de RE lleva todo lo
que el generador necesita; el bloque de abajo son los metadatos que el
generador registra en su recibo (`.cache/aot-static/fdat-static.json`):

```jsonc
"re_notes": {
  "slots_table": "aot/re/true-analogs.slots.json",
  "method": "jal-fit + boot EXE caller + runtime capture cross-check",
  "re_table_version": "armored-core fdat slots v1",
  "base_windows": { "canonical": "0x8004ADA0", "runtime_derived": "0x801C4B40" },
  "mapped": 50,
  "unmapped": [35, 80, 81, 82, 83, 84, 90, 91, 92, 93, 94, 100]
}
```

`unmapped` es la lista autoritativa: esos miembros quedan fuera del build y
siguen ejecutándose interpretados.

### Lo que **no** se afirma

- No hay cierre 62/62.
- No hay paridad ni promesa de 100 % nativo.
- No se afirma que `0x801C4B40` sea estable entre ejecuciones.
- Todavía no hay cifra de aceptación en ventana de misión: el criterio de
  "> 90 % de la ventana de misión no interpretada" se mide en la fase E
  (PM-2), no aquí.

---

## 7. Fase B — construir el overlay estático (D-6)

### 7.1 Por qué no se usa el flujo oficial de perfil

El perfil AOT del framework (`aot/overlays.json` +
`psxrecomp/tools/aot_overlay_pipeline.py`) identifica cada imagen por su par
`(dirección, tamaño)` y **rechaza dos imágenes que compartan uno** con
`Duplicate configured source`. El cargador de FDAT hace justo eso: 34 de los
50 miembros mapeados comparten su `(dirección, tamaño)` con otro miembro.

El compilador *estático* no tiene esa regla. `compile_overlays.py --static`
identifica cada imagen por `(dirección, CRC de la imagen)` y emite una unidad
de traducción por variante, así que dos miembros con la misma dirección y
bytes distintos son dos variantes de la misma banda, cada una con su CRC.

D-6 deja el perfil y llama al compilador directamente:

```
aot/re/true-analogs.slots.json ──► tools/build_fdat_static.py
                                          │
                                          ├─ capturas v3 (.cache/aot-static/)
                                          └─ psxrecomp/tools/compile_overlays.py --static
                                                     │
                                                     └─ generated-trueanalogs/overlays_static.c
                                                        generated-trueanalogs/overlays_static_NNNN.c
```

El framework se usa como librería (el lector cue → bin y el escáner de
prólogos) y nunca se modifica.

### 7.2 El generador

```sh
python3 tools/build_fdat_static.py build \
  --disc "<tu .cue de True Analogs>" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --jobs 6
```

| Paso | Qué ocurre |
|---|---|
| 1 | El cue se resuelve a su track de datos con el lector del framework y se hashea (SHA-1 + MD5). |
| 2 | Los digests se comparan con `disc_sha1`/`disc_md5` de `aot/re/true-analogs.slots.json`. Una discrepancia sale con **3** (*no aplicable*); el build sigue totalmente interpretado. |
| 3 | Se lee `GG/COM/FDAT.T` y el payload de cada uno de los **50 miembros mapeados** se contrasta con el SHA-256 del miembro en la tabla. |
| 4 | Se escribe una captura (esquema `psxrecomp overlay capture v3`) por miembro: `load_addr`, `size`, `guard_bytes: 0`, `bytes_b64`, las entradas de prólogo y los `producer_ranges` con `strict_producer_ranges: true`. |
| 5 | `compile_overlays.py --static` los compila y escribe el dispatcher más una unidad de traducción por overlay. |
| 6 | Se verifica el build: `PSX_SHARD_RESULT ok=50 failed=0` y 50 variantes distintas en el dispatcher. Se escribe un recibo con hashes y contadores (nunca bytes) en `.cache/aot-static/fdat-static.json`. |

Las **entradas de prólogo** son el propio `extract_generic.prologue_offsets`
del framework (`addiu $sp,$sp,-N`, es decir, una reserva real de marco),
usado como librería.

**Islas de datos.** El miembro 101 (`0x8004ADA0`, 286 720 B) mezcla código con
dos islas de datos pequeñas. Sin una exclusión explícita el extractor
estático decodifica esas palabras como instrucciones y la auditoría del C
generado rechaza el shard. Por eso el generador declara tres intervalos
productores para ese miembro en vez de uno:

| Intervalo | Bytes | Contenido |
|---|---|---|
| `0x8004ADA0`–`0x8004ADB0` | 16 | código |
| `0x8004ADB0`–`0x8004ADC0` | 16 | **datos**: la cadena `MISSION TIMER` |
| `0x8004ADC0`–`0x8004C190` | 12 976 | código |
| `0x8004C190`–`0x8004C1C0` | 48 | **datos**: una tabla de punteros y la cadena `Location Now` |
| `0x8004C1C0`–`0x80090DA0` | 285 664 | código |

Las entradas que caen dentro de una isla excluida se quitan de la lista de
semillas.

### 7.3 Resultado medido (True Analogs v1.53, Linux x64, clang 23.1.5)

| Métrica | Valor |
|---|---|
| Miembros compilados | **50 / 50** (`PSX_SHARD_RESULT ok=50 failed=0 skipped=0`) |
| Variantes en el dispatcher | **50** |
| Identidades exactas de función | 65 221 |
| Fragmentos interiores aislados | 8 (sobre 2 imágenes) |
| Tiempo de compilación de los shards | **13 s** (14 s con la lectura del disco) |
| C generado | **258,5 MB en 53 unidades de traducción** (el dispatcher solo son 18 MB) |
| Build del runtime con el dispatcher enlazado | 70 s de reloj / 5 min de CPU (`-j6`) |
| Binario del runtime | **60,1 MB**, frente a 16,5 MB sin dispatcher |
| Evidencia con `nm` | `psx_overlay_dispatch`, `psx_overlay_static_find_variant` y 65 629 símbolos `ov_*` presentes |

Los 12 miembros no mapeados (2 de datos, 10 de código; **2,3 %** del payload
con código) siguen interpretados a propósito.

### 7.4 El flag `PSX_AOT_STATIC`

`CMakeLists.txt` declara

```cmake
set(PSX_AOT_STATIC OFF CACHE BOOL
    "Link the AOT static overlay dispatcher (overlays_static.c)")
```

**OFF por defecto**: los builds stock y AC6 no pasan ninguna
`GAME_OVERLAY_STATIC_C` y quedan intactos. Cuando está ON, el target enlaza
`${PSX_GAME_C_DIR}/overlays_static.c`; el framework hace glob de las unidades
`overlays_static_NNNN.c` que tiene al lado y define
`PSX_HAS_OVERLAY_DISPATCH=1`.

`bootstrap-true-analogs.sh` y `bootstrap-kbm-controls.sh` ejecutan el
generador después de `generate` y antes de `rebuild`:

| Resultado del generador | Flag | `RESULT_AOT_STATIC` |
|---|---|---|
| salida 0 (shards construidos o reutilizados) | `-DPSX_AOT_STATIC=ON` | `built` |
| salida 3 (el disco no es el de la tabla) | no se pasa | `not-applicable` |
| cualquier otra salida | — | el bootstrap **aborta** (salida ≠ 0) |

Un fallo con disco coincidente es un fallo duro: el bootstrap nunca cae en
silencio a un build interpretado.

### 7.5 Smoke test

25 s de arranque + intro sin ventana en el perfil KBM (`build-kbm-controls`):

| Métrica | Valor |
|---|---|
| `interp_unsupported.midblock_count` | **0** |
| `interpreter.aborts` | **0** |
| `break_guest_vector.count` | **0** |
| `exit_origin` | `signal_sigterm` (el timeout de 25 s) |
| ejecución nativa (toda la corrida) | 66,0 % |
| `overlay_static_entries` | 24 611 entradas, 64 776 variantes compiladas |

El dispatcher sirvió **0** despachos en esa ventana, y es lo esperado: las
imágenes de FDAT todavía no están residentes en RAM durante el arranque y la
intro (el cargador de FDAT corre más tarde, cuando se carga una misión). El
guard CRC se comportó exactamente como está diseñado — se negó a ejecutar
código compilado estáticamente contra bytes de RAM que no son los bytes del
disco con los que se compiló, así que el intérprete mantuvo la ejecución
correcta.

### 7.6 Límites y lo que sigue abierto

- La **aceptación en ventana de misión (> 90 % no interpretado)** se midió en
  la fase E; ver §7.7. Se cumple.
- 12 de los 62 miembros siguen interpretados (2,3 % del payload con código).
- La ventana `0x801C4B40` se obtiene en tiempo de ejecución; el guard CRC
  hace que una dirección equivocada falle de forma segura, pero no está
  demostrado que sea estable entre ejecuciones.
- El build hace crecer el binario de 16,5 MB a 60,1 MB y el paso incremental
  de overlays de 0 s a ~14 s (los shards) más ~70 s (el enlazado del runtime).
- El disco stock y el perfil AC6 no tienen AOT: la tabla de FDAT describe el
  disco parcheado de True Analogs y cualquier otro disco es *no aplicable*
  (salida 3).

### 7.7 Ventana de misión (fase E, PM-2)

Medido el 2026-12-09 con el build KBM/True Analogs (`REFERENCE`, headless,
servidor de debug) sobre el disco parcheado (`sha1 40e3843a…`). El conductor
entra en `Scenario Mode → NEW GAME → Raven test` con una tarjeta de memoria
nueva y espera la firma del poll del jugador `e8ffbd27` en `0x80079524`. La
ventana es `phase_profile window=60`, consultada 65 s después de que aparezca
la firma; el contador de misión `0x801A5DC4` avanzó y la firma seguía presente
al final, así que toda la ventana es una misión activa.

| Métrica (ventana de 60 s) | Build static | Baseline (`PSX_AOT_STATIC=OFF`) |
|---|---|---|
| `phase_profile` static | 33,77 % | 16,09 % |
| `phase_profile` interpretado | **1,29 %** | **33,73 %** |
| `phase_profile` GPU | 60,62 % | 47,88 % |
| static / (static + interpretado) | **96,3 %** | 32,3 % |
| llamadas FDAT despachadas static | **24.907.591** | 0 |
| hits de overlay interpretados | 166.452 | 11.591.909 |
| `native_share` del run completo | 81,52 % | 57,28 % |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 | 0 / 0 |

`overlay_static_entries` confirma el reparto: 16.118 entradas en
`0x8004ADA0..0x80090DA0` (24,9 M de hits) y 8.493 en
`0x801C4B40..0x80200000` (46,7 k de hits), con **0** entradas en el rango del
EXE principal `0x80011000..0x8003A000`. El baseline responde
`no static overlay dispatcher linked (GAME_OVERLAY_STATIC_C unset)`.

La aceptación se cumple: **el 96,3 % del tiempo de CPU de guest en la ventana
de misión se ejecuta de forma estática**, con el mismo disco, tarjeta y
secuencia de entrada, y solo `PSX_AOT_STATIC` cambiado. Los 12 miembros no
mapeados siguen interpretados; la medición con captures consolidadas de §7.9
muestra que no son el residual principal.

### 7.8 Captures runtime (fase F)

La ventana de misión cubrió los miembros FDAT que encajan en la tabla de
slots, pero el **menú de guardado carga una imagen que no coincide con ningún
slot del disco**. El 2026-12-09 ese menú ejecutó el bucle
`0x80068848..0x80068890` al 79,7 % interpretado (474 M instrucciones,
17–32 fps). El capture store del runtime (schema v3) ya registra las páginas
que el guest ejecuta, así que `build_fdat_static.py` acepta
`--runtime-captures <store>` y fusiona esas páginas de overlay con el build
static:

- las páginas por debajo de `0x8003A000` (EXE principal, kernel) se ignoran;
- los duplicados exactos y los sub-rangos byte a byte de un miembro FDAT
  mapeado se descartan;
- una página con el mismo `(dirección, tamaño)` pero bytes distintos se
  convierte en otra variante de esa banda, que el compilador static indexa por
  `(dirección, crc32)`.

Los bootstraps KBM/TA pasan `build-<perfil>/overlay_captures.json` cuando
existe, de modo que las capturas de una sesión entran en el siguiente rebuild.
Medido con el build de 62 imágenes (50 FDAT + 12 runtime):

| Métrica | Valor |
|---|---|
| imágenes / shards static | 62 / **62 OK, 0 fallos** (13,7 s) |
| C generado | 338 MB, dispatcher 19 MB |
| binario enlazado | 66 MB |
| entradas static registradas | 29.100 (24.611 FDAT + 4.489 runtime) |
| variantes del dispatcher | 62 |
| `native_share` de la sesión completa | **98,42 %** (antes 89,49 %) |
| interpretado de la sesión completa | **1,58 %** (antes 10,51 %) |
| hits de overlay interpretados | **1,12 M** (antes 15,27 M) |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 |

Los 12 miembros FDAT no mapeados y cualquier imagen que el jugador aún no haya
ejercitado siguen interpretados hasta que una sesión los capture. Un capture
runtime procede de la sesión del propio disco del jugador; vive bajo el
directorio de build ignorado por git y el receipt solo registra direcciones,
tamaños y hashes.

---

### 7.9 Captures consolidadas y medición de sesión completa (2026-12-10)

El build del 2026-12-09 usó las doce imágenes runtime de la sesión del menú de
guardado. Una sesión posterior (garaje, carga de partida, misión
`Eliminate Squatters` y ranking) produjo más páginas de overlay. El historial
de capturas (`overlay_captures.json.d/`) conservaba todos los snapshots
anteriores, así que se fusionaron y deduplicaron por
`(dirección de carga, tamaño, bytes)`:

| Paso | Resultado |
|---|---|
| Registros crudos entre `overlay_captures.json` y su historial | 63 |
| Imágenes de overlay tras el filtro de runtime y el dedupe | **44** |
| Imágenes FDAT | 50 |
| Variantes del dispatcher | **94** |
| Ficheros de salida static | 99 |
| Binario enlazado | **78 MB** |

Medido con el mismo build KBM/True Analogs y el mismo disco:

| Métrica (sesión completa) | Antes (62 variantes) | Después (94 variantes) |
|---|---|---|
| `native_share` | 98,42 % | **99,962 %** |
| interpretado | 1,58 % | **0,0375 %** |
| instrucciones interpretadas | ~1,02 B | **2,81 M** |
| hits de overlay interpretados | 1,12 M | **4.555** |
| entradas static registradas | 29.100 | **31.262** |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 | 0 / 0 |

En una ventana de misión activa de 10 s el reparto de CPU fue 4.300 muestras
static / 121 interpretadas — **97,26 %** static — y el bucle del menú de
guardado `0x80068848` ya es static (14,9 M hits en la ventana). El 96,3 %
anterior de la ventana de misión se midió con el build de 62 variantes; el
nuevo build añade las imágenes de garaje/menú que entonces seguían
interpretadas.

Los 12 miembros FDAT no mapeados **no** aparecieron entre las direcciones
interpretadas calientes de esta sesión (boot, título, garaje, carga, misión y
ranking). El residual de overlay son 47 direcciones y 4.555 hits, y ninguna de
las calientes cae en la ventana `0x801C4B40`. El residual es casi todo
BIOS/kernel y texto del EXE, más unas pocas variantes de overlay con pocos
hits; no es el payload de los 12 miembros. Siguen excluidos del build
static y quedan documentados como no observados para este disco, no como un
bloqueante.

Reproducir el build consolidado:

```sh
python3 tools/build_fdat_static.py build \
  --disc "disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --runtime-captures .cache/aot-static/runtime-captures-merged.json \
  --jobs 6
```

El store consolidado se construye desde los snapshots gitignored
`build-*/overlay_captures.json` y `build-*/overlay_captures.json.d/*.json`;
es local, igual que las capturas. El bootstrap usa
`build-<perfil>/overlay_captures.json`, así que copia allí el store consolidado
(o pásalo al generador) antes de reconstruir.

## 8. Documentos relacionados

- [Parche True Analogs](TRUE_ANALOGS.md) / [True Analogs patch](../TRUE_ANALOGS.md)
- [Ejecutar el juego](RUNNING.md) / [running the game](../RUNNING.md)
- [Estado y preguntas frecuentes](STATUS_AND_FAQ.md) / [status and FAQ](../STATUS_AND_FAQ.md)
- [Legal](LEGAL.md) — los shards y las capturas se generan localmente desde
  tu propio disco y nunca se distribuyen.
