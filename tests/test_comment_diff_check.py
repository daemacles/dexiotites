"""Unit tests for skills/annotate-code/scripts/comment_diff_check.py.

Covers lexical and AST edge cases across Kotlin, Rust, Python, and Lua. Also covers the
command line's exit codes, with and without `--strict`, in temporary git repositories.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = REPO_ROOT / "skills" / "annotate-code" / "scripts"
SCRIPT_PATH = SCRIPT_DIR / "comment_diff_check.py"
sys.path.insert(0, str(SCRIPT_DIR))

import comment_diff_check as cdc  # noqa: E402


class TestKotlinStrip(unittest.TestCase):
    def test_multiline_param_wrapping_and_constructor_kdoc(self) -> None:
        before = "data class Point(val x: Float, val y: Float)\nval z = compute(a, b)\n"
        after = """/* File header. */
/** 2D point. */
data class Point(
    /** Eastward offset (m). */
    val x: Float,
    /** Northward offset (m). */
    val y: Float
)
val z = compute(
    a, // meters
    b  // seconds
)
"""
        self.assertEqual(cdc.strip_c_like(before, rust=False), cdc.strip_c_like(after, rust=False))

    def test_kotlin_template_with_nested_url_string_detects_code_change(self) -> None:
        base = 'val u = "url=${build("https://example.com")}"\nval y = 1\n'
        comment_added = 'val u = "url=${build("https://example.com")}"\n// explain y\nval y = 1\n'
        inner_comment = 'val u = "url=${ /* endpoint */ build("https://example.com") }"\nval y = 1\n'
        mutated_url = 'val u = "url=${build("https://other.example.com")}"\nval y = 1\n'

        self.assertEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(comment_added, False))
        self.assertEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(inner_comment, False))
        self.assertNotEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(mutated_url, False))

    def test_kotlin_raw_and_multi_dollar_strings(self) -> None:
        base = 'val raw = """say "hi" ${x + 1}""""\nval md = $$"literal ${notInterp} $${x + 1}"\n'
        commented = (
            '// doc\nval raw = """say "hi" ${ /* add */ x + 1 }""""\n'
            'val md = $$"literal ${notInterp} $${ /* same */ x + 1 }"\n'
        )
        changed_literal = (
            'val raw = """say "hi" ${x + 1}""""\n'
            'val md = $$"CHANGED ${notInterp} $${x + 1}"\n'
        )
        self.assertEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(commented, False))
        self.assertNotEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(changed_literal, False))

    def test_nested_block_comments_and_char_literals(self) -> None:
        base = "val q = '\\''\nval b = '\\\\'\nval u = '\\u0027'\n"
        after = "/* outer /* nested */ still comment */\n" + base
        self.assertEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(after, False))

    def test_line_break_that_splits_a_statement_is_a_code_change(self) -> None:
        # `val x = a` / `+ b` parses as two statements in Kotlin, so this "rewrap" changes
        # behavior even though the tokens are the same.
        base = "fun f(a: Int, b: Int): Int {\n    val x = a + b\n    return x\n}\n"
        rewrapped = "fun f(a: Int, b: Int): Int {\n    val x = a // first operand\n        + b\n    return x\n}\n"
        self.assertNotEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(rewrapped, False))

    def test_line_break_inside_lambda_within_call_is_meaningful(self) -> None:
        base = "val r = run({ a + b })\n"
        rewrapped = "val r = run({ a\n    + b })\n"
        self.assertNotEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(rewrapped, False))

    def test_comment_lines_between_statements_and_chained_calls_are_comment_only(self) -> None:
        base = "class A {\n    fun f() {\n        val y = list\n            .map { it }\n        g(y)\n    }\n}\n"
        after = (
            "/** Holder for f. */\nclass A {\n\n    /** Maps then forwards. */\n    fun f() {\n"
            "        val y = list // source\n            // transform each item\n"
            "            .map { it }\n\n        g(y) // forward\n    }\n}\n"
        )
        self.assertEqual(cdc.strip_c_like(base, False), cdc.strip_c_like(after, False))


class TestLuaStrip(unittest.TestCase):
    def test_doc_annotations_and_long_comments_are_comment_only(self) -> None:
        base = (
            "local M = {}\n"
            "function M.range(h, p)\n  return h / math.sin(p)\nend\n"
            "return M\n"
        )
        after = (
            "--[==[\nFile header: geometry helpers. Mentions ]] without closing.\n]==]\n"
            "local M = {} -- module table\n\n"
            "--- Returns the slant range.\n"
            "---@param h number Camera height in meters.\n"
            "---@param p number Pitch in radians.\n"
            "---@return number range_m Slant range in meters.\n"
            "function M.range(\n  h, -- meters\n  p  -- radians\n)\n"
            "  --[[ implementation note ]] return h / math.sin(p)\nend\n"
            "return M\n"
        )
        self.assertEqual(cdc.strip_lua(base), cdc.strip_lua(after))

    def test_floor_division_is_code_not_comment(self) -> None:
        base = "local q = a // b -- floor\n"
        changed = "local q = a / b -- floor\n"
        self.assertNotEqual(cdc.strip_lua(base), cdc.strip_lua(changed))
        self.assertIn("/", cdc.strip_lua(base))

    def test_strings_containing_comment_markers_are_preserved(self) -> None:
        base = 'local u = "http://x -- y"\nlocal s = [[-- not a comment]]\nlocal t = [=[a]]b]=]\n'
        for mutated in (
            base.replace("-- y", "-- z"),
            base.replace("not a comment", "NOT A COMMENT"),
            base.replace("a]]b", "a]]c"),
        ):
            self.assertNotEqual(cdc.strip_lua(base), cdc.strip_lua(mutated))

    def test_single_bracket_after_dashes_is_a_line_comment(self) -> None:
        base = "local a = 1\nlocal b = 2\n"
        after = "local a = 1 --[ not a long comment\nlocal b = 2\n"
        self.assertEqual(cdc.strip_lua(base), cdc.strip_lua(after))

    def test_escapes_including_z_continuation(self) -> None:
        base = 'local s = "a\\"b\\z\n     c"\nlocal t = \'it\\\'s\'\nlocal n = 1\n'
        after = '-- strings\n' + base.replace("local n = 1", "local n = 1 -- one")
        changed = base.replace("local n = 1", "local n = 2")
        self.assertEqual(cdc.strip_lua(base), cdc.strip_lua(after))
        self.assertNotEqual(cdc.strip_lua(base), cdc.strip_lua(changed))


class TestRustStrip(unittest.TestCase):
    def test_lifetimes_and_raw_strings(self) -> None:
        base = """pub fn parse<'a, 'b>(s: &'a str) -> &'a str {
    let r = r#"not // a comment"#;
    let b = br#"also /* not */ a comment"#;
    let c = cr#"cstr // literal"#;
    s
}
"""
        after = """//! Module docs.
/// Parses `s`.
pub fn parse<'a, 'b>(
    s: &'a str // input slice
) -> &'a str {
    let r = r#"not // a comment"#;
    let b = br#"also /* not */ a comment"#;
    let c = cr#"cstr // literal"#;
    s
}
"""
        mutated = base.replace("cstr // literal", "cstr // CHANGED")
        self.assertEqual(cdc.strip_c_like(base, True), cdc.strip_c_like(after, True))
        self.assertNotEqual(cdc.strip_c_like(base, True), cdc.strip_c_like(mutated, True))


class TestPythonStrip(unittest.TestCase):
    def test_docstrings_and_dataclass_attribute_docstrings(self) -> None:
        base = """from dataclasses import dataclass

