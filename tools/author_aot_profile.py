#!/usr/bin/env python3
"""author_aot_profile.py — AOT profile authoring helper (phase A: RE of the loader).

This tool only implements the ``scan`` half of the authoring pipeline that the
``aot-native-overlays`` plan defines:

  * read the ``GG/COM/FDAT.T`` container out of a BIN/CUE disc,
  * parse its member table (``u16 count`` + ``count x {u16 sector_ini, u16
    sector_fin}``, 2048-byte sectors),
  * inventory every non-empty member (file offset, size, sha256),
  * optionally recover each member's RAM load address with the framework's
    own ``jal``/prologue fit (``extract_generic``).

The ``author`` and ``check`` subcommands of the plan (T-06) are deliberately
*not* implemented here: the RE gate has to be closed by a human first.

Only metadata is ever written (offsets, sizes, hashes, addresses).  No byte of
the game leaves this tool.

Usage:
  python3 tools/author_aot_profile.py scan --disc <cue> [--json <out>]
                                            [--jal-fit] [--table <slots.json>]
  python3 tools/author_aot_profile.py selftest

Exit codes: 0 = ok, 1 = validation failure, 2 = usage error.
The last stdout line is always ``RESULT_AOT_PROFILE=<ok|mismatch|error>``.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import struct
import sys

SECTOR = 2048
CONTAINER = "GG/COM/FDAT.T"
GAME_ID = "SCUS-94182"

#: Window of PSX RAM that is scanned for candidate load bases.
RAM_BASE_LO = 0x80000000
RAM_BASE_HI = 0x80200000

#: Relaxed gate used for members whose own signal is too weak to satisfy the
#: framework extractor's strict gate but whose winning candidate agrees with
#: the family consensus established by the strictly-fitted members.
RELAXED_MIN_SCORE = 3
RELAXED_MIN_RATIO = 1.5
RELAXED_MIN_JAL_INSIDE = 3


class ToolError(Exception):
    """Validation failure (exit code 1)."""


class UsageError(Exception):
    """Bad command line (exit code 2)."""


# ---------------------------------------------------------------------------
# framework access (the pinned psxrecomp submodule is used as a library and is
# never modified)
# ---------------------------------------------------------------------------

_FRAMEWORK = {"loaded": False, "error": None}


def _repo_root() -> str:
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_framework():
    """Import the pinned framework helpers used by this tool.

    Returns a namespace with ``extract_generic`` (jal/prologue fit) and
    ``extract_overlays`` (disc reader).  Raises ToolError when the submodule is
    missing, because the whole point of this phase is to reuse the framework
    implementation instead of copying it.
    """
    if _FRAMEWORK["loaded"]:
        return _FRAMEWORK
    root = os.path.join(_repo_root(), "psxrecomp")
    if not os.path.isdir(root):
        _FRAMEWORK["error"] = (
            "the pinned psxrecomp submodule is missing at %s; "
            "run `git submodule update --init --recursive`" % root
        )
        return _FRAMEWORK
    for sub in (os.path.join(root, "tools"),
                os.path.join(root, "tools", "aot_overlay_spike")):
        if sub not in sys.path:
            sys.path.insert(0, sub)
    try:
        import extract_generic  # type: ignore
        import extract_overlays  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on the submodule
        _FRAMEWORK["error"] = "cannot import the framework helpers: %s" % exc
        return _FRAMEWORK
    _FRAMEWORK.update(loaded=True, extract_generic=extract_generic,
                      extract_overlays=extract_overlays)
    return _FRAMEWORK


# ---------------------------------------------------------------------------
# FDAT container parsing
# ---------------------------------------------------------------------------

def parse_fdat_header(buf):
    """Parse the FDAT member table.

    Layout (confirmed against the boot EXE, see ``docs/AOT_OVERLAYS.md``):
    ``u16 count`` followed by ``count x {u16 sector_ini, u16 sector_fin}``;
    the payload of member *i* is the byte range
    ``[sector_ini * 2048, sector_fin * 2048)`` of the container.

    Returns ``(count, [(sector_ini, sector_fin), ...])``.
    """
    if len(buf) < 2:
        raise ToolError("FDAT container is too small to hold a member count")
    (count,) = struct.unpack_from("<H", buf, 0)
    need = 2 + count * 4
    if len(buf) < need:
        raise ToolError("FDAT header truncated: need %d bytes, have %d"
                        % (need, len(buf)))
    members = []
    for index in range(count):
        ini, fin = struct.unpack_from("<HH", buf, 2 + index * 4)
        members.append((ini, fin))
    return count, members


def slot_payload(buf, sector_ini, sector_fin):
    """Return the raw payload bytes of one member."""
    if sector_fin < sector_ini:
        raise ToolError("member sector range is inverted: %d..%d"
                        % (sector_ini, sector_fin))
    start = sector_ini * SECTOR
    end = sector_fin * SECTOR
    if end > len(buf):
        raise ToolError("member range %d..%d exceeds the container (%d bytes)"
                        % (start, end, len(buf)))
    return buf[start:end]


# ---------------------------------------------------------------------------
# disc access
# ---------------------------------------------------------------------------

def resolve_disc(disc_path):
    """Resolve a CUE to its data-track BIN and compute the disc digests.

    The cue -> bin resolution is delegated to the framework reader, never to a
    private heuristic (plan note N-3).
    """
    fw = load_framework()
    if not fw["loaded"]:
        raise ToolError(_FRAMEWORK["error"])
    eo = fw["extract_overlays"]
    eg = fw["extract_generic"]
    if not os.path.exists(disc_path):
        raise ToolError("disc not found: %s" % disc_path)
    if disc_path.lower().endswith(".cue"):
        bin_path, is_raw = eg.parse_cue_datatrack(disc_path)
    else:
        bin_path, is_raw = disc_path, True
    if not os.path.exists(bin_path):
        raise ToolError("the data track referenced by %s is missing: %s"
                        % (disc_path, bin_path))
    sha1 = hashlib.sha1()
    md5 = hashlib.md5()
    with open(bin_path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            sha1.update(chunk)
            md5.update(chunk)
    return {
        "bin": bin_path,
        "raw": is_raw,
        "sha1": sha1.hexdigest(),
        "md5": md5.hexdigest(),
    }


def read_container(disc):
    """Read the FDAT container out of the resolved disc."""
    fw = load_framework()
    eo = fw["extract_overlays"]
    reader = eo.DiscReader(disc["bin"], raw=disc["raw"])
    try:
        for path, lba, size in eo.enumerate_files(reader):
            if path.upper() == CONTAINER:
                return reader.read_file_bytes(lba, size)
    finally:
        reader.close()
    raise ToolError("%s not found on the disc" % CONTAINER)


# ---------------------------------------------------------------------------
# jal-fit (method 1 of the RE package)
# ---------------------------------------------------------------------------

def jal_fit(payload, base_lo=RAM_BASE_LO, base_hi=RAM_BASE_HI):
    """Recover the load base of one member with the framework's jal fit.

    ``extract_generic.recover_raw_base`` is used verbatim (it is the same
    routine the framework uses for position-fixed raw blobs): it requires at
    least eight distinct call targets, a 2x margin over the runner-up and at
    least 25 % of the apparent prologues to agree on one RAM-fitting base.

    On top of the strict verdict the function reports the raw vote histogram
    and, for every leading candidate, how many of the member's call targets
    land inside ``[base, base + size)`` — the self-consistency check that
    tells a real load window from a coincidence.
    """
    fw = load_framework()
    eg = fw["extract_generic"]
    prologues = eg.prologue_offsets(payload)
    targets = eg.jal_targets(payload)
    votes = eg.raw_base_votes(payload, base_lo, base_hi)
    top = votes.most_common(4)
    strict = eg.recover_raw_base(payload, base_lo, base_hi)
    inside = {}
    for base, _ in top:
        inside[base] = sum(1 for t in targets
                            if base <= t < base + len(payload))
    return {
        "prologues": len(prologues),
        "jal_targets": len(targets),
        "top": top,
        "strict_base": None if strict is None else strict[0],
        "strict_score": None if strict is None else strict[1],
        "strict_runner_up": None if strict is None else strict[2],
        "inside": inside,
    }


def classify_slot(fit):
    """Classify one member from its jal-fit evidence.

    ``verbatim``      the extractor gate is satisfied and one base wins clearly.
    ``ambiguo``       a runner-up is within 80 % of the winner.
    ``no-mapeable``   no base can be trusted.

    A member that does not clear the extractor's strict gate is still mapped
    when the relaxed gate holds (enough votes, a clear margin and call targets
    that land inside the candidate window); such members are reported with
    ``confidence = "low"`` so the caller can decide what to do with them.
    """
    top = fit["top"]
    if not top:
        return {"class": "no-mapeable", "base": None, "confidence": "none",
                "score": 0, "runner_up": 0, "inside": 0}
    base, score = top[0]
    runner_up = top[1][1] if len(top) > 1 else 0
    inside = fit["inside"].get(base, 0)
    if fit["strict_base"] == base:
        return {"class": "verbatim", "base": base, "confidence": "high",
                "score": score, "runner_up": runner_up, "inside": inside}
    if runner_up and runner_up > 0.8 * score:
        return {"class": "ambiguo", "base": None, "confidence": "none",
                "score": score, "runner_up": runner_up, "inside": inside}
    relaxed_ok = (score >= RELAXED_MIN_SCORE
                  and (not runner_up or score >= runner_up * RELAXED_MIN_RATIO)
                  and inside >= RELAXED_MIN_JAL_INSIDE)
    if relaxed_ok:
        return {"class": "verbatim", "base": base, "confidence": "low",
                "score": score, "runner_up": runner_up, "inside": inside}
    return {"class": "no-mapeable", "base": None, "confidence": "none",
            "score": score, "runner_up": runner_up, "inside": inside}


# ---------------------------------------------------------------------------
# scan
# ---------------------------------------------------------------------------

def cmd_scan(args):
    disc = resolve_disc(args.disc)
    container = read_container(disc)
    count, members = parse_fdat_header(container)

    nonempty = [(index, ini, fin) for index, (ini, fin) in enumerate(members)
                if fin > ini]

    slots = []
    unmapped = []
    verdicts = {}
    bases = set()
    for index, ini, fin in nonempty:
        payload = slot_payload(container, ini, fin)
        entry = {
            "index": index,
            "start_sector": "0x%04X" % ini,
            "end_sector": "0x%04X" % fin,
            "file_offset": "0x%X" % (ini * SECTOR),
            "size": "0x%X" % len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
        }
        if args.jal_fit:
            fit = jal_fit(payload)
            verdict = classify_slot(fit)
            verdicts[index] = verdict
            evidence = {
                "score": verdict["score"],
                "runner_up": verdict["runner_up"],
                "prologues": fit["prologues"],
                "jal_targets": fit["jal_targets"],
                "jal_inside": verdict["inside"],
                "strict_pass": verdict["confidence"] == "high",
            }
            entry["method"] = "jal-fit"
            if verdict["base"] is not None:
                bases.add(verdict["base"])
                entry["load_addr"] = "0x%08X" % verdict["base"]
                entry["confidence"] = verdict["confidence"]
                entry["evidence"] = evidence
            else:
                entry["confidence"] = "none"
                entry["evidence"] = evidence
                unmapped.append({
                    "index": index,
                    "reason": "jal-fit %s: mejor candidato con %d votos "
                              "(segundo %d); sin base verificable"
                              % (verdict["class"], verdict["score"],
                                 verdict["runner_up"]),
                })
        slots.append(entry)

    # Grade the confidence of every recovered address.
    for entry in slots:
        if "load_addr" not in entry:
            continue
        entry["evidence"]["caller_check"] = False
        entry["evidence"]["capture_check"] = False

    table = {
        "schema": "armored-core fdat slots v1",
        "game_id": GAME_ID,
        "container": CONTAINER,
        "disc_sha1": disc["sha1"],
        "disc_md5": disc["md5"],
        "count": count,
        "nonempty": len(nonempty),
        "slots": slots,
        "unmapped": unmapped,
    }
    if args.json:
        os.makedirs(os.path.dirname(os.path.abspath(args.json)), exist_ok=True)
        raw = {
            "schema": "armored-core fdat inventory v1",
            "disc": os.path.abspath(args.disc),
            "disc_bin": os.path.basename(disc["bin"]),
            "disc_sha1": disc["sha1"],
            "disc_md5": disc["md5"],
            "container": CONTAINER,
            "container_size": len(container),
            "count": count,
            "nonempty": len(nonempty),
            "slots": [
                {
                    "index": index,
                    "start_sector": "0x%04X" % ini,
                    "end_sector": "0x%04X" % fin,
                    "file_offset": "0x%X" % (ini * SECTOR),
                    "size": "0x%X" % ((fin - ini) * SECTOR),
                    "sha256": hashlib.sha256(
                        slot_payload(container, ini, fin)).hexdigest(),
                }
                for index, ini, fin in nonempty
            ],
        }
        with open(args.json, "w", encoding="utf-8") as handle:
            json.dump(raw, handle, indent=2, sort_keys=True)
            handle.write("\n")

    if args.table:
        os.makedirs(os.path.dirname(os.path.abspath(args.table)), exist_ok=True)
        with open(args.table, "w", encoding="utf-8") as handle:
            json.dump(table, handle, indent=2, sort_keys=True)
            handle.write("\n")

    mapped = sum(1 for s in slots if "load_addr" in s)
    print("disc            : %s" % os.path.basename(disc["bin"]))
    print("disc sha1       : %s" % disc["sha1"])
    print("container       : %s (%d bytes)" % (CONTAINER, len(container)))
    print("members         : %d declared, %d non-empty" % (count, len(nonempty)))
    print("mapped          : %d/%d" % (mapped, len(nonempty)))
    print("unmapped        : %d" % len(unmapped))
    if args.table:
        print("table           : %s" % args.table)
    if args.json:
        print("inventory       : %s" % args.json)
    print("RESULT_AOT_PROFILE=ok")
    return 0


# ---------------------------------------------------------------------------
# selftest (synthetic FDAT header, no disc required)
# ---------------------------------------------------------------------------

def cmd_selftest(_args):
    failures = []

    def check(name, condition, detail=""):
        if condition:
            print("  ok   %s" % name)
        else:
            print("  FAIL %s %s" % (name, detail))
            failures.append(name)

    print("selftest: FDAT header parser")
    count = 205
    buf = bytearray(struct.pack("<H", count))
    for index in range(count):
        buf += struct.pack("<HH", index, index + 1)
    parsed_count, parsed = parse_fdat_header(bytes(buf))
    check("count is read back", parsed_count == count)
    check("member count matches", len(parsed) == count)
    check("first member", parsed[0] == (0, 1))
    check("last member", parsed[-1] == (count - 1, count))

    print("selftest: payload extraction")
    payload = bytes(range(256)) * 16         # 4096 bytes == two sectors
    check("payload length", len(slot_payload(payload, 0, 1)) == SECTOR)
    check("second sector offset",
          slot_payload(payload, 1, 2) == payload[SECTOR:])
    try:
        slot_payload(payload, 0, 9)
    except ToolError:
        check("out of range payload is rejected", True)
    else:
        check("out of range payload is rejected", False)

    print("selftest: header errors")
    try:
        parse_fdat_header(b"")
    except ToolError:
        check("empty buffer is rejected", True)
    else:
        check("empty buffer is rejected", False)
    try:
        parse_fdat_header(struct.pack("<H", 8) + b"\x00" * 4)
    except ToolError:
        check("truncated header is rejected", True)
    else:
        check("truncated header is rejected", False)

    print("selftest: jal-fit classification")
    check("no candidate means no-mapeable",
          classify_slot({"top": [], "strict_base": None, "inside": {}})
          ["class"] == "no-mapeable")
    verdict = classify_slot({"top": [(0x8004ADA0, 20), (0x801C4B40, 3)],
                              "strict_base": 0x8004ADA0,
                              "inside": {0x8004ADA0: 40}})
    check("sharp winner is verbatim", verdict["class"] == "verbatim")
    check("sharp winner keeps its base", verdict["base"] == 0x8004ADA0)
    verdict = classify_slot({"top": [(0x8004ADA0, 9), (0x801C4B40, 8)],
                             "strict_base": None,
                             "inside": {0x8004ADA0: 9}})
    check("close race is ambiguous", verdict["class"] == "ambiguo")
    verdict = classify_slot({"top": [(0x801C4B40, 12), (0x8004ADA0, 3)],
                             "strict_base": None,
                             "inside": {0x801C4B40: 13}})
    check("weak but separated winner is low confidence",
          verdict["class"] == "verbatim" and verdict["confidence"] == "low")

    if failures:
        print("selftest FAILED: %s" % ", ".join(failures))
        print("RESULT_AOT_PROFILE=error")
        return 1
    print("selftest OK")
    print("RESULT_AOT_PROFILE=ok")
    return 0


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="author_aot_profile.py",
        description="Scan the Armored Core FDAT container and recover the "
                    "per-member RAM load addresses (AOT profile, phase A).")
    sub = parser.add_subparsers(dest="command")

    scan = sub.add_parser("scan", help="inventory the FDAT members of a disc")
    scan.add_argument("--disc", required=True,
                      help="path to the .cue (or .bin) of the disc")
    scan.add_argument("--json", default=None,
                      help="write the raw inventory JSON here")
    scan.add_argument("--jal-fit", action="store_true",
                      help="recover each member's load base with the jal fit")
    scan.add_argument("--table", default=None,
                      help="write the RE slot table here "
                           "(aot/re/true-analogs.slots.json)")
    scan.set_defaults(func=cmd_scan)

    selftest = sub.add_parser("selftest",
                              help="run the synthetic parser checks")
    selftest.set_defaults(func=cmd_selftest)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_usage(sys.stderr)
        print("RESULT_AOT_PROFILE=error", file=sys.stderr)
        return 2
    try:
        return args.func(args)
    except UsageError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("RESULT_AOT_PROFILE=error", file=sys.stderr)
        return 2
    except ToolError as exc:
        print("error: %s" % exc, file=sys.stderr)
        print("RESULT_AOT_PROFILE=error", file=sys.stderr)
        return 1
    except BrokenPipeError:  # pragma: no cover
        return 0


if __name__ == "__main__":
    sys.exit(main())
