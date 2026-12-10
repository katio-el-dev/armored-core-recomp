**English** | [Español](es/AOT_OVERLAYS.md)

# AOT native overlays — loader reverse engineering and static build

This document records the reverse engineering of the FDAT loader of Armored
Core (USA) SCUS-94182 and the phase-B static overlay build that follows from
it (plan tasks T-01 to T-05 and the D-6 revision of T-06/T-08).

**§1–§6 are the phase-A evidence.** **§7 describes the phase-B build**: the
project-level generator that turns the RE table into native overlay code and
the CMake flag that links it.

Only metadata is stored here and in the repository: offsets, sizes, hashes
and addresses. No byte of the game is committed.

---

## 1. The container

| Fact | Value |
|---|---|
| File | `GG/COM/FDAT.T` (ISO9660) |
| Size | `0x19AB000` (26 914 816 B) |
| Member table | `u16 count` = **205**, then `205 × {u16 sector_ini, u16 sector_fin}`, 2048-byte sectors |
| Non-empty members | **62** |
| Payload of the 62 members | `0x21D000` (2 215 936 B, ≈ 2.2 MB) |
| Largest member | `0x46000` (286 720 B, member 101) |
| Last `sector_fin` | `0x3356` = container size / 2048 |
| Member 100 | sectors `0x3031`–`0x30BB` → file offset `0x1818800`, `0x45000` B |
| Member 101 | sectors `0x31C4`–`0x3250` → file offset `0x18E2000`, `0x46000` B |

The payload of member *i* is the byte range
`[sector_ini × 2048, sector_fin × 2048)` of the container. The container holds
more than the table describes: 94 % of its bytes lie in the gaps between
members, and those gaps carry the mission scripts and HUD data that the game
also loads into RAM (see §4).

Disc used for the whole analysis (True Analogs PPF v1.53, data track):

| Digest | Value |
|---|---|
| SHA-1 | `40e3843a251ef75db90745d507623edb44b11d4d` |
| MD5 | `5b882972164065d8f72bd8a0c64f2fc0` |
| Boot EXE SHA-256 | `e7fe7b20b8b385b6372764798dac8f14185d5a51db5cbef94104265c1ecb47f9` |

Reproduce everything with:

```sh
python3 tools/author_aot_profile.py scan \
  --disc "<your True Analogs .cue>" --jal-fit \
  --exe "<your SCUS_941.82>" \
  --capture build-trueanalogs/overlay_captures.json \
  --capture build-kbm-controls/overlay_captures.json \
  --capture build-ac6-controls/overlay_captures.json \
  --table aot/re/true-analogs.slots.json \
  --json analysis/re/true-analogs.inventory.json
```

`aot/re/true-analogs.slots.json` is the machine-readable form of this page
(schema `armored-core fdat slots v1`). `analysis/` is ignored by git, so the
raw inventory stays local.

---

## 2. The loader in the boot EXE

`SCUS_941.82` (PS-X EXE, text at `0x80011000`, `0x29000` bytes, entry
`0x80011E6C`) implements the container format as a generic "mxt" member
loader. The relevant sites, all found by byte-signature search (the tool
prints the same disassembly):

| PC | File offset | What it does |
|---|---|---|
| `0x80015DA8` | `0x55A8` | Member size: `lhu $v1,0($a1)` / `lhu $v0,2($a1)` / `subu $v0,$v0,$v1` / `sll $v0,$v0,11` → `(fin − ini) << 11` = sectors × **2048** |
| `0x80016628` | `0x5E28` | Member loader `mxt_load(file_id, member_index, dest)`: reads `{u16 ini, u16 fin}` from the member table, then copies `fin − ini` sectors to `dest` |
| `0x80011E6C` | `0x166C` | Entry point: clears the loader's own table `0x80049CB8`–`0x8005ADA0` (constant `0x8005ADA0` built with `lui $v1,0x8005` / `addiu $v1,$v1,0xADA0`) |
| `0x800121E8` | `0x1EE8` | Load site: `lui $a2,0x8001` / `lw $a2,0x12C8($a2)` → destination = `*(0x800112C8)`, member `0x65` of file id 1 (`COM\RTIM.T`) |
| `0x80012450` | `0x1C50` | Load site: same destination global, member `0xC9` of file id 2 (`COM\FDAT.T`) |
| `0x800124D8`, `0x800124EC`, `0x800124FC` | `0x1CD8`, `0x1CEC`, `0x1CFC` | Load sites: same destination global, members `0xCA`, `0xCB`, `0xCC` of `COM\FDAT.T` |

