#!/usr/bin/env python3
"""build_fdat_static.py — build the Armored Core FDAT static overlay shards.

Phase B of the ``aot-native-overlays`` feature, deviation D-6.

Why this tool exists
--------------------
The official AOT profile flow (``aot/overlays.json`` +
``psxrecomp/tools/aot_overlay_pipeline.py``) cannot express the images the
Armored Core FDAT loader produces: two FDAT members share the same
``(address, size)`` pair but carry different bytes, and the profile loader
rejects that with ``Duplicate configured source``.  The static compiler
(``psxrecomp/tools/compile_overlays.py --static``) has no such rule — it keys
every image by ``(address, crc32)`` and emits one translation unit per
variant — so this tool skips the profile entirely: it reads the RE slot table
(``aot/re/true-analogs.slots.json``), turns every mapped member into a capture
(v3) and drives the static compiler itself.

The framework is used as a library (the cue -> bin reader and the prologue
scanner); it is never modified.

Nothing of the game is committed: the captures live in ``.cache/aot-static/``
and the generated C in ``generated-trueanalogs/``; both are gitignored.  The
receipt (``fdat-static.json``) holds hashes and counters only, never bytes.

Usage
-----
  python3 tools/build_fdat_static.py build --disc <patched cue> \\
      [--game-toml config/kbm-controls.toml] [--out-dir generated-trueanalogs]

Exit codes
----------
0   the shards were built (or reused) and are ready to link
1   the build failed; with a matching disc the caller must fail fast
2   usage error
3   the disc does not match the slot table: not applicable, build interpreted
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time

SECTOR = 2048
CONTAINER = "GG/COM/FDAT.T"
GAME_ID = "SCUS-94182"

#: Exit codes.
EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2
EXIT_NOT_APPLICABLE = 3

#: Intervals inside a mapped FDAT member that hold DATA, not code.
#:
#: The FDAT member that loads at 0x8004ADA0 mixes code with two small data
#: islands.  The static extractor sweeps the image for function starts, so
#: without an explicit exclusion it decodes the data words as instructions and
#: the generated-C audit rejects the shard ("unknown/bad targets").  The
#: intervals are keyed by (load_addr, size) so they only ever apply to the
#: exact member they were measured on; the member's own sha256 in the slot
#: table pins the bytes.
DATA_EXCLUSIONS = {
    (0x8004ADA0, 0x46000): (
        (0x8004ADB0, 0x8004ADC0,
         "data string 'MISSION TIMER' -- not code"),
        (0x8004C190, 0x8004C1C0,
         "data table and 'Location Now' string -- not code"),
    ),
}

#: Namespace of one compiled image variant inside overlays_static.c:
#: ``ov_<phys_addr>_<image_crc32>_<coverage_crc32>``.
VARIANT_RE = re.compile(r"ov_(?:s\d_)?([0-9A-F]{8})_([0-9A-F]{8})_([0-9A-F]{8})")

#: The machine-readable line the framework prints after a static build.
SHARD_RESULT_RE = re.compile(
    r"^PSX_SHARD_RESULT ok=(\d+) failed=(\d+) skipped=(\d+)", re.MULTILINE)


class BuildError(Exception):
    """The build failed (exit code 1)."""


class UsageError(Exception):
    """Bad command line (exit code 2)."""


class NotApplicable(Exception):
    """The disc does not match the slot table (exit code 3)."""


# ---------------------------------------------------------------------------
# paths
# ---------------------------------------------------------------------------

def repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def default_path(*parts: str) -> str:
    return os.path.join(repo_root(), *parts)


# ---------------------------------------------------------------------------
# framework access (the pinned psxrecomp submodule is used as a library and is
# never modified)
# ---------------------------------------------------------------------------

def framework():
    """Import the pinned framework helpers used by this tool.

    Raises BuildError when the submodule is missing: this tool reuses the
    framework implementation instead of copying it.
    """
    root = default_path("psxrecomp")
    if not os.path.isdir(root):
        raise BuildError(
            "the pinned psxrecomp submodule is missing at %s; run "
            "`git submodule update --init --recursive`" % root)
    for sub in (os.path.join(root, "tools"),
                os.path.join(root, "tools", "aot_overlay_spike")):
        if sub not in sys.path:
            sys.path.insert(0, sub)
    try:
        import extract_generic  # type: ignore
        import extract_overlays  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on the submodule
        raise BuildError("cannot import the framework helpers: %s" % exc)
    return extract_generic, extract_overlays


def resolve_disc(disc_path: str) -> dict:
    """Resolve a CUE to its data-track BIN and compute the disc digests.

    The cue -> bin resolution is delegated to the framework reader, never to
    a private heuristic (plan note N-3).
    """
    extract_generic, extract_overlays = framework()
    if not os.path.exists(disc_path):
        raise BuildError("disc not found: %s" % disc_path)
    if disc_path.lower().endswith(".cue"):
        bin_path, is_raw = extract_generic.parse_cue_datatrack(disc_path)
    else:
        bin_path, is_raw = disc_path, True
    if not os.path.exists(bin_path):
        raise BuildError("the data track referenced by %s is missing: %s"
                         % (disc_path, bin_path))
    sha1 = hashlib.sha1()
    md5 = hashlib.md5()
    with open(bin_path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha1.update(chunk)
            md5.update(chunk)
    return {
        "bin": os.path.abspath(bin_path),
        "raw": is_raw,
        "sha1": sha1.hexdigest(),
        "md5": md5.hexdigest(),
    }


def read_container(disc: dict) -> bytes:
    """Read the FDAT container out of the resolved disc."""
    _extract_generic, extract_overlays = framework()
    reader = extract_overlays.DiscReader(disc["bin"], raw=disc["raw"])
    try:
        for path, lba, size in extract_overlays.enumerate_files(reader):
            if path.upper() == CONTAINER:
                return reader.read_file_bytes(lba, size)
    finally:
        reader.close()
    raise BuildError("%s not found on the disc" % CONTAINER)


# ---------------------------------------------------------------------------
# slot table
# ---------------------------------------------------------------------------

def parse_slot_table(table: dict) -> dict:
    """Check the slot table is the schema this tool expects."""
    if table.get("schema") != "armored-core fdat slots v1":
        raise BuildError("unsupported slot table schema: %r"
                         % table.get("schema"))
    if table.get("game_id") != GAME_ID:
        raise BuildError("slot table is for %r, not %s"
                         % (table.get("game_id"), GAME_ID))
    for key in ("disc_sha1", "disc_md5"):
        if not table.get(key):
            raise BuildError("slot table has no %s" % key)
    return table


def load_slot_table(path: str) -> dict:
    """Read the RE slot table and check it is the schema this tool expects."""
    if not os.path.exists(path):
        raise BuildError("slot table not found: %s" % path)
    with open(path, "r", encoding="utf-8") as handle:
        table = json.load(handle)
    return parse_slot_table(table)


def disc_matches_table(disc: dict, table: dict) -> bool:
    """True when the disc's data track is the one the slot table describes."""
    return (disc["sha1"] == table["disc_sha1"] and
            disc["md5"] == table["disc_md5"])


