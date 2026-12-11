"""Tests for instructions/lint/check_markdown_width.py, the Markdown width gate and its fixer.

Four things are covered. What counts as a finding and what is exempt. What `--fix` produces:
the same document, wrapped. What `--fix` refuses to touch. Which files are read.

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

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_markdown_width.py"
_spec = importlib.util.spec_from_file_location("check_markdown_width", SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
cmw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmw)

WORDS = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi omicron pi rho sigma"
LONG = WORDS + " tau upsilon"           # 105 columns of plain prose


def findings(text: str) -> list[str]:
    """Return the checker's messages for a file with this text."""
    return cmw.check_text(text, "f.md")


class TestFindings(unittest.TestCase):
    def test_long_prose_is_a_finding_with_its_line_and_length(self) -> None:
        self.assertEqual(findings(f"# T\n\n{LONG}\n"), ["f.md:3: line is 105 columns; the limit is 80"])
        self.assertEqual(findings("x" * 80 + "\n"), [])
        self.assertEqual(len(findings(f"- {LONG}\n")), 1)
        self.assertEqual(len(findings(f"1. {LONG}\n")), 1)
        self.assertEqual(len(findings(f"> {LONG}\n")), 1)
        self.assertEqual(cmw.check_text(LONG, "f.md", width=200), [])

    def test_what_wrapping_would_break_is_exempt(self) -> None:
        exempt = {
            "table row": f"| {LONG} |",
            "heading": f"## {LONG}",
            "html": f"<!-- {LONG} -->",
            "link definition": f"[ref]: https://example.com/{'x' * 90} \"{WORDS}\"",
            "fenced code": f"```\n{LONG}\n```",
            "tilde fence": f"~~~text\n{LONG}\n~~~",
            "frontmatter": f"---\ndescription: {LONG}\n---\n\nShort.",
            "one long link": f"[page](https://example.com/{'x' * 90})",
            "one long code span": "`" + LONG + "`",
            "indented code": f"Usage:\n\n    {LONG}",
        }
        for name, text in exempt.items():
            with self.subTest(name=name):
                self.assertEqual(findings(text + "\n"), [])

    def test_frontmatter_is_exempt_only_at_the_top(self) -> None:
        self.assertEqual(len(findings(f"Intro.\n\n---\ndescription: {LONG}\n---\n")), 1)

    def test_indented_text_under_a_list_item_is_prose(self) -> None:
        self.assertEqual(len(findings(f"- Item.\n\n  {LONG}\n")), 1)


RUN_ON = "and this line runs on past the eighty columns that the check allows a line of prose to have"
TABLE = "| # | Note | Other |\n|---|---|---|\n| 1 | a row | x |\n"


class TestTableRows(unittest.TestCase):
    """A table row is exempt from the limit only if it is a row (issue 2)."""

    WRONG = "f.md:{}: table row has {}; its header has 3. Write the row on one line, with a cell for each column"

    def test_a_row_split_across_lines_is_a_finding(self) -> None:
        # The report's input: one row written as two lines, each starting with a pipe.
        split = TABLE + f"| 2 | a row whose cells were written on two lines, {RUN_ON}\n| {RUN_ON} |\n"
        self.assertEqual(findings(split), [self.WRONG.format(4, "2 cells"), self.WRONG.format(5, "1 cell")])
        # The pieces are a broken row at any length.
        self.assertEqual(findings(TABLE + "| 2 | first\n| second | x |\n"),
                         [self.WRONG.format(4, "2 cells"), self.WRONG.format(5, "2 cells")])

    def test_text_that_runs_on_from_a_table_is_a_one_cell_row(self) -> None:
        # With no blank line between, GitHub reads the line as a row, indented or not.
        for lead in ("", "  ", "       "):
            with self.subTest(lead=lead):
                text = TABLE + lead + RUN_ON + "\n| 2 | b | c |\n"
                self.assertEqual(findings(text), [self.WRONG.format(4, "1 cell")])
                self.assertEqual(cmw.fix_text(text), text, "--fix must not join a table row to other lines")
                self.assertEqual(cmw.passed_lines(text, "f.md"), [])
        self.assertEqual(findings(TABLE + "short\n"), [self.WRONG.format(4, "1 cell")])

    def test_rows_with_as_many_cells_as_the_header_pass_at_any_length(self) -> None:
        wide = "| 2 | " + RUN_ON + " | " + RUN_ON + " |\n"
        for text in (TABLE + wide,
                     TABLE + "| 2 | no closing pipe | x\n2 | no pipes at the ends | x\n",
                     TABLE + "| 2 | an escaped \\| pipe | `a \\| b` |\n| 3 | | |\n|4|x|y|\n",
                     "| # | Note | Other |\n|:--|:-:|--:|\n| 1 | aligned | x |\n",
                     "# | Note | Other\n--|--|--\n1 | no outer pipes | x\n"):
            self.assertEqual(findings(text), [], text)

    def test_too_many_or_too_few_cells(self) -> None:
        self.assertEqual(findings(TABLE + "| 2 | an unescaped | pipe | x |\n"), [self.WRONG.format(4, "4 cells")])
        self.assertEqual(findings(TABLE + "| 2 | a cell missing |\n"), [self.WRONG.format(4, "2 cells")])

    def test_where_a_table_ends(self) -> None:
        for after in ("\n" + RUN_ON.replace(" ", "-") + "\n", "## Heading\n", "- a list item\n", "> a quotation\n",
                      "<!-- a comment -->\n", "```\n| not | a row\n```\n"):
            self.assertEqual(findings(TABLE + after), [], after)
        # Prose after the blank line is prose again, and is wrapped as before.
        self.assertEqual(findings(TABLE + "\n" + RUN_ON + "\n"), ["f.md:5: line is 91 columns; the limit is 80"])

    def test_what_is_not_a_table(self) -> None:
        for text in ("```\n" + TABLE + "| 2 | short\n```\n",                 # fenced code
                     "---\na: |\n---\n",                                      # frontmatter
                     "| a | b |\n|---|\n| 1 |\n",                            # delimiter with fewer cells
                     "a line with a | pipe\n\n---\n\ntext\n",              # a rule, not a delimiter
                     "| a lone | row |\n"):
            self.assertEqual(findings(text), [], text)


