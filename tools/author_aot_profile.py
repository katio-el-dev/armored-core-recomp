#!/usr/bin/env python3
"""author_aot_profile.py — AOT profile authoring helper (phase A: RE of the loader).

This tool only implements the ``scan`` half of the authoring pipeline that the
``aot-native-overlays`` plan defines:

  * read the ``GG/COM/FDAT.T`` container out of a BIN/CUE disc,
  * parse its member table (``u16 count`` + ``count x {u16 sector_ini, u16
    sector_fin}``, 2048-byte sectors),
  * inventory every non-empty member (file offset, size, sha256),
  * optionally recover each member's RAM load address with the framework's
    own ``jal``/prologue fit (``extract_generic``), and
  * optionally cross-check the recovered addresses against runtime overlay
    captures (``overlay_captures.json`` v3) and against the boot EXE.

The ``author`` and ``check`` subcommands of the plan (T-06) are deliberately
*not* implemented here: the RE gate has to be closed by a human first.

Only metadata is ever written (offsets, sizes, hashes, addresses).  No byte of
the game leaves this tool.

Usage:
  python3 tools/author_aot_profile.py scan --disc <cue> [--json <out>]
                                            [--jal-fit] [--table <slots.json>]
                                            [--capture <overlay_captures.json>]...
                                            [--exe <SCUS_941.82>]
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


def framework_disassembler():
    """Return the framework's MIPS ``dis`` helper, or None when unavailable."""
    fw = load_framework()
    if not fw["loaded"]:
        return None
    try:
        import disasm_helper  # type: ignore
        return disasm_helper.dis
    except Exception:
        return None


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
# boot EXE evidence (method 2 of the RE package)
# ---------------------------------------------------------------------------

#: Byte signature of the member-size routine: ``lhu $v1,0($a1)`` /
#: ``lhu $v0,2($a1)`` / ``subu`` / ``jr $ra`` with the ``sll $v0,$v0,11``
#: delay slot, i.e. ``(fin - ini) << 11`` = sectors * 2048.
MEMBER_SIZE_SIGNATURE = struct.pack("<6I", 0x94A30000, 0x94A20002, 0x00000000,
                                    0x00431023, 0x03E00008, 0x000212C0)

#: Byte signature of the member loader: ``lhu $a1,0($v1)`` / ``lhu $v0,2($v1)``.
MEMBER_LOAD_SIGNATURE = struct.pack("<2I", 0x94650000, 0x94620002)

#: Byte signature of the entry point that sizes and clears the loader's own
#: table: ``lui $v0,0x8004`` / ``addiu $v0,$v0,0x9CB8`` / ``lui $v1,0x8005`` /
#: ``addiu $v1,$v1,0xADA0``.
ENTRY_WINDOW_SIGNATURE = struct.pack("<4I", 0x3C028004, 0x24429CB8, 0x3C038005,
                                     0x2463ADA0)

#: Byte signature of the FDAT load site that reads the destination pointer out
#: of the EXE data section: ``lui $a2,0x8001`` / ``lw $a2,0x12C8($a2)``.
FDAT_DEST_SIGNATURE = struct.pack("<2I", 0x3C068001, 0x8CC612C8)


def read_psx_exe(path):
    """Parse the PS-X EXE header of the boot executable."""
    with open(path, "rb") as handle:
        data = handle.read()
    if data[:8] != b"PS-X EXE":
        raise ToolError("%s is not a PS-X EXE" % path)
    # The retail header of this title stores the load address at +0x18 and the
    # text size at +0x1C; the entry point is at +0x10.
    entry = struct.unpack_from("<I", data, 0x10)[0]
    load = struct.unpack_from("<I", data, 0x18)[0]
    text_size = struct.unpack_from("<I", data, 0x1C)[0]
    text_off = 0x800
    return {
        "path": path,
        "size": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "entry": entry,
        "load": load,
        "text_size": text_size,
        "text_off": text_off,
        "data": data,
    }