# ---------------------------------------------------------------------------
# captures
# ---------------------------------------------------------------------------

def split_ranges(lo: int, hi: int, holes) -> list:
    """Split [lo, hi) around the half-open ``holes``, keeping the order."""
    ranges = [(lo, hi)]
    for start, end in holes:
        ranges = [(a, b) for left, right in ranges
                  for a, b in [(left, min(right, start)),
                               (max(left, end), right)] if a < b]
    return ranges


def producer_ranges_for(load_addr: int, size: int) -> list:
    """The half-open producer intervals of one member.

    A member without data islands owns exactly its own image.  A member with
    them owns the image minus the data islands, so the static extractor never
    seeds, discovers or guards a byte it does not own.
    """
    holes = DATA_EXCLUSIONS.get((load_addr, size), ())
    return split_ranges(load_addr, load_addr + size,
                        [(start, end) for start, end, _reason in holes])


def exclusions_for(load_addr: int, size: int) -> list:
    """The data islands of one member, as (start, end, reason)."""
    return list(DATA_EXCLUSIONS.get((load_addr, size), ()))


def scan_prologues(payload: bytes) -> list:
    """Offsets of the stack-frame prologues of one image.

    The framework's own scanner (``extract_generic.prologue_offsets``) is used
    when the submodule is present; the local fallback is the same rule:
    ``addiu $sp, $sp, -N`` with a negative immediate, i.e. a function that
    really allocates a frame.
    """
    try:
        extract_generic, _extract_overlays = framework()
    except BuildError:
        extract_generic = None
    if extract_generic is not None:
        return list(extract_generic.prologue_offsets(payload))
    prologues = []
    for offset in range(0, len(payload) - 3, 4):
        word = struct.unpack_from("<I", payload, offset)[0]
        if (word >> 16) == 0x27BD and (word & 0x8000):
            prologues.append(offset)
    return prologues


