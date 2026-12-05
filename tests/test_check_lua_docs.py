"""Tests for instructions/lint/check_lua_docs.py, the Lua doc checker installed into projects.

Three things are covered. The rules: which functions need a doc comment and what the comment
must hold. The scanner: declarations inside strings and comments are not code, and a wrapped
parameter list is still one declaration. The file selection: which `.lua` files are checked.

The checker's agreement with lua-language-server on the sample projects is tested in
tests/test_lint_configs.py.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_lua_docs.py"
_spec = importlib.util.spec_from_file_location("check_lua_docs", SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
cld = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cld)

HEADER = "-- Test module.\n\n"


def findings(body: str, header: str = HEADER) -> list[str]:
    """Return the checker's messages for a Lua file made of `header` followed by `body`."""
    return cld.check_text(header + body, "f.lua")


class TestRules(unittest.TestCase):
    def test_every_way_of_naming_a_function_needs_a_doc_comment(self) -> None:
        forms = {
            "local function a() end": "a",                 # a plain local
            "function b() end": "b",                       # a global
            "function M.c() end": "M.c",                   # a field
            "function M:d() end": "M:d",                   # a method
            "local e = function() end": "e",               # a local holding a function
            "M.f = function() end": "M.f",                 # a field assigned a function
            "  local function h() end": "h",               # nested inside another function
        }
        for source, name in forms.items():
            with self.subTest(source=source):
                self.assertEqual(len(findings(source + "\n")), 1)
                self.assertIn(f"function `{name}` has no `---` doc comment", findings(source + "\n")[0])
                self.assertEqual(findings("--- Does the thing.\n" + source + "\n"), [])

    def test_function_field_in_a_table_constructor_is_checked(self) -> None:
        self.assertEqual(findings("return {\n  g = function() end,\n}\n"),
                         ["f.lua:4: function `g` has no `---` doc comment directly above it"])
        self.assertEqual(findings("return {\n  --- Does the thing.\n  g = function() end,\n}\n"), [])

    def test_anonymous_functions_are_not_checked(self) -> None:
        self.assertEqual(findings("table.sort(t, function(a, b) return a < b end)\nreturn function() end\n"), [])

    def test_local_returned_in_a_table_is_checked(self) -> None:
        got = findings("local function step(world) end\n\nreturn { step = step }\n")
        self.assertEqual(got, ["f.lua:3: function `step` has no `---` doc comment directly above it"])

    def test_comment_must_be_directly_above(self) -> None:
        self.assertEqual(len(findings("--- Does the thing.\n\nlocal function a() end\n")), 1)
        self.assertEqual(len(findings("-- Does the thing.\nlocal function a() end\n")), 1)
        # A `---` comment after code on the line above documents nothing.
        self.assertEqual(len(findings("local x = 1 --- not a doc\nlocal function a() end\n")), 1)

    def test_annotations_alone_are_not_a_description(self) -> None:
        got = findings("---@param x number A value.\nlocal function a(x) end\n")
        self.assertEqual(got, ["f.lua:4: function `a` has annotations but no description line"])

    def test_each_parameter_needs_a_param_line(self) -> None:
        got = findings("--- Adds.\n---@param a number First.\nlocal function add(a, b) end\n")
        self.assertEqual(got, ["f.lua:5: function `add` has no `---@param b` line"])
        ok = "--- Adds.\n---@param a number First.\n---@param b? number Second, or nil.\nlocal function add(a, b) end\n"
        self.assertEqual(findings(ok), [])

    def test_receiver_placeholder_and_varargs_need_no_param_line(self) -> None:
        self.assertEqual(findings("--- Logs.\nfunction M.log(self, _, ...) end\n"), [])

    def test_header_rule(self) -> None:
        body = "--- Does the thing.\nlocal function a() end\n"
        self.assertEqual(findings(body), [])
        self.assertEqual(findings(body, "--[[ Block header. ]]\n\n"), [])
        self.assertEqual(findings(body, "#!/usr/bin/env lua\n-- Header.\n\n"), [])
        self.assertEqual(findings(body, "---@meta\n\n"), [])
        self.assertEqual(findings(body, ""), ["f.lua:1: the file must start with a `--` header comment"])
        self.assertEqual(findings(body, "#!/usr/bin/env lua\n\n"),
                         ["f.lua:2: the file must start with a `--` header comment"])
        # `---` would document the next declaration, so it is not a header.
        self.assertEqual(len(findings("local x = 1\n", "--- Header.\n\n")), 1)
        self.assertEqual(cld.check_text("", "f.lua"), [])
        self.assertEqual(cld.check_text("\n\n", "f.lua"), [])

    def test_test_functions_are_exempt(self) -> None:
        self.assertEqual(findings("function test_adds() end\nfunction Suite.test_adds() end\n"), [])
        self.assertEqual(len(findings("function testing() end\n")), 1)