Two conclusions follow directly from the EXE:

1. **The table semantics are confirmed by the loader itself**: a member is a
   pair of 16-bit sector numbers and its size is the sector count times 2048.
   The FDAT header matches that layout byte for byte, which is why the scan
   can be done without guessing.
2. **The destination is supplied by the caller**, and the canonical value is a
   literal in the EXE data section:

   | Base | Literal in the EXE | Where |
   |---|---|---|
   | `0x8004ADA0` | **yes** | file offset `0xAC8`, runtime `0x800112C8` — the global the five load sites above read |
   | `0x801C4B40` | **no** | not present anywhere in the EXE: it is a runtime-derived window |

So the EXE provides **one** canonical window (`0x8004ADA0`) and no formula
that yields a per-member address for the other family. The per-member
addresses come from the jal fit (§3) and are then cross-checked against the
runtime (§4).

---

## 3. Method 1 — jal fit per member

`tools/author_aot_profile.py scan --jal-fit` reuses
`extract_generic.recover_raw_base` and `extract_generic.raw_base_votes` from
the pinned `psxrecomp` submodule **as a library** (nothing is copied, the
framework is not modified). The framework gate is used verbatim: at least
eight distinct call targets, a 2× margin over the runner-up candidate and at
least 25 % of the apparent MIPS prologues agreeing on one RAM-fitting base.

On top of that the tool counts how many of the member's `jal` targets land
*inside* the candidate window — the self-consistency check that separates a
real load address from a coincidence.

Result over the 62 non-empty members:

| Outcome | Members | Bases |
|---|---|---|
| Strict gate passed | **38** | 36 × `0x801C4B40`, 2 × `0x8004ADA0` (members 101 and 102 — the two largest code members) |
| Below the strict gate but the winner is the family base and the call targets do land inside it | **12** | `0x801C4B40` (low confidence) |
| No usable consensus | **12** | — (listed in §6) |

No member was given a "default" base: every address in the table is backed by
the recorded vote counts.

---

## 4. Method 3 — three confirmation points

The base `0x8004ADA0` is confirmed by three independent sources:

| # | Source | What it proves |
|---|---|---|
| 1 | **Boot EXE literal** — file offset `0xAC8`, runtime `0x800112C8` | The loader's canonical destination window is `0x8004ADA0`. This is independent of any runtime run. |
| 2 | **True Analogs run** — 6 capture windows of `build-trueanalogs/overlay_captures.json` (`0x8004C000`, `0x80067000`, `0x8007B000`, `0x80082000`, `0x80085000`, `0x80089000`) | Each window matches member 101 byte for byte and implies base `0x8004ADA0` (member offsets `+0x1260`, `+0x1C260`, `+0x30260`, `+0x37260`, `+0x3A260`, `+0x3E260`). |
| 3 | **KBM run + AC6 run** — 27 capture windows of `build-kbm-controls/` and `build-ac6-controls/` | All of them match container bytes that lie *outside* any member with a single constant delta `0x7E7ED5A0`. That delta places that region at `0x8004ADA0` as well, in two further runs and from a different source region. |

**Second member, byte by byte** (the alternative the plan allows for the third
point): two capture windows of the True Analogs run (`0x801C5000` and
`0x801C7000`) match **member 0** byte for byte and imply base `0x801C4B40`
(member offsets `+0x4C0` and `+0x24C0`). This resolves the earlier open
question about the `0x801C5xxx`/`0x801C7xxx` region: those bytes *do* come
from FDAT, they are member 0 loaded into a runtime-allocated window.