def as_int(value) -> int:
    """Read an address or size from the slot table.

    The table spells them as hex strings ("0x46000"); the receipt and the
    tests use plain integers. Both are accepted.
    """
    if isinstance(value, str):
        return int(value, 16)
    return int(value)


def build_capture(slot: dict, payload: bytes) -> dict:
    """Turn one mapped FDAT member into an overlay capture (v3).

    The capture carries the member's bytes, its prologue entries and its
    producer intervals.  ``guard_bytes`` is 0: the member is a whole FDAT
    payload, not a runtime capture with appended delay-slot guards.
    """
    load_addr = as_int(slot["load_addr"])
    size = len(payload)
    ranges = producer_ranges_for(load_addr, size)

    prologues = scan_prologues(payload)
    entries = sorted({load_addr + offset for offset in prologues})
    # An entry outside a producer interval belongs to a data island: it is not
    # code this image owns, so it is not a seed.
    entries = [entry for entry in entries
               if any(lo <= entry < hi for lo, hi in ranges)]
    if not entries:
        raise BuildError("member %d at 0x%08X has no prologue entry"
                         % (slot["index"], load_addr))

    hex_entries = ["0x%08X" % entry for entry in entries]
    return {
        "schema": "psxrecomp overlay capture v3",
        "load_addr": "0x%08X" % load_addr,
        "size": size,
        "guard_bytes": 0,
        "bytes_b64": base64.b64encode(payload).decode("ascii"),
        "dispatch_entry_pcs": hex_entries,
        "function_entry_pcs": hex_entries,
        "static_discovery_entry_pcs": hex_entries,
        "seeds": hex_entries,
        "producer_ranges": [{"start": "0x%08X" % lo, "end": "0x%08X" % hi}
                            for lo, hi in ranges],
        "strict_producer_ranges": True,
    }


def build_captures(container: bytes, table: dict) -> list:
    """Build one capture per mapped member of the slot table.

    Every member's sha256 is checked against the table: the table is derived
    from this disc, so a mismatch means the table drifted, not the disc.
    """
    captures = []
    for slot in table["slots"]:
        if not slot.get("load_addr"):
            continue
        offset = as_int(slot["file_offset"])
        size = as_int(slot["size"])
        if offset + size > len(container):
            raise BuildError("member %d runs past the container"
                             % slot["index"])
        payload = container[offset:offset + size]
        digest = hashlib.sha256(payload).hexdigest()
        if digest != slot["sha256"]:
            raise BuildError(
                "member %d sha256 %s does not match the slot table (%s)"
                % (slot["index"], digest, slot["sha256"]))
        captures.append(build_capture(slot, payload))
    return captures


# ---------------------------------------------------------------------------
# static output inspection
# ---------------------------------------------------------------------------

def count_variants(dispatcher: str) -> int:
    """Number of distinct image variants the dispatcher declares."""
    return len({match.group(0) for match in VARIANT_RE.finditer(dispatcher)})


