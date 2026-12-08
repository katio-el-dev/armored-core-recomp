**English** | [Español](es/DISCS.md)

# Disc formats and verification

Only **Armored Core (USA)**, serial **SCUS-94182**, is supported. The
repository does not include the disc; `bootstrap.sh` reads your own dump
locally.

## Supported inputs

| Input | Verification | Notes |
|---|---|---|
| `.chd` (recommended) | libchdr decodes the track; digests compared with `prepare_disc.known_*` | must be a raw CD CHD; a CHD made from a cooked ISO will not match |
| `.cue` + `.bin` | first BINARY track hashed and compared | keep every BIN referenced by the CUE; do not rename tracks |
| `.iso` (2048) | normalized to MODE2/2352; boot EXE SHA-1 checked | ECC is zeroed and audio tracks are absent |
| `.bin` alone | 2352 track hashed and compared | a CUE is preferable |

The hashes in `game.toml` are for the **decoded data track** (MODE2/2352), not
for the `.chd` container. Do not compare `sha1sum file.chd` with them.

## Verify first

```sh
python3 psxrecomp/psxrecomp_cli.py verify-disc \
  --config game.toml \
  --disc "/path/to/Armored Core (USA).chd"
```

Exit codes: 0 OK, 1 runtime, 2 usage, 3 disc verification failure.

## What the numbers mean

`prepare_disc.known_*` in `game.toml` contains the Redump digests for the USA
data track:

- size `524759424`
- md5 `9a1e568c12e921ec51fd65dbe8ed8c53`
- sha1 `13ca2ba5279ddf6cef410bea1d2184d5afb1c284`
- crc32 `f0e0806d`

For a CHD, the tool reads the uncompressed track through libchdr and hashes
that, so the container's own digest is irrelevant. For a CUE/BIN, it hashes
the first BINARY track. For an ISO, the conversion cannot match those digests
(ECC zeroed), so identity is checked against the extracted boot EXE
(`SCUS_941.82`, SHA-1 `ee884a2cb3ce30bc13255142fecd5a2f02ba04ad`).

## If verification fails

1. Confirm the region: only USA, SCUS-94182.
2. Confirm the dump is not a cooked/trimmed image.
3. For CUE+BIN, confirm the CUE points to the existing BINs and that all
   tracks are present.
4. Re-dump if the hashes are close but not equal.
5. Do not use `--skip-hash-check` to force a wrong dump. `bootstrap.sh` uses
   it only internally for the ISO path, after the boot EXE check.

## ISO caveat

A cooked ISO is accepted for convenience, not preservation. The conversion:

- rebuilds MODE2/2352 sectors with sync/header/subheader/EDC,
- zeroes ECC,
- cannot carry CDDA tracks.

Use CHD or CUE+BIN for a faithful dump.

## Paths with spaces

Always quote:

```sh
./bootstrap.sh --disc "/home/me/Roms/Armored Core (USA).chd"
```

## Where the disc goes

`bootstrap.sh` stages the working image under `disc/`, which is gitignored.
Do not commit it. The original dump is never modified.
