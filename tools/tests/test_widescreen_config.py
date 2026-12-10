#!/usr/bin/env python3
"""Deterministic consistency tests for the widescreen profile config.

Everything here is synthetic: no disc, no network, no clock, no game bytes.
The tests read ``config/kbm-controls.toml`` (the source of truth of the
``[widescreen]`` block) and the repository scripts.

The TOML parser below is deliberately minimal and *fail-closed*: the framework
silently ignores unknown keys, so a typo such as ``natve_wide`` would leave
the profile inert without any error.  This module therefore refuses to parse
anything it does not fully understand inside ``[widescreen*]`` and raises
``ValueError`` instead.

``tomllib`` is deliberately not used: the repository declares Python 3.10+,
where ``tomllib`` does not exist yet (Python 3.11+).

Run with:

    python3 -m unittest discover -s tools/tests
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = REPO_ROOT / "config" / "kbm-controls.toml"
BOOTSTRAP_PATH = REPO_ROOT / "bootstrap-kbm-controls.sh"
RUNNER_PATH = REPO_ROOT / "run-kbm-controls.sh"
FRAMEWORK_LOADER = REPO_ROOT / "psxrecomp" / "recompiler" / "src" / "config_loader.cpp"

#: The thirteen main-EXE a1 sites verified byte by byte in CKP-0.
A1_SITES = frozenset({
    "0x80012768", "0x80012EA4", "0x80013CF8", "0x800143E8",
    "0x8001451C", "0x800152FC", "0x8001FD2C", "0x80022F44",
    "0x800240E0", "0x8002C0AC", "0x8002C788", "0x8002DD20",
    "0x80030570",
})

#: Screen-width / screen-height immediates of the cull signature (AC1).
SCREEN_W_IMMS = ["0x101", "0x103", "0x119"]
SCREEN_H_IMMS = ["0x121"]

# Allowlists pinned to psxrecomp 36c2e27e (config_loader.cpp:2342-2555).
WS_TOP_KEYS = frozenset({
    "adaptive_view", "auto_ui_anchor", "auto_ui_size", "auto_ui_squash",
    "clear_reveal", "full_2d", "gameplay_state_addr", "gameplay_state_values",
    "gte_game_mode", "hud_sprt_squash", "native_wide", "nw_backdrop",
    "nw_flat_backdrop", "nw_full_mirror", "nw_hud_corners",
    "nw_left_hud_packet_hi", "nw_left_hud_packet_lo", "nw_phase_backdrop",
    "nw_textured_edges", "nw_textured_edge_scale", "offer", "offer_ultrawide",
    "precise_nclip", "signed_x_bound", "sprite_anchor_addr", "sprite_tag_funcs",
})  # 26 keys

WS_TOP_TABLES = frozenset({"cull", "bg2d", "backdrop", "signed_x_bound"})

WS_CULL_KEYS = frozenset({
    # cull.contains(...)
    "activation_guard_pixels", "angle", "aspect_cone", "auto_backdrop",
    "auto_screen_x", "clip_edge_width", "guard_pixels", "keep",
    "masked_reject", "packed_x", "scale", "screen_h_imms", "screen_w_imms",
    "sxy",
    # load_sites(...)
    "bias_sites", "bias_lower_sites", "range_sites", "a1_sites",
    "screen_x_sites", "slti_sites", "slti_lower_sites", "bltz_sites",
    "negsub_sites", "vxrange_sites", "depth_sites", "plane_nx_sites",
    "xclip_load_sites", "nclip_keep_sites", "nclip_exact_sites",
    "branch_keep_sites", "bgez_sites", "clip_edge_x_load_sites",
})  # 32 keys

#: The only widescreen tables this profile is allowed to declare.
WS_TABLES = frozenset({"widescreen", "widescreen.cull"})

_HEADER_RE = re.compile(r"^\[([^\]]*)\]\s*$")
_ARRAY_TABLE_RE = re.compile(r"^\[\[([^\]]*)\]\]\s*$")
_KEY_RE = re.compile(r"^[A-Za-z0-9_-]+$")
_INT_RE = re.compile(r"^[+-]?[0-9]+$")


# --------------------------------------------------------------------------
# Minimal fail-closed TOML reader (DEC-2: no tomllib, Python 3.10+ safe).
# --------------------------------------------------------------------------

def _is_ws_section(name: str) -> bool:
    return name == "widescreen" or name.startswith("widescreen.")


def _strip_comment(line: str) -> str:
    """Drop a trailing ``#`` comment that is not inside a quoted string."""
    out: list[str] = []
    quote = ""
    index = 0
    while index < len(line):
        char = line[index]
        if quote:
            if quote == '"' and char == "\\" and index + 1 < len(line):
                out.append(char)
                out.append(line[index + 1])
                index += 2
                continue
            if char == quote:
                quote = ""
            out.append(char)
        elif char in ('"', "'"):
            quote = char
            out.append(char)
        elif char == "#":
            break
        else:
            out.append(char)
        index += 1
    return "".join(out)