def static_outputs(out_dir: str) -> list:
    """The static overlay files compile_overlays.py --static wrote."""
    if not os.path.isdir(out_dir):
        return []
    stem = "overlays_static"
    names = []
    for entry in sorted(os.listdir(out_dir)):
        if entry == stem + ".c":
            names.append(os.path.join(out_dir, entry))
        elif re.fullmatch(re.escape(stem) + r"_\d{4}\.c", entry):
            names.append(os.path.join(out_dir, entry))
    return names


def remove_static_outputs(out_dir: str) -> int:
    """Delete the previous static overlay output. Returns the file count."""
    removed = 0
    for path in static_outputs(out_dir):
        os.remove(path)
        removed += 1
    return removed


def file_digest(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ---------------------------------------------------------------------------
# the static compile
# ---------------------------------------------------------------------------

def run_static_compile(args, captures_path: str, log_path: str) -> dict:
    """Drive ``compile_overlays.py --static`` and return its verdict.

    The compiler's output is teed to stdout and to the log file so a failed
    build leaves the evidence behind.
    """
    script = os.path.join(default_path("psxrecomp"), "tools", "compile_overlays.py")
    if not os.path.exists(script):
        raise BuildError("the framework compiler is missing: %s" % script)
    recompiler = os.path.abspath(args.recompiler)
    runtime_include = os.path.abspath(args.runtime_include)
    if not os.path.exists(recompiler):
        raise BuildError("the recompiler is missing: %s (build "
                         "psxrecomp/recompiler first)" % recompiler)
    if not os.path.isdir(runtime_include):
        raise BuildError("the runtime include dir is missing: %s"
                         % runtime_include)

    command = [
        sys.executable, script,
        "--static",
        "--captures", captures_path,
        "--game-toml", os.path.abspath(args.game_toml),
        "--recompiler", recompiler,
        "--runtime-include", runtime_include,
        "--project-root", os.path.abspath(args.project_root),
        "--out-dir", os.path.abspath(args.out_dir),
        "--compiler", args.compiler,
        "--jobs", str(args.jobs),
        "--force",
    ]
    started = time.time()
    lines = []
    with open(log_path, "w", encoding="utf-8") as log:
        log.write("$ %s\n" % " ".join(command))
        log.flush()
        process = subprocess.Popen(command, stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True,
                                   bufsize=1)
        assert process.stdout is not None
        for line in process.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            lines.append(line)
            log.write(line)
            log.flush()
        code = process.wait()
    elapsed = time.time() - started
    text = "".join(lines)
    match = None
    for match in SHARD_RESULT_RE.finditer(text):
        pass
    if code != 0:
        raise BuildError("compile_overlays.py --static failed (exit %d); "
                         "see %s" % (code, log_path))
    if match is None:
        raise BuildError("compile_overlays.py --static printed no "
                         "PSX_SHARD_RESULT line; see %s" % log_path)
    return {
        "command": command,
        "exit_code": code,
        "ok": int(match.group(1)),
        "failed": int(match.group(2)),
        "skipped": int(match.group(3)),
        "seconds": round(elapsed, 1),
        "log": log_path,
    }


# ---------------------------------------------------------------------------
# build
# ---------------------------------------------------------------------------

def cmd_build(args) -> int:
    table_path = os.path.abspath(args.table)
    table = load_slot_table(table_path)
    disc = resolve_disc(os.path.abspath(args.disc))

    print("disc            : %s" % os.path.basename(disc["bin"]))
    print("disc sha1       : %s" % disc["sha1"])
    print("disc md5        : %s" % disc["md5"])

    if not disc_matches_table(disc, table):
        print("AOT_PROFILE_MATCH=no")
        print("error: the slot table describes the disc whose data track has "
              "sha1 %s / md5 %s, but this disc has sha1 %s / md5 %s."
              % (table["disc_sha1"], table["disc_md5"], disc["sha1"],
                 disc["md5"]))
        print("  None of its images apply to this disc, so no native overlay "
              "code can be built for it.")
        print("RESULT_AOT_STATIC=not-applicable")
        return EXIT_NOT_APPLICABLE
    print("AOT_PROFILE_MATCH=yes")

    container = read_container(disc)
    captures = build_captures(container, table)
    mapped = len(captures)
    unmapped = len(table.get("unmapped", []))
    payload = sum(capture["size"] for capture in captures)
    print("members         : %d mapped, %d unmapped" % (mapped, unmapped))
    print("payload         : %d bytes" % payload)

    cache_dir = os.path.abspath(args.cache_dir)
    os.makedirs(cache_dir, exist_ok=True)
    captures_path = os.path.join(cache_dir, "fdat-captures.json")
    with open(captures_path, "w", encoding="utf-8") as handle:
        json.dump(captures, handle, indent=1)
        handle.write("\n")
    captures_sha = file_digest(captures_path)
    print("captures        : %s (%d bytes)"
          % (captures_path, os.path.getsize(captures_path)))

    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    receipt_path = os.path.join(cache_dir, "fdat-static.json")

    receipt = {
        "schema": "armored-core fdat static build receipt v1",
        "game_id": GAME_ID,
        "state": "built",
        "disc": {
            "sha1": disc["sha1"],
            "md5": disc["md5"],
        },
        "slot_table": {
            "path": os.path.relpath(table_path, repo_root()),
            "sha256": file_digest(table_path),
            "mapped": mapped,
            "unmapped": unmapped,
        },
        "captures": {
            "path": os.path.relpath(captures_path, repo_root()),
            "sha256": captures_sha,
            "bytes": os.path.getsize(captures_path),
        },
        "payload_bytes": payload,
        "members": [],
        "outputs": [],
    }

    # A previous build of the very same captures can be reused.
    if not args.force and os.path.exists(receipt_path):
        previous = read_receipt(receipt_path)
        if (previous and previous.get("state") in ("built", "reused") and
                previous.get("captures", {}).get("sha256") == captures_sha):
            if outputs_match(previous, out_dir):
                previous["state"] = "reused"
                previous["reused_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
                write_receipt(receipt_path, previous)
                print("shards          : reused from %s" % receipt_path)
                print("variants        : %d" % previous.get("variants", 0))
                print("RESULT_AOT_STATIC=built")
                return EXIT_OK

    removed = remove_static_outputs(out_dir)
    if removed:
        print("shards          : removed %d stale output file(s)" % removed)

    verdict = run_static_compile(args, captures_path,
                                 os.path.join(cache_dir, "compile.log"))
    print("shards          : ok=%d failed=%d skipped=%d in %.1fs"
          % (verdict["ok"], verdict["failed"], verdict["skipped"],
             verdict["seconds"]))
    if verdict["failed"]:
        raise BuildError("compile_overlays.py --static reported %d failed "
                         "shard(s)" % verdict["failed"])
    if verdict["ok"] != mapped:
        raise BuildError("compile_overlays.py --static built %d shard(s), "
                         "expected %d" % (verdict["ok"], mapped))

    dispatcher = os.path.join(out_dir, "overlays_static.c")
    if not os.path.exists(dispatcher):
        raise BuildError("the static dispatcher is missing: %s" % dispatcher)
    with open(dispatcher, "r", encoding="utf-8", errors="replace") as handle:
        variants = count_variants(handle.read())
    print("variants        : %d" % variants)
    if variants != mapped:
        raise BuildError("the dispatcher declares %d variant(s), expected %d"
                         % (variants, mapped))

    outputs = []
    total = 0
    for path in static_outputs(out_dir):
        size = os.path.getsize(path)
        total += size
        outputs.append({
            "path": os.path.relpath(path, repo_root()),
            "bytes": size,
            "sha256": file_digest(path),
        })
    print("output          : %d file(s), %.1f MB"
          % (len(outputs), total / (1 << 20)))

    receipt["state"] = "built"
    receipt["variants"] = variants
    receipt["compile"] = {
        "command": verdict["command"],
        "ok": verdict["ok"],
        "failed": verdict["failed"],
        "skipped": verdict["skipped"],
        "seconds": verdict["seconds"],
    }
    receipt["outputs"] = outputs
    receipt["output_bytes"] = total
    receipt["members"] = member_receipts(table)
    write_receipt(receipt_path, receipt)
    print("receipt         : %s" % receipt_path)
    print("RESULT_AOT_STATIC=built")
    return EXIT_OK


def member_receipts(table: dict) -> list:
    """Per-member metadata for the receipt: addresses, sizes and hashes."""
    members = []
    for slot in table["slots"]:
        if not slot.get("load_addr"):
            continue
        load_addr = as_int(slot["load_addr"])
        size = as_int(slot["size"])
        members.append({
            "index": slot["index"],
            "load_addr": slot["load_addr"],
            "size": size,
            "sha256": slot["sha256"],
            "producer_ranges": [
                {"start": "0x%08X" % lo, "end": "0x%08X" % hi}
                for lo, hi in producer_ranges_for(load_addr, size)],
            "excluded": [
                {"start": "0x%08X" % start, "end": "0x%08X" % end,
                 "reason": reason}
                for start, end, reason in exclusions_for(load_addr, size)],
        })
    return members


def read_receipt(path: str):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def write_receipt(path: str, receipt: dict) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2, sort_keys=True)
        handle.write("\n")


def outputs_match(receipt: dict, out_dir: str) -> bool:
    """True when the recorded outputs are still on disk, unchanged."""
    outputs = receipt.get("outputs") or []
    if not outputs:
        return False
    for entry in outputs:
        path = os.path.join(repo_root(), entry["path"])
        if not os.path.exists(path):
            return False
        if os.path.getsize(path) != entry.get("bytes"):
            return False
    return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="build_fdat_static.py",
        description="Build the Armored Core FDAT static overlay shards from "
                    "the RE slot table (aot-native-overlays phase B, D-6).")
    sub = parser.add_subparsers(dest="command")

    build = sub.add_parser("build", help="build the static overlay shards")
    build.add_argument("--disc", required=True,
                       help="path to the patched cue (or bin) of the disc")
    build.add_argument("--table", default=default_path(
        "aot", "re", "true-analogs.slots.json"),
        help="RE slot table (default: aot/re/true-analogs.slots.json)")
    build.add_argument("--game-toml", default=default_path(
        "config", "kbm-controls.toml"),
        help="game config the shards are compiled against "
             "(default: config/kbm-controls.toml)")
    build.add_argument("--out-dir", default=default_path("generated-trueanalogs"),
                       help="where overlays_static.c is written "
                            "(default: generated-trueanalogs)")
    build.add_argument("--cache-dir", default=default_path(".cache", "aot-static"),
                       help="scratch dir for the captures and the receipt "
                            "(default: .cache/aot-static)")
    build.add_argument("--recompiler", default=default_path(
        "psxrecomp", "recompiler", "build", "psxrecomp-game"),
        help="the psxrecomp-game binary")
    build.add_argument("--runtime-include", default=default_path(
        "psxrecomp", "runtime", "include"),
        help="the framework runtime include dir")
    build.add_argument("--project-root", default=repo_root(),
                       help="the project root the recompiler resolves the "
                            "BIOS profile against")
    build.add_argument("--compiler", choices=["gcc", "tcc"], default="gcc",
                       help="the overlay compiler (default: gcc)")
    build.add_argument("--jobs", type=int, default=6,
                       help="parallel shard workers (default: 6)")
    build.add_argument("--force", action="store_true",
                       help="rebuild even when a valid receipt exists")
    build.set_defaults(func=cmd_build)
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_usage(sys.stderr)
        print("RESULT_AOT_STATIC=error", file=sys.stderr)
        return EXIT_USAGE
    try:
        return args.func(args)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("RESULT_AOT_STATIC=error", file=sys.stderr)
        return EXIT_USAGE
    except NotApplicable as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("RESULT_AOT_STATIC=not-applicable", file=sys.stderr)
        return EXIT_NOT_APPLICABLE
    except BuildError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("RESULT_AOT_STATIC=failed", file=sys.stderr)
        return EXIT_FAILED
    except BrokenPipeError:  # pragma: no cover
        return EXIT_FAILED


if __name__ == "__main__":
    sys.exit(main())