The twelve windows that match no container byte at all (`0x80002000`,
`0x80011000`, `0x80017000`, `0x8002A000`) are the EXE text and the
BIOS-resident region; they are correctly excluded.

Reproduce with `--capture` as shown in §1; the tool writes the per-window
result into `aot/re/true-analogs.slots.json` under `captures`.

---

## 5. The 62 members

`votes` is the number of distinct call targets that land on a prologue of the
member for the winning base, `runner-up` is the second best candidate,
`inside` is the number of call targets that fall inside the winning window.

| # | sectors | file offset | size | sha256 | load addr | method | conf. | votes | runner-up | prologues | jal | inside |
|---|---------|-------------|------|--------|-----------|--------|-------|-------|-----------|-----------|-----|--------|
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

## 6. Gate T-05 — verdict

### Verdict: **`PASS_DEGRADADO`**

**50 of the 62 non-empty members have a load address; 12 do not.** The gate
does **not** close 62/62, so no AOT profile may be authored from this table
until a human decides otherwise.

**The degradation is 50/62 mapped, not a collision.** The reason the profile
schema could not be used is recorded in blocker 5 below: 34 of the 50 mapped
members share an `(address, size)` pair with another member, because the game
loads one member at a time into a shared window. That is a property of the
game, not a hole in the RE table. Deviation **D-6** (approved) resolves it by
dropping the profile entirely and generating the overlay captures from this
table directly — see §7.

### Closure conditions (spec §4.2)

| # | Condition | Result |
|---|---|---|
| 1 | All 62 members have an address and the addresses do not overlap | **PARTIAL** — 50/62. The 50 addresses form two windows (`0x8004ADA0` and `0x801C4B40`); members of the same window overlap by design, because the game loads one member at a time into a shared buffer. |
| 2 | jal fit reaches ≥ 62/62 with an arrangement consistent with the caller | **PARTIAL** — 38/62 clear the framework's strict gate, 12 more agree with the family base at low confidence, 12 have no consensus. The two bases that do come out of the fit (`0x8004ADA0`, `0x801C4B40`) are the two the EXE and the captures point at, so the fit does not contradict the caller. |
| 3 | Third confirmation point recorded | **YES** — three independent points for `0x8004ADA0` (§4) plus a byte-exact confirmation of a second member (member 0). |
| 4 | Anti-compression sampling (every member checked) | **YES** — all 62 members were hashed and fitted; the members that fit do so with the disc bytes verbatim (byte-exact against the runtime captures for members 0 and 101), i.e. class A, no compression and no relocation observed. |
| 5 | The generated profile passes the pipeline extract against the real disc | **PENDING** — the profile does not exist yet; it is blocked by this gate (task T-08). |

### Unmapped members

| # | Size | Prologues | Call targets | Reason |
|---|---|---|---|---|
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

Payload accounting:

| Metric | Value |
|---|---|
| Total payload of the 62 members | `0x21D000` (2 215 936 B) |
| Mapped payload | `0x1CA800` (1 878 016 B, 84.8 %) |
| Unmapped payload | `0x52800` (337 920 B, 15.2 %) |
| Unmapped payload **with at least one MIPS prologue** | `0xC800` (51 200 B, 2.3 %) |
| Unmapped payload with **zero** prologues | `0x46000` (286 720 B, 12.9 %) |

The unmapped payload is dominated by member 100 (`0x45000` B), a pure data
structure with **zero** MIPS prologues and 3002 words that merely look like
`jal` — it is a pointer/script table, not code, and there is nothing in it
for an AOT compiler to translate. The remaining unmapped members hold 0–12
prologues each.

### Blockers and open decisions for the human

1. **R-2 abort trigger.** The plan stops the phase when more than 10 % of the
   payload stays unmapped. By *total* payload the figure is 15.2 % (above the
   trigger); by *code-bearing* payload it is 2.3 % (below it). The decision is
   the human's: accept the degraded table, or extend the RE to the data-only
   members.
