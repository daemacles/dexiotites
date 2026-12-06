"""Tests for instructions/lint/check_js_docs.py, the JavaScript and TypeScript doc gate.

Three things are covered. What needs a doc comment and what does not. That text inside
strings, templates, regular expressions and comments is never taken for a declaration. Which
files are read, and the command line's output and exit codes.

The gate command as the guide gives it is tested in tests/test_lint_configs.py.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_js_docs.py"
_spec = importlib.util.spec_from_file_location("check_js_docs", SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
cjd = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cjd)

HEADER = "/** @file Sample. */\n"


def findings(body: str, header: str = HEADER) -> list[str]:
    """Return the checker's messages for a file with this text, without the file name."""
    return [message.split(": ", 1)[1] for message in cjd.check_text(header + body, "f.ts")]


class TestWhatNeedsADocComment(unittest.TestCase):
    def test_file_header(self) -> None:
        self.assertEqual(findings("let x = 1;\n", header=""), ["the file must start with a header comment"])
        for header in ("// Sample.\n", "/* Sample. */\n", "#!/usr/bin/env node\n// Sample.\n", "\n\n/** @file */\n"):
            self.assertEqual(findings("let x = 1;\n", header=header), [], header)

    def test_top_level_functions_in_every_form(self) -> None:
        undocumented = {
            "function f(a) {}": "`f`", "export function f(a) {}": "`f`", "export default function f(a) {}": "`f`",
            "export default function (a) {}": "`default`", "async function f(a) {}": "`f`",
            "function* f(a) {}": "`f`", "export declare function f(a: number): void;": "`f`",
            "const f = (a) => a;": "`f`", "export const f = async (a) => a;": "`f`", "let f = a => a;": "`f`",
            "const f = function (a) {};": "`f`", "const f = (a: number): number => a;": "`f`",
            "const f = <T>(a: T): T => a;": "`f`",
        }
        for code, name in undocumented.items():
            with self.subTest(code=code):
                self.assertEqual(findings(code + "\n"), [f"function {name} has no `/** */` doc comment"])
                self.assertEqual(findings("/**\n * Does it.\n * @param a - the input\n */\n" + code + "\n"), [])
        for plain in ("const k = 3;", "const o = { a: 1 };", "const v = (1 + 2) * 3;", "let s = f(a);",
                      "const t = cond ? (a) : b;"):
            self.assertEqual(findings(plain + "\n"), [], plain)

    def test_each_plain_parameter_needs_a_param_line(self) -> None:
        doc = "/**\n * Does it.\n * @param {number} a first\n * @param [c=1] third\n */\n"
        self.assertEqual(findings(doc + "function f(a, b, c = 1, ...rest) {}\n"),
                         ["function `f` has no `@param b` line", "function `f` has no `@param rest` line"])
        # A destructured parameter, and TypeScript's `this`, need no line.
        self.assertEqual(findings(doc + "function f(this: Window, a: number, { x, y }: P, [m, n]: Q, c?: number) {}\n"), [])
        # Types with commas and brackets do not split a parameter.
        self.assertEqual(findings(doc + "function f(a: Map<string, number>, c: (x: number, y: number) => void) {}\n"), [])
        # A type with braces of its own does not hide the name after it.
        nested = ("/**\n * Does it.\n * @param {Array<{ id: string, text: string }>} rows the rows\n"
                  " * @param {{ a: { b: number } }} [options={}] the options\n * @param {broken rest\n */\n")
        self.assertEqual(findings(nested + "function f(rows, options, rest) {}\n"),
                         ["function `f` has no `@param rest` line"])
        for tag in ("@inheritDoc", "@override"):
            self.assertEqual(findings(f"/** {tag} */\nfunction f(a, b) {{}}\n"), [])

    def test_classes_and_their_methods(self) -> None:
        body = """class Shape {
  constructor() {}
  constructor(name: string) {}
  area(scale: number): number { if (scale) { return f(scale); } return 2; }
  static make<T>(a: T): Shape { return new Shape(); }
  async load(url) {}
  get size() { return 1; }
  set size(v) {}
  #secret(a) {}
  private hidden(a): void {}
  protected alsoHidden(a): void {}
  abstract outline(a: number): string;
  field = 3;
  handler = (e) => {};
}
"""
        self.assertEqual(findings(body), [
            "class `Shape` has no `/** */` doc comment",
            "method `Shape.constructor` has no `/** */` doc comment",
            "method `Shape.area` has no `/** */` doc comment",
            "method `Shape.make` has no `/** */` doc comment",
            "method `Shape.load` has no `/** */` doc comment",
            "method `Shape.size` has no `/** */` doc comment",
            "method `Shape.outline` has no `/** */` doc comment",
        ])
        self.assertEqual(findings("/** A shape. */\n@sealed\n@component({ tag: 'x' })\nexport class Shape {}\n"), [])
        self.assertEqual(findings("/** A shape. */\nexport abstract class Shape {\n  /** Area.\n   * @param s - scale */\n"
                                  "  @memoize()\n  area(s: number): number { return 1; }\n}\n"), [])

    def test_exported_types_only(self) -> None:
        for code in ("export interface P { x: number }", "export type P = { x: number };", "export enum E { A }",
                     "export declare namespace N {}", "export const enum E { A }"):
            self.assertEqual(len(findings(code + "\n")), 1, code)
            self.assertEqual(findings("/** Doc. */\n" + code + "\n"), [], code)
        self.assertEqual(findings("interface P { x: number }\ntype Q = number;\n"), [])

    def test_only_the_first_overload_is_checked(self) -> None:
        overloads = "function f(a: string): void;\nfunction f(a: number): void;\nfunction f(a: unknown): void {}\n"
        self.assertEqual(findings(overloads), ["function `f` has no `/** */` doc comment"])
        self.assertEqual(findings("/** Does it.\n * @param a - the input */\n" + overloads), [])
        methods = "/** C. */\nclass C {\n  m(a: string): void;\n  m(a: number): void;\n  m(a: unknown): void {}\n}\n"
        self.assertEqual(findings(methods), ["method `C.m` has no `/** */` doc comment"])
        # The same method name in another class is a different method.
        two = "/** C. */\nclass C {\n  /** M. */\n  m() {}\n}\n/** D. */\nclass D {\n  m() {}\n}\n"
        self.assertEqual(findings(two), ["method `D.m` has no `/** */` doc comment"])

    def test_nested_functions_are_not_checked(self) -> None:
        self.assertEqual(findings("/** Outer. */\nfunction outer() {\n  function inner(a) {}\n  const g = (b) => b;\n}\n"), [])

    def test_the_comment_must_be_a_doc_comment_directly_above(self) -> None:
        for comment in ("// Does it.\n", "/* Does it. */\n", "/** Does it. */\nlet between = 1;\n", "/**/\n"):
            self.assertEqual(findings(comment + "function f() {}\n"), ["function `f` has no `/** */` doc comment"], comment)
        self.assertEqual(findings("/** Does it. */\n\n\nexport function f() {}\n"), [])