def _parse_quoted(text: str):
    """Parse a quoted string; returns (value, consumed characters)."""
    quote = text[0]
    if quote == "'":
        end = text.find("'", 1)
        if end < 0:
            raise ValueError("unterminated quoted value")
        return text[1:end], end + 1
    escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
    out: list[str] = []
    index = 1
    while index < len(text):
        char = text[index]
        if char == "\\":
            if index + 1 >= len(text):
                raise ValueError("unterminated escape in a quoted value")
            nxt = text[index + 1]
            if nxt in escapes:
                out.append(escapes[nxt])
                index += 2
                continue
            if nxt == "u" and index + 6 <= len(text):
                out.append(chr(int(text[index + 2:index + 6], 16)))
                index += 6
                continue
            raise ValueError("unsupported escape in a quoted value")
        if char == '"':
            return "".join(out), index + 1
        out.append(char)
        index += 1
    raise ValueError("unterminated quoted value")


def _bracket_delta(text: str) -> int:
    """Net bracket count outside quoted strings."""
    delta = 0
    quote = ""
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if quote == '"' and char == "\\" and index + 1 < len(text):
                index += 2
                continue
            if char == quote:
                quote = ""
        elif char in ('"', "'"):
            quote = char
        elif char == "[":
            delta += 1
        elif char == "]":
            delta -= 1
        index += 1
    return delta


def _split_top_level(text: str) -> list[str]:
    """Split an array body on the commas that are not inside a string."""
    parts: list[str] = []
    current: list[str] = []
    quote = ""
    depth = 0
    index = 0
    while index < len(text):
        char = text[index]
        if quote:
            if quote == '"' and char == "\\" and index + 1 < len(text):
                current.append(char)
                current.append(text[index + 1])
                index += 2
                continue
            if char == quote:
                quote = ""
            current.append(char)
        elif char in ('"', "'"):
            quote = char
            current.append(char)
        elif char in "[{":
            depth += 1
            current.append(char)
        elif char in "]}":
            depth -= 1
            current.append(char)
        elif char == "," and depth == 0:
            parts.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    parts.append("".join(current))
    return [part.strip() for part in parts if part.strip()]


def _parse_array(text: str) -> list:
    text = text.strip()
    if not text.startswith("[") or not text.endswith("]"):
        raise ValueError("malformed array")
    body = text[1:-1].strip()
    if not body:
        return []
    return [_parse_value(part) for part in _split_top_level(body)]


def _parse_value(text: str):
    """Parse a TOML scalar or array of scalars. Raises ValueError otherwise."""
    text = text.strip()
    if not text:
        raise ValueError("empty value")
    if text == "true":
        return True
    if text == "false":
        return False
    if text[0] in ('"', "'"):
        value, consumed = _parse_quoted(text)
        if consumed != len(text):
            raise ValueError("trailing characters after a quoted value")
        return value
    if text.startswith("["):
        return _parse_array(text)
    if _INT_RE.match(text):
        return int(text, 10)
    raise ValueError("unsupported value %r" % text)