2. **The `0x801C4B40` window is runtime-derived.** It is confirmed by the
   jal fit of 48 members and byte-exactly for member 0, but it is *not* a
   literal of the boot EXE, so its address may depend on the allocator. It
   must be shown to be stable across runs before it can be used as a static
   address in a profile. The twelve low-confidence members depend on it.
3. **Twelve low-confidence members.** Their own signal is below the strict
   gate; they are mapped by family consensus only. A profile could include
   them (the runtime CRC guard makes a wrong address fail safe) or leave them
   out.
4. **`COM\FDAT.T` members 201–204 are empty.** The EXE loads members
   `0xC9`–`0xCC` of `COM\FDAT.T` into the canonical window, but those member
   slots are empty in the table; the mission code that really runs comes from
   member 101 and from the gap regions described in §1. The loader therefore
   reads FDAT through more than one mechanism, and the member table alone does
   not describe every byte the game executes.
5. **The one-address-per-member model of the profile does not hold.** The
   50 mapped members only form **16 distinct `(address, size)` pairs**: the
   two `0x8004ADA0` members are unique, but the 48 members of the
   `0x801C4B40` family share 14 pairs, so **34 members would collide** under
   the profile schema (plan note N-1, which requires `(address, size)` to be
   unique per slot and makes the authoring tool fail otherwise). The reason is
   structural: the game loads one member at a time into a shared window, so
   several members legitimately share an address and a size. Only the two
   `0x8004ADA0` members can be expressed today as one
   `fixed_address_extents` image each. Before T-08 the profile model, the
   pipeline method or the scope of the family has to change — this is not a
   defect of the RE table.
   **Resolved by D-6:** the profile is dropped and the captures are generated
   from this table directly (§7). The static compiler keys every image by
   `(address, CRC)`, so the 34 collisions are no longer a problem.

### `re_notes` handoff (task T-08)

D-6 replaces the profile with the generator of §7, so there is no
`aot/profiles/true-analogs.json` to fill in. The RE table carries everything
the generator needs; the block below is the metadata the generator records in
its receipt (`.cache/aot-static/fdat-static.json`):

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

`unmapped` is the authoritative list: those members stay out of the build
and keep running interpreted.

### What is *not* claimed

- No 62/62 closure.
- No parity and no 100 % native promise.
- No claim that `0x801C4B40` is stable across runs.
- No mission-window acceptance figure yet: the "> 90 % of the mission window
  not interpreted" criterion is measured in phase E (PM-2), not here.

---

## 7. Phase B — building the static overlay (D-6)

### 7.1 Why the official profile flow is not used

The framework's AOT profile (`aot/overlays.json` +
`psxrecomp/tools/aot_overlay_pipeline.py`) identifies every image by its
`(address, size)` pair and **rejects two images that share one** with
`Duplicate configured source`. The FDAT loader does exactly that: 34 of the 50
mapped members share their `(address, size)` with another member.

The *static* compiler does not have that rule. `compile_overlays.py --static`
keys every image by `(address, image CRC)` and emits one translation unit per
variant, so two members with the same address and different bytes are two
variants of the same band, guarded by their own CRC.

D-6 therefore drops the profile and drives the compiler directly:

```
aot/re/true-analogs.slots.json ──► tools/build_fdat_static.py
                                          │
                                          ├─ captures v3 (.cache/aot-static/)
                                          └─ psxrecomp/tools/compile_overlays.py --static
                                                     │
                                                     └─ generated-trueanalogs/overlays_static.c
                                                        generated-trueanalogs/overlays_static_NNNN.c
```

The framework is used as a library (the cue → bin reader and the prologue
scanner) and is never modified.

### 7.2 The generator

```sh
python3 tools/build_fdat_static.py build \
  --disc "<your True Analogs .cue>" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --jobs 6
```