class TestFix(unittest.TestCase):
    def assert_fixed(self, text: str) -> str:
        """Fix `text`, check the result is clean and stable, and return it."""
        new = cmw.fix_text(text)
        self.assertEqual(cmw.check_text(new, "f.md"), [], new)
        self.assertEqual(cmw.fix_text(new), new, "a second fix changed the file again")
        self.assertEqual(" ".join(new.split()), " ".join(text.split()), "the words changed")
        return new

    def test_paragraph_is_filled_to_the_limit(self) -> None:
        new = self.assert_fixed(f"{LONG}\nand more.\n\nNext paragraph.\n")
        first, second = new.split("\n")[:2]
        self.assertLessEqual(len(first), 80)
        self.assertGreater(len(first) + 1 + len(second.split()[0]), 80, "the first line was not filled")
        self.assertTrue(new.endswith("\n\nNext paragraph.\n"))

    def test_list_items_keep_marker_and_indent(self) -> None:
        new = self.assert_fixed(f"- {LONG}\n  - {LONG}\n3. {LONG}\n- [ ] {LONG}\n")
        lines = new.split("\n")
        self.assertTrue(lines[0].startswith("- alpha") and lines[1].startswith("  ") and not lines[1].startswith("   "))
        nested = next(k for k, line in enumerate(lines) if line.startswith("  - "))
        self.assertTrue(lines[nested + 1].startswith("    ") and not lines[nested + 1].startswith("     "))
        numbered = next(k for k, line in enumerate(lines) if line.startswith("3. "))
        self.assertTrue(lines[numbered + 1].startswith("   ") and not lines[numbered + 1].startswith("    "))
        box = next(k for k, line in enumerate(lines) if line.startswith("- [ ] "))
        self.assertTrue(lines[box + 1].startswith("      "))

    def test_quotation_keeps_its_marker_on_every_line(self) -> None:
        new = cmw.fix_text(f"> {LONG}\n")
        lines = new.strip().split("\n")
        self.assertGreater(len(lines), 1)
        self.assertTrue(all(line.startswith("> ") and len(line) <= 80 for line in lines))
        self.assertEqual(" ".join(line[2:] for line in lines), LONG)

    def test_only_blocks_with_a_finding_change(self) -> None:
        ragged = "Short line one\nshort line two.\n"
        self.assertEqual(cmw.fix_text(ragged + "\n" + LONG + "\n").split("\n\n")[0] + "\n", ragged)

    def test_inline_code_and_link_addresses_are_never_broken(self) -> None:
        code = "`python3 scripts/check_markdown_width.py --fix --width 100 some/long/path`"
        link = "[the long page](https://example.com/a path with spaces/and more of it here)"
        new = self.assert_fixed(f"{WORDS} then {code} and then {link} and the sentence goes on.\n")
        self.assertIn(code, new)
        self.assertIn(link, new)

    def test_a_link_too_long_for_any_line_is_decided_at_read_time(self) -> None:
        link = f"[The long write-up of the design](https://example.com/{'a' * 85})"
        # Alone on its line the link cannot be shortened: it passes before `--fix`, and
        # `--fix` leaves it as it is.
        alone = f"- {link}\n- [Short](x.md)\n"
        self.assertEqual(findings(alone), [])
        self.assertEqual(cmw.fix_text(alone), alone)
        self.assertEqual(cmw.passed_lines(alone, "f.md"),
                         [f"f.md:1: line is {len(link) + 2} columns; passed, it has no place to break"])
        # With words around it, the words wrap and the link stays in one piece.
        new = cmw.fix_text(f"See the design note in {link} for the reasons behind it.\n")
        self.assertEqual(new.split("\n")[:3], ["See the design note in", link, "for the reasons behind it."])
        self.assertEqual(findings(new), [])
        self.assertEqual(len(cmw.passed_lines(new, "f.md")), 1)
        self.assertEqual(cmw.fix_text(new), new)
        # A link that fits on a line may still break inside its label.
        fits = f"{WORDS[:60]} [a label of several words](https://example.com/page) and more.\n"
        self.assertTrue(all(len(line) <= 80 for line in cmw.fix_text(fits).split("\n")))

    def test_passed_lines_are_prose_only(self) -> None:
        text = f"| {LONG} |\n\n```\n{LONG}\n```\n\n## {LONG}\n\n`{LONG}`\n\nShort.\n"
        self.assertEqual(cmw.passed_lines(text, "f.md"),
                         [f"f.md:9: line is {len(LONG) + 2} columns; passed, it has no place to break"])

    def test_a_break_never_creates_a_list_a_heading_or_a_quotation(self) -> None:
        for risky in ("-", "+", "*", "#", "##", ">", "7.", "12)"):
            with self.subTest(risky=risky):
                text = "x" * 74 + f" word {risky} tail and enough further words to need a second line here.\n"
                new = self.assert_fixed(text)
                for line in new.split("\n")[1:]:
                    self.assertNotEqual(line.split(" ")[0], risky, new)

    def test_blocks_that_cannot_be_refilled_safely_are_left_and_still_reported(self) -> None:
        forced = f"{LONG}  \nsecond line after a forced break.\n"
        irregular = f"- {LONG}\n      continuation with an odd indent\n"
        for text in (forced, irregular):
            with self.subTest(text=text[:20]):
                self.assertEqual(cmw.fix_text(text), text)
                self.assertEqual(len(findings(text)), 1)

    def test_exempt_lines_come_through_untouched(self) -> None:
        text = (f"---\ndescription: {LONG}\n---\n# Title\n\n| {LONG} |\n|---|\n\n```\n{LONG}\n```\n\n"
                f"<!-- {LONG} -->\n{LONG}\n")
        new = cmw.fix_text(text)
        kept = text.rsplit(LONG + "\n", 1)[0]
        self.assertTrue(new.startswith(kept))
        self.assertEqual(cmw.check_text(new, "f.md"), [])