def _collect_array(lines: list[str], start: int, first: str):
    """Collect an array that may span several lines.

    ``first`` is the text that follows the ``=`` on the line at index ``start``.
    Returns (text, index of the next unconsumed line).
    """
    depth = _bracket_delta(first)
    parts = [first.strip()]
    index = start + 1
    while depth > 0:
        if index >= len(lines):
            raise ValueError("unterminated array")
        piece = _strip_comment(lines[index]).strip()
        parts.append(piece)
        depth += _bracket_delta(piece)
        index += 1
    return " ".join(parts), index


def _parse_tables(path: Path) -> dict[str, dict[str, object]]:
    """Parse the TOML file into tables.

    Inside ``[widescreen*]`` every construct that is not understood raises
    ``ValueError`` (fail-closed).  Outside those sections the reader is
    lenient: unknown lines are skipped.
    """
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    tables: dict[str, dict[str, object]] = {}
    current = ""
    strict = False
    index = 0
    while index < len(lines):
        raw = lines[index]
        line_no = index + 1
        index += 1
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        array_table = _ARRAY_TABLE_RE.match(stripped)
        if array_table:
            name = array_table.group(1).strip()
            if _is_ws_section(name):
                raise ValueError(
                    "line %d: array of tables %r is not supported inside "
                    "[widescreen*]" % (line_no, name))
            current = ""
            strict = False
            continue
        header = _HEADER_RE.match(stripped)
        if header:
            name = header.group(1).strip()
            if _is_ws_section(name):
                if name not in WS_TABLES:
                    raise ValueError(
                        "line %d: unknown widescreen table %r" % (line_no, name))
                strict = True
            else:
                strict = False
            current = name
            tables.setdefault(current, {})
            continue
        if not current:
            continue
        content = _strip_comment(raw).strip()
        if not content:
            continue
        if "=" not in content:
            if strict:
                raise ValueError(
                    "line %d: expected 'key = value', got %r" % (line_no, raw))
            continue
        key, _, value_text = content.partition("=")
        key = key.strip()
        if not _KEY_RE.match(key):
            if strict:
                raise ValueError("line %d: invalid key %r" % (line_no, key))
            continue
        value_text = value_text.strip()
        if value_text.startswith("["):
            try:
                value_text, index = _collect_array(lines, index - 1, value_text)
            except ValueError as exc:
                if strict:
                    raise ValueError("line %d: %s" % (line_no, exc)) from exc
                continue
        try:
            value = _parse_value(value_text)
        except ValueError as exc:
            if strict:
                raise ValueError("line %d: %s" % (line_no, exc)) from exc
            value = value_text
        tables[current][key] = value
    return tables


def load_ws_sections(path: Path) -> dict[str, dict[str, object]]:
    """Return the ``[widescreen*]`` tables of ``path``.

    Raises ``ValueError`` for any construct inside those tables that the
    reader does not fully understand.
    """
    tables = _parse_tables(path)
    return {name: table for name, table in tables.items()
            if _is_ws_section(name)}


def load_table(path: Path, name: str) -> dict[str, object]:
    """Return one non-widescreen table (for example ``[video]``)."""
    return _parse_tables(path).get(name, {})


def shlex_quote(value: str) -> str:
    """Quote a path for the shell (single quotes, POSIX)."""
    return "'" + value.replace("'", "'\\''") + "'"