| Step | What happens |
|---|---|
| 1 | The cue is resolved to its data track with the framework's reader and hashed (SHA-1 + MD-5). |
| 2 | The digests are compared against `disc_sha1`/`disc_md5` of `aot/re/true-analogs.slots.json`. A mismatch exits **3** (*not applicable*); the build then stays fully interpreted. |
| 3 | `GG/COM/FDAT.T` is read and the payload of each of the **50 mapped** members is checked against the member's SHA-256 in the table. |
| 4 | One capture (schema `psxrecomp overlay capture v3`) is written per member: `load_addr`, `size`, `guard_bytes: 0`, `bytes_b64`, the prologue entries, and the `producer_ranges` with `strict_producer_ranges: true`. |
| 5 | `compile_overlays.py --static` compiles them and writes the dispatcher plus one translation unit per overlay. |
| 6 | The build is checked: `PSX_SHARD_RESULT ok=50 failed=0` and 50 distinct variants in the dispatcher. A receipt with hashes and counters (never bytes) is written to `.cache/aot-static/fdat-static.json`. |

**Prologue entries** are the framework's own `extract_generic.prologue_offsets`
(`addiu $sp,$sp,-N`, i.e. a real frame allocation), used as a library.

**Data islands.** Member 101 (`0x8004ADA0`, 286 720 B) mixes code with two
small data islands. Without an explicit exclusion the static extractor decodes
those words as instructions and the generated-C audit rejects the shard. The
generator therefore declares three producer intervals for that member instead
of one:

| Interval | Bytes | Content |
|---|---|---|
| `0x8004ADA0`–`0x8004ADB0` | 16 | code |
| `0x8004ADB0`–`0x8004ADC0` | 16 | **data**: the string `MISSION TIMER` |
| `0x8004ADC0`–`0x8004C190` | 12 976 | code |
| `0x8004C190`–`0x8004C1C0` | 48 | **data**: a pointer table and the string `Location Now` |
| `0x8004C1C0`–`0x80090DA0` | 285 664 | code |

Entries that fall inside an excluded island are dropped from the seed list.

### 7.3 Measured result (True Analogs v1.53, Linux x64, clang 23.1.5)

| Metric | Value |
|---|---|
| Members compiled | **50 / 50** (`PSX_SHARD_RESULT ok=50 failed=0 skipped=0`) |
| Variants in the dispatcher | **50** |
| Exact function identities | 65 221 |
| Isolated interior fragments | 8 (over 2 images) |
| Time to compile the shards | **13 s** (14 s including the disc read) |
| Generated C | **258.5 MB in 53 translation units** (the dispatcher alone is 18 MB) |
| Runtime build with the dispatcher linked | 70 s wall / 5 min CPU (`-j6`) |
| Runtime binary | **60.1 MB**, up from 16.5 MB without the dispatcher |
| `nm` evidence | `psx_overlay_dispatch`, `psx_overlay_static_find_variant` and 65 629 `ov_*` symbols present |

The 12 unmapped members (2 data members, 10 code members; **2.3 %** of the
code-bearing payload) stay interpreted by design.

### 7.4 The `PSX_AOT_STATIC` flag

`CMakeLists.txt` declares

```cmake
set(PSX_AOT_STATIC OFF CACHE BOOL
    "Link the AOT static overlay dispatcher (overlays_static.c)")
```

**OFF by default**: the stock and AC6 builds pass no `GAME_OVERLAY_STATIC_C`
at all and are bit-for-bit unchanged. When it is ON, the target links
`${PSX_GAME_C_DIR}/overlays_static.c`; the framework globs the
`overlays_static_NNNN.c` units beside it and defines
`PSX_HAS_OVERLAY_DISPATCH=1`.

`bootstrap-true-analogs.sh` and `bootstrap-kbm-controls.sh` run the generator
after `generate` and before `rebuild`:

| Generator result | Flag | `RESULT_AOT_STATIC` |
|---|---|---|
| exit 0 (shards built or reused) | `-DPSX_AOT_STATIC=ON` | `built` |
| exit 3 (the disc is not the one in the table) | not passed | `not-applicable` |
| any other exit | — | the bootstrap **aborts** (exit ≠ 0) |

A failure with a matching disc is a hard failure: the bootstrap never
silently falls back to an interpreted build.

### 7.5 Smoke test

25 s of headless boot + intro on the KBM profile (`build-kbm-controls`):