class TestFilesAndCommandLine(unittest.TestCase):
    def _tree(self, tmp: str, files: dict[str, str]) -> Path:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _run(self, *args: object) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT_PATH), *map(str, args)], capture_output=True, text=True)

    def test_exit_codes_fix_and_width(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"ok.md": "Short.\n", "notes.txt": LONG + "\n"})
            res = self._run(root)
            self.assertEqual((res.returncode, res.stdout), (0, "markdown width: no findings (1 file)\n"))
            with tempfile.TemporaryDirectory() as empty:
                self.assertEqual(self._run(empty).stdout, "markdown width: no files to check\n")
            (root / "bad.md").write_text(LONG + "\n")
            res = self._run(root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("bad.md:1: line is 105 columns; the limit is 80", res.stdout)
            self.assertIn("--fix", res.stdout)
            self.assertEqual(self._run("--width", 120, root).returncode, 0)
            self.assertEqual(self._run("--width", "wide", root).returncode, 2)
            self.assertEqual(self._run(root / "missing").returncode, 2)
            res = self._run("--fix", root)
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("rewrapped 1 file(s)", res.stdout)
            self.assertEqual((root / "ok.md").read_text(), "Short.\n")
            self.assertEqual(self._run(root).returncode, 0)

    def test_lines_that_pass_over_the_limit_are_named(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"a.md": f"- [A label](https://example.com/{'a' * 85})\n"})
            for args in ((root,), ("--fix", root)):
                res = self._run(*args)
                self.assertEqual(res.returncode, 0)
                self.assertEqual(res.stdout.splitlines(),
                                 ["a.md:1: line is 118 columns; passed, it has no place to break",
                                  "markdown width: no findings (1 file; 1 line(s) over 80 columns passed)"])

    def test_table_rows_are_counted_apart_and_fix_leaves_them(self) -> None:
        text = TABLE + "| 2 | split\n| row | x |\n\n" + RUN_ON + "\n"
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "f.md").write_text(text)
            res = self._run(tmp)
            self.assertEqual(res.returncode, 1)
            self.assertIn("1 line(s) over 80 columns. Run again with --fix to rewrap them.", res.stdout)
            self.assertIn("2 table row(s) with the wrong number of cells. --fix does not change these", res.stdout)
            res = self._run("--fix", tmp)
            self.assertEqual(res.returncode, 1)
            self.assertNotIn("over 80 columns", res.stdout)
            self.assertIn("2 table row(s) with the wrong number of cells.", res.stdout)
            self.assertTrue((Path(tmp) / "f.md").read_text().startswith(TABLE + "| 2 | split\n| row | x |\n\n"))

    def test_fix_reports_what_it_could_not_repair(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"bad.md": f"{LONG}  \nafter a forced break.\n"})
            res = self._run("--fix", root)
            self.assertEqual(res.returncode, 1)
            self.assertIn("by hand", res.stdout)

    def test_installed_files_ignored_files_and_links_are_left_out(self) -> None:
        files = {"README.md": LONG + "\n", "docs/GUIDE.md": LONG + "\n", "vendor/x.md": LONG + "\n",
                 "notes/a.md": LONG + "\n", ".markdown-width-ignore": "# third-party\nvendor/\n",
                 ".dexiotites.json": json.dumps({"files": {"docs/GUIDE.md": "0" * 64}})}
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, files)
            (root / "link.md").symlink_to("README.md")
            self.assertEqual([p.as_posix() for p in cmw.files_to_check(root)], ["README.md", "notes/a.md"])
            (root / ".dexiotites.json").write_text("{ not json")
            self.assertIn("docs/GUIDE.md", [p.as_posix() for p in cmw.files_to_check(root)])

    def test_git_decides_which_files_are_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"build/a.md": LONG, "new.md": LONG, ".github/x.md": LONG, ".gitignore": "build/\n"})
            self.assertEqual([p.as_posix() for p in cmw.files_to_check(root)], ["build/a.md", "new.md"])
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            self.assertEqual([p.as_posix() for p in cmw.files_to_check(root)], [".github/x.md", "new.md"])

    def test_single_file_path_and_fix(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"ok.md": "Short.\n", "bad.md": LONG + "\n", "sibling.md": LONG + "\n"})
            res = self._run(root / "ok.md")
            self.assertEqual((res.returncode, res.stdout), (0, "markdown width: no findings (1 file)\n"))
            res = self._run(root / "bad.md")
            self.assertEqual(res.returncode, 1)
            self.assertIn(f"{(root / 'bad.md').as_posix()}:1: line is 105 columns; the limit is 80", res.stdout)
            res = self._run("--fix", root / "bad.md")
            self.assertEqual(res.returncode, 0, res.stdout)
            self.assertIn("rewrapped 1 file(s)", res.stdout)
            self.assertEqual(self._run(root / "bad.md").returncode, 0)
            self.assertEqual((root / "sibling.md").read_text(encoding="utf-8"), LONG + "\n")
            self.assertEqual(self._run(root / "missing.md").returncode, 2)

    def test_a_named_file_that_is_not_markdown_is_refused_and_left_as_it_is(self) -> None:
        # --fix joins lines, which breaks code: a named Python file once came back unparsable.
        with tempfile.TemporaryDirectory() as tmp:
            code = "total = " + " + ".join(f"value_{n}" for n in range(12)) + "\nprint(total)\n"
            root = self._tree(tmp, {"a.py": code})
            for args in ((root / "a.py",), ("--fix", root / "a.py")):
                res = self._run(*args)
                self.assertEqual(res.returncode, 2, res.stdout)
                self.assertIn("not a Markdown file", res.stderr)
            self.assertEqual((root / "a.py").read_text(encoding="utf-8"), code)


if __name__ == "__main__":
    unittest.main()
