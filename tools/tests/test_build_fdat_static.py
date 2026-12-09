#!/usr/bin/env python3
"""Unit tests for tools/build_fdat_static.py.

Everything here is synthetic: no disc, no framework build, no bytes of the
game.  Run with:

    python3 -m unittest discover -s tools/tests
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import build_fdat_static as bfs  # noqa: E402


def word(value: int) -> bytes:
    return struct.pack("<I", value & 0xFFFFFFFF)


#: ``addiu $sp, $sp, -N`` -- a real stack-frame prologue.
PROLOGUE = word(0x27BDFFF0)
#: ``addiu $sp, $sp, +N`` -- not a prologue (the immediate is positive).
NOT_A_PROLOGUE = word(0x27BD0010)


def synthetic_payload(size: int, prologues=()) -> bytes:
    body = bytearray(b"\x00" * size)
    for offset in prologues:
        body[offset:offset + 4] = PROLOGUE
    return bytes(body)


class SplitRangesTest(unittest.TestCase):
    """[FR-002] producer intervals are the image minus its data islands."""

    def test_plain_image_is_one_range(self):
        self.assertEqual([(0x80000000, 0x80001000)],
                         bfs.split_ranges(0x80000000, 0x80001000, []))

    def test_hole_splits_the_image(self):
        self.assertEqual([(0x80000000, 0x80000010),
                          (0x80000020, 0x80001000)],
                         bfs.split_ranges(0x80000000, 0x80001000,
                                          [(0x80000010, 0x80000020)]))

    def test_two_holes_split_the_image_three_ways(self):
        self.assertEqual([(0x80000000, 0x80000010),
                          (0x80000020, 0x80000030),
                          (0x80000040, 0x80001000)],
                         bfs.split_ranges(0x80000000, 0x80001000,
                                          [(0x80000010, 0x80000020),
                                           (0x80000030, 0x80000040)]))

    def test_hole_outside_the_image_is_ignored(self):
        self.assertEqual([(0x80000000, 0x80001000)],
                         bfs.split_ranges(0x80000000, 0x80001000,
                                          [(0x90000000, 0x90000010)]))

    def test_hole_covering_the_image_leaves_nothing(self):
        self.assertEqual([], bfs.split_ranges(0x80000000, 0x80001000,
                                              [(0x80000000, 0x80001000)]))


class ProducerRangesTest(unittest.TestCase):
    """[FR-002] the measured data islands are excluded from the producers."""

    def test_member_without_data_owns_its_whole_image(self):
        self.assertEqual([(0x801C4B40, 0x801CCB40)],
                         bfs.producer_ranges_for(0x801C4B40, 0x8000))

    def test_member_with_data_owns_the_image_minus_the_islands(self):
        ranges = bfs.producer_ranges_for(0x8004ADA0, 0x46000)
        self.assertEqual([(0x8004ADA0, 0x8004ADB0),
                          (0x8004ADC0, 0x8004C190),
                          (0x8004C1C0, 0x80090DA0)], ranges)
        # The ranges are ordered and disjoint.
        self.assertEqual(ranges, sorted(ranges))
        for (_lo1, hi1), (lo2, _hi2) in zip(ranges, ranges[1:]):
            self.assertLessEqual(hi1, lo2)

    def test_exclusions_are_only_applied_to_the_measured_member(self):
        # Same base, different size: a different member, no exclusions.
        self.assertEqual([(0x8004ADA0, 0x8008C5A0)],
                         bfs.producer_ranges_for(0x8004ADA0, 0x41800))
        self.assertEqual([], bfs.exclusions_for(0x8004ADA0, 0x41800))
        self.assertEqual(2, len(bfs.exclusions_for(0x8004ADA0, 0x46000)))


class CaptureTest(unittest.TestCase):
    """[FR-002] one capture (v3) per mapped member."""

    def _slot(self, load_addr=0x801C4B40, size=0x1000, payload=None):
        payload = payload if payload is not None else synthetic_payload(size)
        return {
            "index": 7,
            "load_addr": "0x%08X" % load_addr,
            "size": size,
            "file_offset": "0x0",
            "sha256": hashlib.sha256(payload).hexdigest(),
        }, payload

    def test_capture_shape(self):
        slot, payload = self._slot(payload=synthetic_payload(0x1000,
                                                             prologues=(0,)))
        capture = bfs.build_capture(slot, payload)
        self.assertEqual("psxrecomp overlay capture v3", capture["schema"])
        self.assertEqual("0x801C4B40", capture["load_addr"])
        self.assertEqual(0x1000, capture["size"])
        self.assertEqual(0, capture["guard_bytes"])
        self.assertTrue(capture["strict_producer_ranges"])
        self.assertEqual(payload, base64.b64decode(capture["bytes_b64"]))
        for key in ("dispatch_entry_pcs", "function_entry_pcs",
                    "static_discovery_entry_pcs", "seeds"):
            self.assertIn("0x801C4B40", capture[key])

    def test_prologue_entries_are_found(self):
        slot, payload = self._slot(payload=synthetic_payload(
            0x1000, prologues=(0x100, 0x200)))
        capture = bfs.build_capture(slot, payload)
        self.assertEqual(["0x801C4C40", "0x801C4D40"],
                         capture["dispatch_entry_pcs"])

    def test_positive_immediate_is_not_a_prologue(self):
        body = bytearray(synthetic_payload(0x1000, prologues=(0x200,)))
        body[0x100:0x104] = NOT_A_PROLOGUE
        slot, payload = self._slot(payload=bytes(body))
        capture = bfs.build_capture(slot, payload)
        self.assertEqual(["0x801C4D40"], capture["dispatch_entry_pcs"])

    def test_entries_inside_a_data_island_are_filtered(self):
        # A prologue-looking word inside the excluded data island must not
        # become a seed: the image does not own those bytes. The island is
        # 0x8004ADB0..0x8004ADC0, i.e. offsets 0x10..0x20 of the member.
        body = bytearray(synthetic_payload(0x46000, prologues=(0x30,)))
        body[0x14:0x18] = PROLOGUE
        slot, payload = self._slot(load_addr=0x8004ADA0, size=0x46000,
                                    payload=bytes(body))
        capture = bfs.build_capture(slot, payload)
        self.assertNotIn("0x8004ADB4", capture["dispatch_entry_pcs"])
        self.assertEqual(["0x8004ADD0"], capture["dispatch_entry_pcs"])

    def test_every_entry_is_inside_a_producer_range(self):
        slot, payload = self._slot(load_addr=0x8004ADA0, size=0x46000,
                                    payload=synthetic_payload(
                                        0x46000, prologues=(0x20, 0x1400)))
        capture = bfs.build_capture(slot, payload)
        ranges = [(int(item["start"], 16), int(item["end"], 16))
                  for item in capture["producer_ranges"]]
        for entry in capture["dispatch_entry_pcs"]:
            address = int(entry, 16)
            self.assertTrue(any(lo <= address < hi for lo, hi in ranges),
                            "%s is outside the producer ranges" % entry)

    def test_member_without_any_prologue_is_rejected(self):
        slot, payload = self._slot(payload=synthetic_payload(0x100))
        with self.assertRaises(bfs.BuildError):
            bfs.build_capture(slot, payload)


class SlotTableTest(unittest.TestCase):
    """[FR-003] the slot table gates the build and pins the bytes."""

    def _table(self):
        return {
            "schema": "armored-core fdat slots v1",
            "game_id": "SCUS-94182",
            "disc_sha1": "a" * 40,
            "disc_md5": "b" * 32,
            "slots": [],
            "unmapped": [],
        }

    def test_matching_disc_is_accepted(self):
        disc = {"sha1": "a" * 40, "md5": "b" * 32}
        self.assertTrue(bfs.disc_matches_table(disc, self._table()))

    def test_other_disc_is_rejected(self):
        disc = {"sha1": "c" * 40, "md5": "d" * 32}
        self.assertFalse(bfs.disc_matches_table(disc, self._table()))

    def test_wrong_schema_is_rejected(self):
        table = self._table()
        table["schema"] = "something else"
        with self.assertRaises(bfs.BuildError):
            bfs.parse_slot_table(table)

    def test_other_game_is_rejected(self):
        table = self._table()
        table["game_id"] = "SCES-12345"
        with self.assertRaises(bfs.BuildError):
            bfs.parse_slot_table(table)

    def test_a_valid_table_is_accepted(self):
        self.assertEqual("SCUS-94182",
                         bfs.parse_slot_table(self._table())["game_id"])

    def test_captures_reject_a_member_that_drifted(self):
        payload = synthetic_payload(0x100)
        table = self._table()
        table["slots"] = [{
            "index": 3,
            "load_addr": "0x801C4B40",
            "size": 0x100,
            "file_offset": "0x0",
            "sha256": "0" * 64,
        }]
        with self.assertRaises(bfs.BuildError):
            bfs.build_captures(payload, table)

    def test_captures_skip_unmapped_members(self):
        payload = synthetic_payload(0x100)
        table = self._table()
        table["slots"] = [{
            "index": 3,
            "size": 0x100,
            "file_offset": "0x0",
            "sha256": hashlib.sha256(payload).hexdigest(),
        }]
        self.assertEqual([], bfs.build_captures(payload, table))


class RuntimeCaptureTest(unittest.TestCase):
    """[FR-010] runtime overlay pages join the FDAT set as extra variants."""

    @staticmethod
    def record(load_addr, payload, guard=0):
        return {
            "schema": "psxrecomp overlay capture v3",
            "load_addr": "0x%08X" % load_addr,
            "size": len(payload),
            "guard_bytes": guard,
            "bytes_b64": base64.b64encode(payload).decode("ascii"),
            "dispatch_entry_pcs": [],
            "seeds": [],
        }

    def test_exe_and_kernel_pages_are_not_overlay_candidates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "captures.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump([
                    self.record(0x80011000, b"\x00" * 16),
                    self.record(0x80020000, b"\x00" * 16),
                    self.record(0x80064000, b"\x01" * 16),
                ], handle)
            captures = bfs.load_runtime_captures(path)
        self.assertEqual(["0x80064000"],
                         [capture["load_addr"] for capture in captures])

    def test_exact_duplicate_is_dropped(self):
        payload = b"\x11" * 16
        fdat = [self.record(0x80064000, payload)]
        runtime = [self.record(0x80064000, payload)]
        self.assertEqual([], bfs.merge_runtime_captures(fdat, runtime))

    def test_byte_identical_subrange_is_dropped(self):
        fdat = [self.record(0x8004ADA0, b"\x22" * 64)]
        runtime = [self.record(0x8004ADB0, b"\x22" * 16)]
        self.assertEqual([], bfs.merge_runtime_captures(fdat, runtime))

    def test_same_range_different_bytes_is_a_variant(self):
        fdat = [self.record(0x80064000, b"\x33" * 16)]
        runtime = [self.record(0x80064000, b"\x44" * 16)]
        added = bfs.merge_runtime_captures(fdat, runtime)
        self.assertEqual(1, len(added))
        self.assertEqual("0x80064000", added[0]["load_addr"])


class VariantCountTest(unittest.TestCase):
    """[FR-005] the dispatcher declares one variant per compiled image."""

    def test_distinct_namespaces_are_counted_once(self):
        text = ("void ov_0004ADA0_CBC7A3B6_05876AEC_func_8004ADA0(CPUState *cpu);\n"
                "void ov_0004ADA0_CBC7A3B6_05876AEC_func_8004ADAC(CPUState *cpu);\n"
                "void ov_001C4B40_F52692A0_11223344_func_801C4B40(CPUState *cpu);\n")
        self.assertEqual(2, bfs.count_variants(text))

    def test_a_dispatcher_without_variants_counts_zero(self):
        self.assertEqual(0, bfs.count_variants("/* nothing here */\n"))


class ReceiptTest(unittest.TestCase):
    """[FR-009] the receipt carries hashes and counters, never bytes."""

    def test_receipt_has_no_bytes(self):
        receipt = {
            "schema": "armored-core fdat static build receipt v1",
            "members": bfs.member_receipts({
                "slots": [{
                    "index": 101,
                    "load_addr": "0x8004ADA0",
                    "size": 0x46000,
                    "sha256": "f" * 64,
                }],
            }),
        }
        text = json.dumps(receipt)
        self.assertNotIn("bytes_b64", text)
        self.assertIn("0x8004ADB0", text)


if __name__ == "__main__":
    unittest.main()