| Metric | Value |
|---|---|
| `interp_unsupported.midblock_count` | **0** |
| `interpreter.aborts` | **0** |
| `break_guest_vector.count` | **0** |
| `exit_origin` | `signal_sigterm` (the 25 s timeout) |
| native share (whole run) | 66.0 % |
| `overlay_static_entries` | 24 611 entries, 64 776 variants compiled in |

The dispatcher served **0** dispatches in that window, and that is expected:
the FDAT images are not resident in RAM yet during boot and intro (the FDAT
loader runs later, when a mission loads). The CRC guard behaved exactly as
designed — it refused to run statically-compiled code against RAM bytes that
are not the disc bytes it was compiled from, so the interpreter kept the
execution correct.

### 7.6 Limits and what is still open

- The **mission-window acceptance (> 90 % not interpreted)** was measured in
  phase E; see §7.7. It is met.
- 12 of 62 members stay interpreted (2.3 % of the code-bearing payload).
- The `0x801C4B40` window is runtime-derived; the CRC guard makes a wrong
  address fail safe, but it is not proven stable across runs.
- The build grows the binary from 16.5 MB to 60.1 MB and the incremental
  overlay step from 0 s to ~14 s (the shards) plus ~70 s (the runtime link).
- The stock disc and the AC6 profile have no AOT at all: the FDAT table
  describes the patched True Analogs disc, and any other disc is *not
  applicable* (exit 3).

### 7.7 Mission window (phase E, PM-2)

Measured on 2026-12-09 with the KBM/True Analogs build (`REFERENCE`, headless,
debug server) on the patched disc (`sha1 40e3843a…`). The driver enters
`Scenario Mode → NEW GAME → Raven test` with a fresh memory card and waits for
the player-poll signature `e8ffbd27` at `0x80079524`. The window is
`phase_profile window=60`, queried 65 s after the signature appeared; the
mission counter `0x801A5DC4` advanced and the signature was still present at
the end, so the whole window is an active mission.

| Metric (60 s window) | Static build | Baseline (`PSX_AOT_STATIC=OFF`) |
|---|---|---|
| `phase_profile` static | 33.77 % | 16.09 % |
| `phase_profile` interpreted | **1.29 %** | **33.73 %** |
| `phase_profile` GPU | 60.62 % | 47.88 % |
| static / (static + interpreted) | **96.3 %** | 32.3 % |
| statically dispatched FDAT calls | **24,907,591** | 0 |
| interpreted overlay hits | 166,452 | 11,591,909 |
| whole-run `native_share` | 81.52 % | 57.28 % |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 | 0 / 0 |

`overlay_static_entries` confirms the split: 16,118 entries in
`0x8004ADA0..0x80090DA0` (24.9 M hits) and 8,493 in
`0x801C4B40..0x80200000` (46.7 k hits), with **0** entries in the main-EXE
range `0x80011000..0x8003A000`. The baseline answers
`no static overlay dispatcher linked (GAME_OVERLAY_STATIC_C unset)`.

The acceptance target is met: **96.3 % of guest CPU time in the mission
window runs statically**, with the same disc, card and input sequence and only
`PSX_AOT_STATIC` changed. The 12 unmapped members stay interpreted; the
merged-capture measurement in §7.9 shows they are not the main residual.

### 7.8 Runtime captures (phase F)

The mission window covered the FDAT members that fit the slot table, but the
**save menu loads an image that matches no disc slot**. On 2026-12-09 that menu
ran the `0x80068848..0x80068890` loop at 79.7 % interpreted (474 M
instructions, 17–32 fps). The runtime capture store (schema v3) already records
the pages the guest executes, so `build_fdat_static.py` accepts
`--runtime-captures <store>` and merges those overlay pages into the static
build:

- pages below `0x8003A000` (main EXE, kernel) are ignored;
- exact duplicates and byte-identical sub-ranges of a mapped FDAT member are
  dropped;
- a page with the same `(address, size)` but different bytes becomes another
  variant of that band, which the static compiler keys by
  `(address, crc32)`.

The KBM/TA bootstraps pass `build-<profile>/overlay_captures.json` when it
exists, so a session's captures are folded into the next rebuild. Measured on
the 62-image build (50 FDAT + 12 runtime):