MAX_SPEED_MPS = 1.5

@dataclass
class Pose:
    x: float
    y: float = 0.0

    def reset(self) -> None:
        pass
"""
        after = '''"""Pose types."""
from dataclasses import dataclass

MAX_SPEED_MPS = 1.5
"""Upper walk-speed threshold in m/s."""

@dataclass
class Pose:
    """2D pose on the ground plane."""
    x: float
    """Eastward offset in meters."""
    y: float = 0.0
    """Northward offset in meters."""

    def reset(self) -> None:
        """Reset pose."""
'''
        self.assertEqual(cdc.strip_python(base), cdc.strip_python(after))

    def test_python_code_change_reports_ast_divergence(self) -> None:
        a = cdc.strip_python("x = 1\n")
        b = cdc.strip_python("x = 2\n")
        self.assertNotEqual(a, b)
        diff = cdc.first_divergence("ast", a, b)
        self.assertIn("base AST:", diff)
        self.assertIn("current AST:", diff)


class TestCppStrip(unittest.TestCase):
    def same(self, a: str, b: str) -> None:
        self.assertEqual(cdc.strip_cpp(a), cdc.strip_cpp(b))

    def differ(self, a: str, b: str) -> None:
        self.assertNotEqual(cdc.strip_cpp(a), cdc.strip_cpp(b))

    def test_comments_and_parameter_wrapping_are_not_code(self) -> None:
        before = "int scale(int value, int factor) { return value * factor; }\nstruct P { float x; float y; };\n"
        after = """/** @file Scaling helpers. */