class WidescreenShapeTest(unittest.TestCase):
    """[FR-003] The [widescreen] block holds the approved values."""

    @classmethod
    def setUpClass(cls):
        cls.ws = load_ws_sections(CONFIG_PATH)

    def test_native_wide_is_explicitly_false(self):
        # The loader's default is true, and native-wide is software-only.
        self.assertIs(self.ws["widescreen"]["native_wide"], False)

    def test_gte_game_mode_is_enabled(self):
        self.assertIs(self.ws["widescreen"]["gte_game_mode"], True)

    def test_hud_sprt_squash_is_enabled(self):
        self.assertIs(self.ws["widescreen"]["hud_sprt_squash"], True)

    def test_auto_ui_squash_is_enabled(self):
        self.assertIs(self.ws["widescreen"]["auto_ui_squash"], True)

    def test_auto_ui_anchor_is_in_place(self):
        self.assertEqual("in_place", self.ws["widescreen"]["auto_ui_anchor"])

    def test_auto_ui_size_is_proportional(self):
        self.assertEqual("proportional", self.ws["widescreen"]["auto_ui_size"])

    def test_video_aspect_ratio_stays_4_3(self):
        # The TOML aspect is clamped to 4:3 on PSX: the plugin owns it.
        self.assertEqual("4:3", load_table(CONFIG_PATH, "video")["aspect_ratio"])

    def test_forbidden_keys_are_absent(self):
        # O6 (Ghidra pass) and B3 (wide menus) are out of scope in v1.
        for key in ("sprite_tag_funcs", "sprite_anchor_addr", "full_2d"):
            self.assertNotIn(key, self.ws["widescreen"])

    def test_sites_are_virtual_addresses_not_code(self):
        raw = CONFIG_PATH.read_text(encoding="utf-8")
        self.assertNotIn("psx_ws_x_margin", raw)


class WidescreenCullTest(unittest.TestCase):
    """[FR-003] The [widescreen.cull] block holds the approved values."""

    @classmethod
    def setUpClass(cls):
        cls.cull = load_ws_sections(CONFIG_PATH)["widescreen.cull"]

    def test_auto_screen_x_is_enabled(self):
        self.assertIs(self.cull["auto_screen_x"], True)

    def test_screen_w_imms_match_the_ac1_signature(self):
        self.assertEqual(SCREEN_W_IMMS, self.cull["screen_w_imms"])

    def test_screen_h_imms_match_the_ac1_signature(self):
        self.assertEqual(SCREEN_H_IMMS, self.cull["screen_h_imms"])

    def test_a1_sites_are_the_verified_set(self):
        self.assertEqual(A1_SITES, set(self.cull["a1_sites"]))

    def test_a1_sites_have_no_duplicates(self):
        self.assertEqual(13, len(self.cull["a1_sites"]))

    def test_a1_sites_use_the_canonical_spelling(self):
        # The prefix is lowercase "0x"; the digits keep the canonical
        # spelling of the CKP-0 table (the set comparison pins it exactly).
        for site in self.cull["a1_sites"]:
            self.assertRegex(site, r"^0x[0-9A-Fa-f]{8}$")
            self.assertNotIn("0X", site)


class WidescreenKeyAllowlistTest(unittest.TestCase):
    """[FR-004] Unknown keys are a typo and must fail the build."""

    @classmethod
    def setUpClass(cls):
        cls.ws = load_ws_sections(CONFIG_PATH)

    def test_top_level_keys_are_supported(self):
        unknown = sorted(set(self.ws["widescreen"]) - WS_TOP_KEYS)
        self.assertEqual([], unknown,
                         "unknown [widescreen] key(s): %s" % ", ".join(unknown))

    def test_cull_keys_are_supported(self):
        unknown = sorted(set(self.ws["widescreen.cull"]) - WS_CULL_KEYS)
        self.assertEqual([], unknown,
                         "unknown [widescreen.cull] key(s): %s"
                         % ", ".join(unknown))

    def test_both_widescreen_tables_are_present(self):
        self.assertEqual({"widescreen", "widescreen.cull"}, set(self.ws))

    def test_a_typo_is_reported_by_name(self):
        # R11: the framework ignores unknown keys in silence.
        text = CONFIG_PATH.read_text(encoding="utf-8")
        self.assertNotIn("natve_wide", text)