| Metric | Value |
|---|---|
| static images / shards | 62 / **62 OK, 0 failed** (13.7 s) |
| generated C | 338 MB, dispatcher 19 MB |
| linked binary | 66 MB |
| registered static entries | 29,100 (24,611 FDAT + 4,489 runtime) |
| dispatcher variants | 62 |
| whole-session `native_share` | **98.42 %** (was 89.49 %) |
| whole-session interpreted | **1.58 %** (was 10.51 %) |
| interpreted overlay hits | **1.12 M** (was 15.27 M) |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 |

The 12 unmapped FDAT members and any image the player has not exercised yet
remain interpreted until a session captures them. A runtime capture comes from
the player's own disc session; it lives under the gitignored build directory
and the receipt records only addresses, sizes and hashes.

---

### 7.9 Merged captures and whole-session measurement (2026-12-10)

The 2026-12-09 build used the twelve runtime images of the save-menu session.
A later session (garage, save load, `Eliminate Squatters` mission and ranking)
produced more overlay pages. The capture histories (`overlay_captures.json.d/`)
still held every earlier snapshot, so they were merged and deduplicated by
`(load address, size, bytes)`:

| Step | Result |
|---|---|
| Raw records across `overlay_captures.json` and its history | 63 |
| Overlay images after the runtime floor and dedupe | **44** |
| FDAT images | 50 |
| Dispatcher variants | **94** |
| Static output files | 99 |
| Linked binary | **78 MB** |

Measured on the same KBM/True Analogs build and disc:

| Metric (whole session) | Before (62 variants) | After (94 variants) |
|---|---|---|
| `native_share` | 98.42 % | **99.962 %** |
| interpreted | 1.58 % | **0.0375 %** |
| interpreter instructions | ~1.02 B | **2.81 M** |
| interpreted overlay hits | 1.12 M | **4,555** |
| registered static entries | 29,100 | **31,262** |
| `interp_unsupported` / `break_guest_vector` | 0 / 0 | 0 / 0 |

In a 10 s active-mission window the CPU split was 4,300 static / 121
interpreted samples — **97.26 %** static — and the save-menu loop
`0x80068848` is now static (14.9 M hits in the window). The earlier 96.3 %
mission-window figure was measured with the 62-variant build; the new build
adds the garage/menu images that were still interpreted then.

The 12 unmapped FDAT members did **not** appear among the hot interpreted
addresses of this session (boot, title, garage, save load, mission, ranking).
The overlay residual is 47 addresses and 4,555 hits, and none of the hot ones
falls in the `0x801C4B40` window. The residual is almost entirely BIOS/kernel
and EXE text plus a few low-count overlay variants; it is not the 12-member
payload. They remain excluded from the
static build and are documented as unused/unobserved for this disc, not as a
blocker.

Reproduce the merged build:

```sh
python3 tools/build_fdat_static.py build \
  --disc "disc/trueanalogs/Armored Core (USA) [TrueAnalogs].cue" \
  --game-toml config/kbm-controls.toml \
  --out-dir generated-trueanalogs \
  --cache-dir .cache/aot-static \
  --runtime-captures .cache/aot-static/runtime-captures-merged.json \
  --jobs 6
```

The merged store is built from the gitignored `build-*/overlay_captures.json`
and `build-*/overlay_captures.json.d/*.json` snapshots; it is local, like the
captures themselves. The bootstrap uses `build-<profile>/overlay_captures.json`,
so copy the merged store there (or pass it to the generator) before rebuilding.

## 8. Related documents

- [True Analogs patch](TRUE_ANALOGS.md) / [parche True Analogs](es/TRUE_ANALOGS.md)
- [Running the game](RUNNING.md) / [ejecutar el juego](es/RUNNING.md)
- [Status and FAQ](STATUS_AND_FAQ.md) / [estado y preguntas](es/STATUS_AND_FAQ.md)
- [Legal](LEGAL.md) — the shards and the captures are generated locally from
  your own disc and are never distributed.