/**
 * Scales a value.
 * @param value the input, in counts
 */
int scale(
    int value,   ///< in counts
    int factor   //!< unitless
) {
    /* multiply */ return value * factor;  // done
}
/// A point.
struct P {
    float x;  ///< eastward, metres
    float y;  /*!< northward, metres */
};
"""
        self.same(before, after)
        self.differ(before, after.replace("value * factor", "value + factor"))

    def test_comment_markers_inside_literals_are_code(self) -> None:
        base = 'const char* u = "http://example.com/*x*/"; char q = \'"\'; char s = \'\\\'\'; char b = \'\\\\\';\nint y = 1;\n'
        self.same(base, base.replace("int y", "// about y\nint y"))
        self.differ(base, base.replace("example.com", "example.org"))
        self.differ(base, base.replace("/*x*/", ""))
        # After the character literals above, a real comment must still be found.
        self.same(base, base + "/* trailing */\n")

    def test_raw_strings_end_only_at_their_delimiter(self) -> None:
        base = 'auto r = R"sql(SELECT "a" -- not a comment )" // still raw\n)sql"; auto p = u8R"(x)"; int z = 0;\n'
        self.same(base, base + "// after\n")
        self.differ(base, base.replace("// still raw", "// changed raw"))
        self.differ(base, base.replace("int z = 0;", "int z = 1;"))
        # `R` is a raw-string prefix only directly before a quote.
        macro = 'int R = 1; const char* s = "a" /* c */;\n'
        self.same(macro, macro.replace(" /* c */", ""))

    def test_prefixed_literals_and_digit_separators(self) -> None:
        base = "auto a = L'x'; auto b = u8\"s // t\"; long n = 1'000'000; double d = 0x1p-3; char c = 'c';\n"
        self.same(base, base.replace("long n", "/* count */ long n"))
        self.differ(base, base.replace("1'000'000", "1'000'001"))
        self.differ(base, base.replace("s // t", "s // u"))
        # A digit separator is not the start of a character literal that swallows code.
        sep = "int n = 1'0; int m = 2; // note\nint k = '3';\n"
        self.differ(sep, sep.replace("int m = 2;", "int m = 5;"))
        self.same(sep, sep.replace("// note", "// other note"))

    def test_line_splices(self) -> None:
        # A backslash at the end of a `//` comment makes the next line part of the comment.
        spliced = "int a = 1; // note \\\nint hidden = 2;\nint b = 3;\n"
        self.same(spliced, "int a = 1;\nint b = 3;\n")
        self.differ(spliced, "int a = 1;\nint hidden = 2;\nint b = 3;\n")
        # Inside code a splice is white space.
        self.same("int a \\\n    = 1;\n", "int a = 1;\n")

    def test_preprocessor_directives_keep_their_line_ends(self) -> None:
        base = "#define AREA(w, h) ((w) * (h))\nint x;\n#include <net//proto.h>\n#include \"a//b.h\"\nint y;\n"
        self.same(base, base.replace("#define AREA", "/** Area in square metres. */\n#define AREA"))
        self.same(base, base.replace("((w) * (h))", "((w) * (h)) // macro"))
        # Joining a line to a directive, or splitting one, changes the program.
        self.differ(base, base.replace("((w) * (h))\nint x;", "((w) * (h)) int x;"))
        self.differ(base, base.replace("#define AREA(w, h) ", "#define AREA(w, h)\n"))
        # A continued directive is one directive; a comment may follow the backslash-free end.
        multi = "#define SQ(x) ((x) * \\\n               (x))\nint z;\n"
        self.same(multi, multi.replace("(x))\n", "(x))  /* square */\n"))
        self.differ(multi, multi.replace(" \\\n", "\n"))
        # `//` inside an angle-bracket header name is not a comment.
        self.differ(base, base.replace("net//proto.h", "net//other.h"))
        self.differ(base, base.replace("a//b.h", "a//c.h"))

    def test_block_comments_do_not_nest_and_unterminated_literals_stop_at_the_line_end(self) -> None:
        self.same("/* a /* b */ int x; /* c */\n", "int x;\n")
        disabled = "#if 0\ndon't touch this\n#endif\nint live = 1;\n"
        self.same(disabled, disabled + "// tail\n")
        self.differ(disabled, disabled.replace("int live = 1;", "int live = 2;"))
        self.assertEqual(cdc.code_only("a.hpp", "int x;")[0], "tokens")
        for suffix in sorted(cdc.CPP):
            self.assertEqual(cdc.code_only("f" + suffix, "/* c */ int x; // d\n"), ("tokens", ["int", "x", ";"]))


class TestJsStrip(unittest.TestCase):
    def same(self, a: str, b: str) -> None:
        self.assertEqual(cdc.strip_js(a), cdc.strip_js(b))

    def differ(self, a: str, b: str) -> None:
        self.assertNotEqual(cdc.strip_js(a), cdc.strip_js(b))

    def test_comments_and_parameter_wrapping_are_not_code(self) -> None:
        before = "export function scale(value, factor) {\n  return value * factor;\n}\nconst k = 2;\n"
        after = """/** @file Scaling helpers. */

