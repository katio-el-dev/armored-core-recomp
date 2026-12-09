**English** | [Español](es/AOT_OVERLAYS.md)

# AOT native overlays — loader reverse engineering

This document records the reverse engineering of the FDAT loader of Armored
Core (USA) SCUS-94182. It is the evidence document of phase A of the
`aot-native-overlays` work (plan tasks T-01 to T-05).

**This is not an AOT profile yet.** The profile authoring (`author` / `check`
subcommands, `aot/profiles/true-analogs.json`, staging and the CMake wiring)
is blocked until the gate at the bottom of this page is accepted by a human.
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

### `re_notes` handoff (task T-08)

The profile does not exist yet, so its `re_notes` block cannot be filled in
this phase. The RE table already carries everything the profile has to
repeat, and the block below is the text the authoring tool should emit:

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

`unmapped` is the authoritative list: those members stay out of `images[]`
and keep running interpreted.

### What is *not* claimed

- No 62/62 closure, no profile, no shard, no native-share figure.
- No parity and no 100 % native promise.
- No claim that `0x801C4B40` is stable across runs.

---

## 7. Related documents

- [True Analogs patch](TRUE_ANALOGS.md) / [parche True Analogs](es/TRUE_ANALOGS.md)
- [Status and FAQ](STATUS_AND_FAQ.md) / [estado y preguntas](es/STATUS_AND_FAQ.md)
- [Legal](LEGAL.md) — the shards and the profile are generated locally from
  your own disc and are never distributed.