class TestTextThatIsNotCode(unittest.TestCase):
    def test_declarations_inside_literals_and_comments_are_ignored(self) -> None:
        body = ('const a = "function inString(x) {}";\n'
                "const b = 'class InString {}';\n"
                "const c = `\nfunction inTemplate(x) {}\n${ `\nfunction nested(y) {}\n` }\nclass InTemplate {}\n`;\n"
                "const d = /function inRegex(/;\n"
                "/*\nfunction inComment(x) {}\n*/\n"
                "// function inLineComment(x) {}\n")
        self.assertEqual(findings(body), [])

    def test_code_after_such_text_is_still_read(self) -> None:
        self.assertEqual(findings("const t = `${ { a: `x` }.a } and ${ b }`;\nfunction after() {}\n"),
                         ["function `after` has no `/** */` doc comment"])
        body = ('const u = "http://example.com//x"; const q = a / b / c;\n'
                "const r = /[/]\\/\\//g, t = `a ${ b } // c`;\n"
                "function after(x) {}\n")
        self.assertEqual(findings(body), ["function `after` has no `/** */` doc comment"])
        # A brace inside a string or a regular expression opens no block.
        for line in ('const s = "{", t = \'{\';', "const r = /[{]/;"):
            self.assertEqual(findings(line + "\nfunction after() {}\n"),
                             ["function `after` has no `/** */` doc comment"], line)
        # A quote inside a regular expression must not hide what follows.
        self.assertEqual(findings("const r = /it's/;\nfunction after() {}\n"), ["function `after` has no `/** */` doc comment"])

    def test_findings_carry_the_right_line(self) -> None:
        text = HEADER + "\n\nconst s = `line\nline\nline`;\nfunction f() {}\n"
        self.assertEqual(cjd.check_text(text, "src/a.js"), ["src/a.js:7: function `f` has no `/** */` doc comment"])


class TestFilesAndCommandLine(unittest.TestCase):
    BAD = "function f() {}\n"

    def _tree(self, tmp: str, files: dict[str, str]) -> Path:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _run(self, *args: object) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT_PATH), *map(str, args)], capture_output=True, text=True)

    def test_exit_codes_and_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self._run(tmp).stdout, "js docs: no files to check\n")
            root = self._tree(tmp, {"a.js": HEADER, "b.ts": HEADER, "notes.md": "function f() {}\n"})
            res = self._run(root)
            self.assertEqual((res.returncode, res.stdout), (0, "js docs: no findings (2 files)\n"))
            (root / "b.ts").unlink()
            self.assertEqual(self._run(root).stdout, "js docs: no findings (1 file)\n")
            (root / "c.mjs").write_text(self.BAD)
            res = self._run(root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("c.mjs:1: the file must start with a header comment", res.stdout)
            self.assertIn("2 finding(s)", res.stdout)
            self.assertEqual(self._run(root / "missing").returncode, 2)

    def test_which_files_are_read(self) -> None:
        files = {name: self.BAD for name in ("a.js", "b.mjs", "c.cjs", "d.jsx", "e.ts", "f.mts", "g.cts", "h.tsx",
                                             "types.d.ts", "lib.min.js", "vendor/x.js", "node_modules/p/i.js",
                                             ".hidden/y.js", "shipped/z.js", "main.py")}
        files[".js-docs-ignore"] = "# not ours\nvendor/\n"
        files[".dexiotites.json"] = json.dumps({"files": {"shipped/z.js": "0" * 64}})
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, files)
            self.assertEqual([p.as_posix() for p in cjd.js_files(root)],
                             ["a.js", "b.mjs", "c.cjs", "d.jsx", "e.ts", "f.mts", "g.cts", "h.tsx"])
            (root / ".dexiotites.json").write_text("{ not json")
            self.assertIn("shipped/z.js", [p.as_posix() for p in cjd.js_files(root)])


if __name__ == "__main__":
    unittest.main()