/**
 * Scales a value.
 * @param {number} value the input, in counts
 */
export function scale(
  value,   // in counts
  factor   /* unitless */
) {
  // multiply
  return value * factor; // done
}
/** The default factor. */
const k = 2;
"""
        self.same(before, after)
        self.differ(before, after.replace("value * factor", "value + factor"))
        typed = "function f<T>(a: T, b: Array<string>): Promise<void> {}\n"
        self.same(typed, "/** Doc. */\nfunction f<T>(\n  a: T, // first\n  b: Array<string>\n): Promise<void> {}\n")

    def test_comment_markers_inside_strings_are_code(self) -> None:
        base = "const u = \"http://example.com/*x*/\"; const q = '\\'// no'; const e = \"a\\\"//b\";\nlet y = 1;\n"
        self.same(base, base.replace("let y", "// about y\nlet y"))
        self.differ(base, base.replace("example.com", "example.org"))
        self.differ(base, base.replace("// no", "// yes"))
        self.differ(base, base.replace("//b", "//c"))

    def test_template_literals_keep_text_and_lex_their_expressions(self) -> None:
        base = "const t = `a // not a comment ${ f(`inner /* no */ ${x}`) } tail`;\nlet z = 0;\n"
        self.same(base, base.replace("${ f(", "${ /* call */ f("))
        self.same(base, base + "// after\n")
        self.differ(base, base.replace("// not a comment", "// changed"))
        self.differ(base, base.replace("/* no */", "/* yes */"))
        self.differ(base, base.replace("let z = 0;", "let z = 1;"))
        escaped = "const s = `tick \\` and \\${not} // text`; let w = 1; // real\n"
        self.same(escaped, escaped.replace("// real", "// other"))
        self.differ(escaped, escaped.replace("// text", "// changed"))

    def test_regular_expressions_are_not_comments_and_division_is_not_a_regex(self) -> None:
        base = "const re = /https?:\\/\\/[^/]+\\/\\/x/gi; const r2 = x.match(/[/]\\/\\//); // note\nlet a = b / c / d; // ratio\n"
        self.same(base, base.replace("// note", "// other").replace("// ratio", "// changed"))
        self.differ(base, base.replace("[^/]+", "[^/]*"))
        self.differ(base, base.replace("b / c / d", "b / c * d"))
        after_keyword = "function f(s) { return /\\/\\/ x/.test(s); }\nlet k = 1;\n"
        self.same(after_keyword, after_keyword + "// tail\n")
        self.differ(after_keyword, after_keyword.replace("// x", "// y").replace("\\/\\/ x", "\\/\\/ y"))
        # After a value, `/` divides: the rest of the line must still be read as code.
        # An unescaped `//` inside a character class does not start a comment.
        self.differ("const r = /[//]/; let k = 1;\n", "const r = /[//]/; let k = 2;\n")
        # A `/` after a name divides, also when a later `/` on the line could close a regex.
        self.same("let q = a / 2; // one / two\n", "let q = a / 2; // 1 / 2 other\n")
        divide = "let q = (a + b) / 2; let m = arr[0] / n; // halves\n"
        self.same(divide, divide.replace("// halves", "// other"))
        self.differ(divide, divide.replace("/ n", "/ m"))

    def test_line_breaks_that_can_end_a_statement_are_kept(self) -> None:
        self.differ("function f() {\n  return\n  x\n}\n", "function f() {\n  return x\n}\n")
        self.differ("let a = b\n(c)\n", "let a = b (c)\n")
        # Inside parentheses and square brackets a line break ends nothing.
        self.same("f(a, b); let v = [1, 2];\n", "f(\n  a,\n  b\n); let v = [\n  1,\n  2\n];\n")
        # A comment line between statements adds no break; a block comment with a line break is one.
        self.same("a()\nb()\n", "a()\n// between\n\n/* and\n   more */\nb()\n")
        self.differ("let x = a /* one line */ + b\n", "let x = a /* two\nlines */ + b\n")

    def test_dispatch_and_unsupported_jsx(self) -> None:
        for suffix in sorted(cdc.JS):
            self.assertEqual(cdc.code_only("f" + suffix, "/* c */ let x; // d\n"), ("tokens", ["let", "x", ";"]))
        for suffix in (".jsx", ".tsx"):
            self.assertIsNone(cdc.code_only("f" + suffix, "let x;"), f"{suffix} holds JSX text, which is not lexed")
        self.assertEqual(cdc.strip_js("#!/usr/bin/env node\n// c\nmain()\n"), ["#!/usr/bin/env node", "\n", "main", "(", ")"])


class TestCliGitIntegration(unittest.TestCase):
    def test_strict_flag_catches_skip_and_new(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-q"], cwd=tmp, check=True)
            subprocess.run(["git", "config", "user.email", "t@example.com"], cwd=tmp, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp, check=True)

            kt = Path(tmp) / "A.kt"
            java = Path(tmp) / "B.java"
            kt.write_text("fun f(x: Int) = x\n", encoding="utf-8")
            java.write_text("class B {}\n", encoding="utf-8")
            subprocess.run(["git", "add", "A.kt", "B.java"], cwd=tmp, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=tmp, check=True)

            # Comment-only edit on Kotlin passes --strict.
            kt.write_text("/** Identity. */\nfun f(x: Int) = x\n", encoding="utf-8")
            res_ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--strict", "A.kt"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)
            self.assertIn("OK", res_ok.stdout)

            # Lua is supported: a comment-only edit passes --strict, a code edit fails.
            lua = Path(tmp) / "m.lua"
            lua.write_text("local M = {}\nreturn M\n", encoding="utf-8")
            subprocess.run(["git", "add", "m.lua"], cwd=tmp, check=True)
            subprocess.run(["git", "commit", "-q", "-m", "lua"], cwd=tmp, check=True)
            lua.write_text("--- Module table.\nlocal M = {}\nreturn M\n", encoding="utf-8")
            res_lua_ok = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--strict", "m.lua"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_lua_ok.returncode, 0, res_lua_ok.stdout + res_lua_ok.stderr)
            lua.write_text("local M = { x = 1 }\nreturn M\n", encoding="utf-8")
            res_lua_bad = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--strict", "m.lua"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_lua_bad.returncode, 1)
            self.assertIn("FAIL", res_lua_bad.stdout)

            # Unsupported extension passes non-strict (SKIP) but fails --strict.
            java.write_text("/** Docs. */\nclass B {}\n", encoding="utf-8")
            res_non_strict = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "B.java"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_non_strict.returncode, 0)
            self.assertIn("SKIP", res_non_strict.stdout)

            res_strict_skip = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--strict", "B.java"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_strict_skip.returncode, 1)

            # Untracked file fails --strict.
            untracked = Path(tmp) / "New.kt"
            untracked.write_text("val n = 1\n", encoding="utf-8")
            res_strict_new = subprocess.run(
                [sys.executable, str(SCRIPT_PATH), "--strict", "New.kt"],
                cwd=tmp,
                capture_output=True,
                text=True,
            )
            self.assertEqual(res_strict_new.returncode, 1)
            self.assertIn("NEW", res_strict_new.stdout)


if __name__ == "__main__":
    unittest.main()