def exe_evidence(exe, bases):
    """Collect the caller-side evidence for a set of candidate load bases.

    * where the boot EXE stores each candidate base as a literal,
    * where the member-size / member-load routines live (file offset + PC),
    * the literal that the entry point uses to size its own table.
    """
    data = exe["data"]
    text_off, load, text_size = exe["text_off"], exe["load"], exe["text_size"]
    text = data[text_off:text_off + text_size]

    literals = {}
    for base in bases:
        pattern = struct.pack("<I", base)
        found = []
        start = 0
        while True:
            offset = data.find(pattern, start)
            if offset < 0:
                break
            found.append({
                "file_offset": "0x%X" % offset,
                "runtime": "0x%08X" % (load + (offset - text_off)),
            })
            start = offset + 1
        literals["0x%08X" % base] = found

    signatures = {
        "member_size_routine": MEMBER_SIZE_SIGNATURE,
        "member_load_routine": MEMBER_LOAD_SIGNATURE,
        "entry_window_table": ENTRY_WINDOW_SIGNATURE,
        "fdat_destination_load": FDAT_DEST_SIGNATURE,
    }
    hits = {}
    for name, signature in signatures.items():
        entries = []
        start = 0
        while True:
            offset = text.find(signature, start)
            if offset < 0:
                break
            entries.append({
                "file_offset": "0x%X" % (text_off + offset),
                "pc": "0x%08X" % (load + offset),
            })
            start = offset + 1
        hits[name] = entries

    dis = framework_disassembler()
    for name, entries in hits.items():
        for entry in entries:
            pc = int(entry["pc"], 16)
            window = []
            for i in range(-3, 7):
                off = (pc - load) + i * 4
                if 0 <= off < text_size - 4:
                    word = struct.unpack_from("<I", text, off)[0]
                    if dis is not None:
                        window.append("0x%08X: %08X  %s" % (load + off, word,
                                                           dis(load + off, word)))
                    else:
                        window.append("0x%08X: %08X" % (load + off, word))
            entry["instructions"] = window
    return {"literals": literals, "code": hits}


# ---------------------------------------------------------------------------
# runtime capture cross-check (method 3 of the RE package)
# ---------------------------------------------------------------------------

def capture_evidence(container, members, captures):
    """Match runtime overlay captures against the container bytes.

    Every capture window is searched verbatim in the container.  When the hit
    falls inside a member, the implied load base of that member is derived from
    the RAM address of the window; when it falls in a gap, the constant delta
    between RAM and container offsets is reported instead.
    """
    result = []
    for path in captures:
        if not os.path.exists(path):
            raise ToolError("capture file not found: %s" % path)
        with open(path, "r", encoding="utf-8") as handle:
            windows = json.load(handle)
        for window in windows:
            load_addr = int(window["load_addr"], 16)
            payload = base64.b64decode(window["bytes_b64"])
            offset = container.find(payload)
            if offset < 0:
                result.append({
                    "capture": path,
                    "load_addr": "0x%08X" % load_addr,
                    "size": len(payload),
                    "match": False,
                })
                continue
            sector = offset // SECTOR
            hit = None
            for index, (ini, fin) in enumerate(members):
                if ini <= sector < fin:
                    hit = (index, offset - ini * SECTOR)
                    break
            record = {
                "capture": path,
                "load_addr": "0x%08X" % load_addr,
                "size": len(payload),
                "match": True,
                "container_offset": "0x%X" % offset,
                "byte_exact": True,
            }
            if hit is not None:
                index, inner = hit
                record["slot"] = index
                record["slot_offset"] = "0x%X" % inner
                record["implied_base"] = "0x%08X" % (load_addr - inner)
            else:
                record["slot"] = None
                record["delta"] = "0x%08X" % (load_addr - offset)
            result.append(record)
    return result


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

    exe_info = None
    if args.exe:
        exe = read_psx_exe(args.exe)
        exe_info = {
            "path": os.path.basename(exe["path"]),
            "sha256": exe["sha256"],
            "entry": "0x%08X" % exe["entry"],
            "load": "0x%08X" % exe["load"],
            "text_size": "0x%X" % exe["text_size"],
            "caller": exe_evidence(exe, sorted(bases) if bases else []),
        }

    captures = None
    if args.capture:
        captures = capture_evidence(container, members, args.capture)

    # Corroborate the recovered addresses with the caller evidence and with
    # the runtime captures, then grade the confidence of every member.
    literal_bases = set()
    if exe_info:
        for key, found in exe_info["caller"]["literals"].items():
            if found:
                literal_bases.add(int(key, 16))
    captured_bases = {}
    if captures:
        for record in captures:
            if record.get("slot") is not None and "implied_base" in record:
                captured_bases.setdefault(record["slot"], set()).add(
                    int(record["implied_base"], 16))
    for entry in slots:
        if "load_addr" not in entry:
            continue
        base = int(entry["load_addr"], 16)
        evidence = entry["evidence"]
        evidence["caller_check"] = base in literal_bases
        evidence["capture_check"] = base in captured_bases.get(entry["index"], ())
        if evidence["capture_check"]:
            entry["confidence"] = "high"
            entry["method"] = "jal-fit+capture"
        elif evidence["caller_check"]:
            entry["confidence"] = "high"
            entry["method"] = "jal-fit+caller"
        elif entry["confidence"] == "high":
            # Strict jal-fit, but the address is not a literal of the boot EXE:
            # it is a runtime-derived window. Keep it, but flag it.
            entry["confidence"] = "medium"
            entry["method"] = "jal-fit"
            evidence["runtime_derived"] = True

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
    if exe_info:
        table["exe"] = exe_info
    if captures:
        table["captures"] = captures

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
    scan.add_argument("--capture", action="append", default=[],
                      help="runtime overlay capture (v3) to cross-check against")
    scan.add_argument("--exe", default=None,
                      help="boot EXE to mine the loader evidence from")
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