class WidescreenParserTest(unittest.TestCase):
    """[FR-004] The fail-closed reader behaves as specified."""

    def _write(self, body: str) -> Path:
        handle = tempfile.NamedTemporaryFile("w", suffix=".toml",
                                             delete=False, encoding="utf-8")
        try:
            handle.write(body)
        finally:
            handle.close()
        self.addCleanup(os.unlink, handle.name)
        return Path(handle.name)

    def test_multiline_string_array_is_parsed(self):
        path = self._write(
            "[widescreen.cull]\n"
            "a1_sites = [\n"
            '  "0x80012768", "0x80012EA4",\n'
            '  "0x80013CF8"\n'
            "]\n")
        sections = load_ws_sections(path)
        self.assertEqual(["0x80012768", "0x80012EA4", "0x80013CF8"],
                         sections["widescreen.cull"]["a1_sites"])

    def test_comment_inside_a_section_is_ignored(self):
        path = self._write(
            "[widescreen]\n"
            "# a comment\n"
            "native_wide = false\n")
        sections = load_ws_sections(path)
        self.assertEqual({"native_wide": False}, sections["widescreen"])

    def test_section_change_switches_the_table(self):
        path = self._write(
            "[widescreen]\n"
            "native_wide = false\n"
            "\n"
            "[widescreen.cull]\n"
            "auto_screen_x = true\n")
        sections = load_ws_sections(path)
        self.assertEqual({"native_wide": False}, sections["widescreen"])
        self.assertEqual({"auto_screen_x": True}, sections["widescreen.cull"])

    def test_scalar_types_are_parsed(self):
        path = self._write(
            "[widescreen]\n"
            "native_wide = false\n"
            "gte_game_mode = true\n"
            'auto_ui_anchor = "in_place"\n'
            "precise_nclip = 1\n")
        sections = load_ws_sections(path)
        self.assertIs(False, sections["widescreen"]["native_wide"])
        self.assertIs(True, sections["widescreen"]["gte_game_mode"])
        self.assertEqual("in_place", sections["widescreen"]["auto_ui_anchor"])
        self.assertEqual(1, sections["widescreen"]["precise_nclip"])

    def test_garbage_line_is_rejected(self):
        path = self._write("[widescreen]\ngarbage\n")
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_key_without_value_is_rejected(self):
        path = self._write("[widescreen]\nnative_wide\n")
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_unknown_nested_table_is_rejected(self):
        path = self._write("[widescreen.bogus]\nnative_wide = false\n")
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_array_of_tables_is_rejected(self):
        path = self._write(
            "[[widescreen.cull.sxy]]\n"
            "address = \"0x8002B310\"\n")
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_quoted_value_with_a_line_break_is_rejected(self):
        path = self._write('[widescreen]\nauto_ui_anchor = "in_place\n')
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_unsupported_value_is_rejected(self):
        path = self._write("[widescreen]\nnative_wide = maybe\n")
        with self.assertRaises(ValueError):
            load_ws_sections(path)

    def test_unknown_key_outside_widescreen_is_ignored(self):
        path = self._write(
            "[video]\n"
            "renderer = \"opengl\"\n"
            "aspect_ratio = \"4:3\"\n")
        self.assertEqual({}, load_ws_sections(path))
        self.assertEqual("4:3", load_table(path, "video")["aspect_ratio"])


class FrameworkKeyDriftTest(unittest.TestCase):
    """[FR-004] The allowlists follow the framework's config loader."""

    @classmethod
    def setUpClass(cls):
        if not FRAMEWORK_LOADER.exists():
            raise unittest.SkipTest("the psxrecomp submodule is not checked out")
        cls.loader = FRAMEWORK_LOADER.read_text(encoding="utf-8",
                                                errors="replace")

    def test_top_level_keys_are_read_by_the_loader(self):
        missing = sorted(key for key in WS_TOP_KEYS
                         if ('contains("%s")' % key) not in self.loader)
        self.assertEqual([], missing,
                         "the framework loader no longer reads: %s"
                         % ", ".join(missing))

    def test_cull_keys_are_read_by_the_loader(self):
        missing = sorted(
            key for key in WS_CULL_KEYS
            if ('contains("%s")' % key) not in self.loader
            and ('load_sites("%s"' % key) not in self.loader)
        self.assertEqual([], missing,
                         "the framework loader no longer reads: %s"
                         % ", ".join(missing))