class TestScanner(unittest.TestCase):
    def test_parameter_list_wrapped_across_lines(self) -> None:
        src = ("--- Draws.\n---@param x number Column.\n"
               "local function draw(\n  x, -- column\n  y  -- row (has a paren)\n)\nend\n")
        self.assertEqual(findings(src), ["f.lua:5: function `draw` has no `---@param y` line"])

    def test_declarations_inside_strings_are_not_code(self) -> None:
        for literal in ('"\\nfunction a(x)\\n"', "'it\\'s\\\nfunction a(x)'", "[[\nfunction a(x)\n]]",
                        "[==[\n]]\nfunction a(x)\n]==]"):
            with self.subTest(literal=literal):
                self.assertEqual(findings(f"local s = {literal}\n"), [])

    def test_declarations_inside_comments_are_not_code(self) -> None:
        self.assertEqual(findings("-- function a(x)\n--[[\nfunction b(x)\n]]\n--[=[\n]]\nfunction c(x)\n]=]\n"), [])

    def test_comment_markers_inside_strings_do_not_hide_code(self) -> None:
        got = findings('local url = "http://x--y" local q = \'--[[\'\nlocal function a() end\n')
        self.assertEqual(len(got), 1)
        got = findings('local s = "a \\" -- b"\nlocal function a() end\n')
        self.assertEqual(len(got), 1)

    def test_doc_lines_inside_a_long_comment_or_string_are_not_docs(self) -> None:
        self.assertEqual(len(findings("--[[\n--- Not a doc.\n]]\nlocal function a() end\n")), 1)
        self.assertEqual(len(findings("local s = [[\n--- Not a doc.]]\nlocal function a() end\n")), 1)

    def test_positions_survive_the_scan(self) -> None:
        text = HEADER + 'local s = [[\nx\n]] -- c\nlocal t = "é"\nlocal function a() end\n'
        code, _docs = cld.split_code_and_docs(text)
        self.assertEqual(len(code), len(text))
        self.assertEqual(code.count("\n"), text.count("\n"))
        self.assertEqual(cld.check_text(text, "f.lua")[0].split(":")[1], "7")


class TestFileSelection(unittest.TestCase):
    BAD = "local function a() end\n"

    def _tree(self, tmp: str, files: dict[str, str]) -> Path:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _run(self, *args: object) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT_PATH), *map(str, args)],
                              capture_output=True, text=True)

    def test_exit_codes_and_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"ok.lua": HEADER})
            res = self._run(root)
            self.assertEqual((res.returncode, res.stdout), (0, "lua docs: no findings (1 file)\n"))
            with tempfile.TemporaryDirectory() as empty:
                self.assertEqual(self._run(empty).stdout, "lua docs: no files to check\n")
            (root / "sub").mkdir()
            (root / "sub" / "bad.lua").write_text(self.BAD)
            res = self._run(root)
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stdout.splitlines()[0], "sub/bad.lua:1: the file must start with a `--` header comment")
            self.assertEqual(self._run(root / "missing").returncode, 2)
            # With no argument the current directory is checked.
            res = subprocess.run([sys.executable, str(SCRIPT_PATH)], cwd=root, capture_output=True, text=True)
            self.assertEqual(res.returncode, 1)

    def test_files_the_installer_owns_are_left_out(self) -> None:
        files = {"tools/shipped.lua": self.BAD, "mine.lua": HEADER,
                 ".dexiotites.json": '{"files": {"tools/shipped.lua": "0"}}'}
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, files)
            self.assertEqual(self._run(root).stdout, "lua docs: no findings (1 file)\n")
            (root / ".dexiotites.json").unlink()
            self.assertEqual(self._run(root).returncode, 1)

    def test_dot_folders_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {".cache/x.lua": self.BAD, "a/.hidden/x.lua": self.BAD})
            self.assertEqual(cld.lua_files(root), [])

    def test_folders_the_language_server_ignores_are_skipped(self) -> None:
        files = {"target/x.lua": self.BAD, "a/target/x.lua": self.BAD, "vendor/lib/x.lua": self.BAD,
                 "a/vendor/lib/x.lua": self.BAD, "gen_out/x.lua": self.BAD, "src/x.lua": self.BAD}
        configs = ('{"workspace.ignoreDir": ["target", "vendor/lib/", "gen_*"]}',
                   '{"Lua.workspace.ignoreDir": ["target", "./vendor/lib", "gen_*"]}',
                   '{"workspace": {"ignoreDir": ["target", "/vendor/lib", "gen_*"]}}')
        for config in configs:
            with self.subTest(config=config), tempfile.TemporaryDirectory() as tmp:
                root = self._tree(tmp, {**files, ".luarc.json": config})
                # A name matches at any depth; a path matches from the root only.
                self.assertEqual([p.as_posix() for p in cld.lua_files(root)], ["a/vendor/lib/x.lua", "src/x.lua"])

    def test_unreadable_config_skips_nothing(self) -> None:
        for config in ("{ not json", "[]", '{"workspace.ignoreDir": "target"}'):
            with self.subTest(config=config), tempfile.TemporaryDirectory() as tmp:
                root = self._tree(tmp, {"target/x.lua": self.BAD, ".luarc.json": config})
                self.assertEqual([p.as_posix() for p in cld.lua_files(root)], ["target/x.lua"])

    def test_files_git_ignores_are_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"build/x.lua": self.BAD, "src/x.lua": self.BAD, "new.lua": self.BAD,
                                    ".gitignore": "build/\n"})
            self.assertEqual([p.as_posix() for p in cld.lua_files(root)], ["build/x.lua", "new.lua", "src/x.lua"])
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            # Untracked files count; ignored ones do not.
            self.assertEqual([p.as_posix() for p in cld.lua_files(root)], ["new.lua", "src/x.lua"])


if __name__ == "__main__":
    unittest.main()