class OtherProfilesUntouchedTest(unittest.TestCase):
    """[FR-006] Stock, True Analogs and AC6 keep their 4:3 behavior."""

    def test_other_profiles_have_no_widescreen_block(self):
        for relative in ("config/true-analogs.toml", "config/ac6-controls.toml",
                         "game.toml"):
            path = REPO_ROOT / relative
            self.assertTrue(path.exists(), "%s is missing" % relative)
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("[widescreen]", text,
                             "%s must not declare a widescreen block" % relative)

    def test_other_profiles_keep_the_4_3_aspect(self):
        for relative in ("config/true-analogs.toml", "config/ac6-controls.toml",
                         "game.toml"):
            path = REPO_ROOT / relative
            video = load_table(path, "video")
            if video:
                self.assertEqual("4:3", video["aspect_ratio"], relative)


class ScriptWiringTest(unittest.TestCase):
    """[FR-001] The scripts and the package are wired together."""

    @classmethod
    def setUpClass(cls):
        cls.bootstrap = BOOTSTRAP_PATH.read_text(encoding="utf-8")
        cls.runner = RUNNER_PATH.read_text(encoding="utf-8")

    def test_bootstrap_passes_the_widescreen_source(self):
        self.assertIn("src/widescreen_mode.c", self.bootstrap)

    def test_bootstrap_requires_the_widescreen_package(self):
        self.assertIn("local.widescreen/1.0.0", self.bootstrap)

    def test_runner_exports_the_aspect_variable(self):
        self.assertIn("PSX_WS_ASPECT", self.runner)

    def test_other_runners_do_not_export_the_aspect_variable(self):
        for name in ("run.sh", "run-true-analogs.sh", "run-ac6-controls.sh"):
            path = REPO_ROOT / name
            if not path.exists():
                continue
            self.assertNotIn("PSX_WS_ASPECT", path.read_text(encoding="utf-8"),
                             "%s must not export PSX_WS_ASPECT" % name)

    def test_package_manifest_declares_the_plugin(self):
        manifest = (REPO_ROOT / "mods" / "kbm-controls" / "packages" /
                    "local.widescreen" / "1.0.0" / "manifest.toml")
        self.assertTrue(manifest.exists())
        text = manifest.read_text(encoding="utf-8")
        self.assertIn('format_version = 10', text)
        self.assertIn('game_id = "SCUS-94182"', text)
        self.assertIn('id = "local.widescreen.aspect"', text)
        self.assertIn("default_enabled = true", text)


class WidescreenFingerprintTest(unittest.TestCase):
    """[FR-004] The bootstrap fingerprint notices a real change only."""

    @classmethod
    def setUpClass(cls):
        if shutil.which("bash") is None or shutil.which("awk") is None:
            raise unittest.SkipTest("bash/awk are not available")
        cls.script = BOOTSTRAP_PATH.read_text(encoding="utf-8")

    def _fingerprint(self, config_text: str) -> str:
        """Run the bootstrap's ws_fingerprint() against a temporary config."""
        start = self.script.index("ws_fingerprint() {")
        end = self.script.index("\n}", start) + 2
        function = self.script[start:end]
        handle = tempfile.NamedTemporaryFile("w", suffix=".toml",
                                             delete=False, encoding="utf-8")
        try:
            handle.write(config_text)
        finally:
            handle.close()
        self.addCleanup(os.unlink, handle.name)
        script = "%s\nws_fingerprint %s\n" % (function, shlex_quote(handle.name))
        result = subprocess.run(["bash", "-c", script], check=True,
                                capture_output=True, text=True)
        return result.stdout.strip()

    def test_a_value_change_changes_the_fingerprint(self):
        before = self._fingerprint("[widescreen]\nnative_wide = false\n")
        after = self._fingerprint("[widescreen]\nnative_wide = true\n")
        self.assertNotEqual(before, after)

    def test_a_comment_does_not_change_the_fingerprint(self):
        before = self._fingerprint("[widescreen]\nnative_wide = false\n")
        after = self._fingerprint(
            "[widescreen]\n# a comment\nnative_wide = false\n")
        self.assertEqual(before, after)

    def test_another_table_does_not_change_the_fingerprint(self):
        before = self._fingerprint("[widescreen]\nnative_wide = false\n")
        after = self._fingerprint(
            "[widescreen]\nnative_wide = false\n\n[video]\naspect_ratio = \"4:3\"\n")
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
