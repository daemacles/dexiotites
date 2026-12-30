"""Tests for instructions/lint/check_prose_load.py, the advisory score for documents.

Three things are covered: what each rule counts, which text is left out of the count, and
which files are read and what the command line prints. The command as the guide gives it is
tested in tests/test_lint_configs.py.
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

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_prose_load.py"
_spec = importlib.util.spec_from_file_location("check_prose_load", SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
cpl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpl)

WORDS_31 = " ".join(["word"] * 30) + " end."
WORDS_30 = " ".join(["word"] * 29) + " end."


def codes(text: str) -> list[str]:
    """Return each finding for a text as `line code`, in order."""
    return [" ".join(finding.split(":", 2)[1:]).split()[0] + " " + finding.split(": ", 1)[1].split()[0]
            for finding in cpl.check_text(text, "f.md")[0]]


class TestCompressedProse(unittest.TestCase):
    """P6 to P10, the counts for text that is short and still hard to read."""

    def test_things_to_hold_in_a_sentence(self) -> None:
        # Two code names, one identifier and one number are four things: at the limit.
        self.assertEqual(codes("Run `a` and `b` for E35 on 2026-12-13 here.\n"), [])
        self.assertEqual(cpl.check_text("Run `a` and `b` for E35 and T22 on 2026-12-13 here.\n", "f.md")[0],
                         ["f.md:1: P6 5 code names, numbers, acronyms and identifiers in one sentence"])
        # A thing named twice is held once, and a date or a version is one number.
        self.assertEqual(codes("Use E35 here, then E35 there, then E35 again in 3.11 or 3.12 today.\n"), [])
        # Words are not counted, and neither is an acronym every reader knows.
        self.assertEqual(codes("The README and the API and the URL and the CLI and the JSON file agree.\n"), [])

    def test_an_acronym_is_reported_once_where_it_is_first_used_without_its_long_form(self) -> None:
        self.assertEqual(cpl.check_text("The LOD was reached early.\n\nThe LOD fell again later.\n", "f.md")[0],
                         ['f.md:1: P7 acronym "LOD" is not expanded at its first use'])
        for text in ("The limit of detection (LOD) was reached early.",
                     "The LOD, the limit of detection, was reached early.",
                     "We used evolutionary operation, or EVOP, between the batches.",
                     "It MUST NOT fail, and a WARNING is printed.",
                     "Plural forms such as limits of detection (LODs) count too."):
            self.assertEqual(codes(text + "\n"), [], text)
        # An identifier is not an acronym, and a code name is not read at all.
        self.assertEqual(codes("See PROC-5 and E35 and `XYZ` for the rule.\n"), [])

    def test_shorthand(self) -> None:
        for text, mark in (("The parser -> the checker -> the report is the order.", "->"),
                           ("The input → the output is one step.", "→"),
                           ("Run the build/test/deploy steps in turn.", "build/test/deploy"),
                           ("Install it w/ the usual flags here.", "w/"),
                           ("Compare the old run vs the new run.", "vs")):
            self.assertEqual(cpl.check_text(text + "\n", "f.md")[0], [f'f.md:1: P8 shorthand "{mark}"'], text)
        for text in ("Open docs/guides/intro.md and read it.", "The and/or choice is yours here.",
                     "See [the page](https://example.com/a/b/c) for more.", "Run `a -> b` to see it.",
                     'The marks "->" and *w/* are shorthand.', "The canvas was repainted twice."):
            self.assertEqual(codes(text + "\n"), [], text)
        # The end of an HTML comment is not an arrow.
        self.assertEqual(codes("Some text here.\n\n<!-- a note\nthat ends here\n-->\n"), [])

    def test_a_table_with_long_cells_is_reported_once(self) -> None:
        short = "| Name | Use |\n|---|---|\n| `a` | Runs the first check |\n"
        self.assertEqual(codes(short), [])
        ten = " ".join(["word"] * 10)
        self.assertEqual(codes(f"| Name | Use |\n|---|---|\n| `a` | {ten} |\n"), [])
        long = f"Intro line here.\n\n| Name | Use |\n|:--|--:|\n| `a` | {ten} more |\n| `b` | {ten} more |\n"
        self.assertEqual(cpl.check_text(long, "f.md")[0], ["f.md:3: P9 table with 2 cells of more than 10 words"])
        # Left out like other text: a table in fenced code, and one under Records or References.
        self.assertEqual(codes(f"```\n| a | {ten} more |\n```\n"), [])
        self.assertEqual(codes(f"## References\n\n| a | {ten} more |\n"), [])
        # The left-out section ends at the next heading of its level, not at a deeper one.
        self.assertEqual(codes(f"## Records\n\n### Part\n\n| a | {ten} more |\n"), [])
        self.assertEqual(codes(f"## Records\n\nText here.\n\n## Next\n\n| a | {ten} more |\n"), ["7 P9"])

    def test_phrases_that_point_off_the_page(self) -> None:
        self.assertEqual(cpl.check_text("Apply the fix as discussed and stop.\n", "f.md")[0],
                         ['f.md:1: P10 phrase that points off the page, "as discussed"'])
        self.assertEqual(codes("Use the table, see above, for the limits.\n"), ["1 P10"])
        # A bold label before a phrase in emphasis does not hide the emphasis.
        self.assertEqual(codes("**Pointers:** phrases such as *as discussed* and *in order to* are named.\n"), [])
        for text in ('A phrase such as "as discussed" points at nothing.', "The page renders the same as before.",
                     "The discussion was short and clear."):
            self.assertEqual(codes(text + "\n"), [], text)

    def test_the_summary_line_tells_p1_from_p10(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.md"
            path.write_text("Apply the fix as discussed and stop.\n")
            done = subprocess.run([sys.executable, str(SCRIPT_PATH), str(path)], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0)
        self.assertIn("; P10 1\n", done.stdout)


class TestRules(unittest.TestCase):
    def test_sentence_length(self) -> None:
        self.assertEqual(codes(WORDS_30 + "\n"), [])
        self.assertEqual(cpl.check_text(WORDS_31 + "\n", "f.md")[0], ["f.md:1: P1 sentence of 31 words"])
        # Two sentences of 20 words are not one of 40, and a wrapped sentence is one sentence.
        twenty = " ".join(["word"] * 19) + " end."
        self.assertEqual(codes(twenty + " Then " + twenty + "\n"), [])
        self.assertEqual(codes(WORDS_31.replace(" word word end.", "\nword word end.") + "\n"), ["1 P1"])
        # A code name counts as one word and a link's address as none.
        self.assertEqual(codes(WORDS_30.replace("word end.", "`a long code name` end.") + "\n"), [])
        self.assertEqual(codes(WORDS_30.replace("word end.", "[word](https://example.com/a/b) end.") + "\n"), [])

    def test_code_names(self) -> None:
        self.assertEqual(codes("Run `a` and then `b` here.\n"), [])
        self.assertEqual(cpl.check_text("Run `a`, `b` and `c` here.\n", "f.md")[0],
                         ["f.md:1: P2 3 code names in one sentence"])
        self.assertEqual(codes("Run `a` and `b` here. Then run `c` and `d` there.\n"), [])

    def test_asides(self) -> None:
        self.assertEqual(codes("The check (a new one) failed here.\n"), ["1 P3"])
        for text in ("See [the guide](docs/WRITING.md) for more.", "Call `f(x)` to start it.",
                     "Add the item(s) to the list.", "The check failed here."):
            self.assertEqual(codes(text + "\n"), [], text)

    def test_paragraph_length(self) -> None:
        five = " ".join(f"Sentence number {n} is here." for n in range(5))
        self.assertEqual(codes(five + "\n"), [])
        self.assertEqual(cpl.check_text(five + " One more sentence.\n", "f.md")[0],
                         ["f.md:1: P4 paragraph of 6 sentences"])
        # A list item is not a paragraph for this rule.
        self.assertEqual(codes("- " + five + " One more sentence.\n"), [])

    def test_filler(self) -> None:
        self.assertEqual(cpl.check_text("We did it in order to finish.\n", "f.md")[0],
                         ['f.md:1: P5 filler phrase "in order to"'])
        self.assertEqual(codes("Prior to the run, utilise the tool.\n"), ["1 P5", "1 P5"])
        # A phrase that is being talked about is not being used.
        for text in ('Write *to*, not *in order to*, in a rule.', 'The phrase "prior to" is filler here.'):
            self.assertEqual(codes(text + "\n"), [], text)

    def test_line_numbers_and_counts(self) -> None:
        text = "# Title\n\nA short first sentence here.\nThe aside (this one) is on line four.\n\n- An item (with an aside).\n"
        found, count, words = cpl.check_text(text, "docs/a.md")
        self.assertEqual(found, ["docs/a.md:4: P3 aside in brackets", "docs/a.md:6: P3 aside in brackets"])
        self.assertEqual((count, words), (3, 18))


class TestTextLeftOut(unittest.TestCase):
    BAD = "The check (a new one) ran `a`, `b` and `c` in order to finish."

    def test_text_that_is_not_prose(self) -> None:
        for text in ("---\ntitle: " + self.BAD + "\n---\n",
                     "```\n" + self.BAD + "\n```\n",
                     "    " + self.BAD + "\n",
                     "> " + self.BAD + "\n",
                     "<!-- " + self.BAD + " -->\n",
                     "## " + self.BAD + "\n"):
            self.assertEqual(codes(text), [], text)
        # A table row is not read as a sentence. Only the count for long cells, P9, sees it.
        self.assertEqual(codes("| " + self.BAD + " | x |\n"), ["1 P9"])

    def test_records_and_references_sections(self) -> None:
        for name in ("Records", "References (for the human reader)", "records"):
            text = f"## Part\n\nFine text here.\n\n### {name}\n\n1. {self.BAD}\n\n{self.BAD}\n"
            self.assertEqual(codes(text), [], name)
            # The section ends at the next heading of its level or above, not at a deeper one.
            self.assertEqual(len(codes(text + "\n#### Deeper\n\n" + self.BAD + "\n")), 0, name)
            self.assertEqual(len(codes(text + "\n### Next\n\n" + self.BAD + "\n")), 3, name)
            self.assertEqual(len(codes(text + "\n## Part 2\n\n" + self.BAD + "\n")), 3, name)
        self.assertEqual(len(codes("### Recorded results\n\n" + self.BAD + "\n")), 3)

    def test_prose_is_still_counted_after_text_left_out(self) -> None:
        text = "```\ncode\n```\n\n" + self.BAD + "\n\n| a | b |\n\n" + self.BAD + "\n"
        self.assertEqual(codes(text), ["5 P2", "5 P3", "5 P5", "9 P2", "9 P3", "9 P5"])


class TestFilesAndCommandLine(unittest.TestCase):
    BAD = "The check (a new one) failed here.\n"

    def _tree(self, tmp: str, files: dict[str, str]) -> Path:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _run(self, *args: object) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT_PATH), *map(str, args)], capture_output=True, text=True)

    def test_which_files_are_read(self) -> None:
        files = {name: self.BAD for name in ("README.md", "docs/a.md", "docs/b.md", "docs/deep/c.md", "notes.md",
                                             "src/README.md", "docs/vendor.md", "docs/GUIDE.md", "docs/a.txt")}
        files[".prose-load-ignore"] = "# not ours\ndocs/vendor.md\n"
        files[".dexiotites.json"] = json.dumps({"files": {"docs/GUIDE.md": "0" * 64}})
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, files)
            self.assertEqual([p.as_posix() for p in cpl.prose_files(root)], ["README.md", "docs/a.md", "docs/b.md"])
            (root / "README.md").unlink()
            self.assertEqual([p.as_posix() for p in cpl.prose_files(root)], ["docs/a.md", "docs/b.md"])

    def test_findings_never_fail_the_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            res = self._run(tmp)
            self.assertEqual((res.returncode, res.stdout), (0, "prose load: no files to check\n"))
            root = self._tree(tmp, {"README.md": "A fine sentence here.\n", "docs/a.md": "Another fine one here.\n"})
            res = self._run(root)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout.splitlines(), [
                "README.md: 1 sentences, average 4.0 words; no findings",
                "docs/a.md: 1 sentences, average 4.0 words; no findings",
                "prose load: no findings (2 files)"])
            (root / "docs/a.md").write_text(self.BAD + "\nRun `a`, `b` and `c` (now) here.\n")
            res = self._run(root)
            self.assertEqual(res.returncode, 0, "advice must not fail a run")
            self.assertEqual(res.stdout.splitlines(), [
                "docs/a.md:1: P3 aside in brackets",
                "docs/a.md:3: P2 3 code names in one sentence",
                "docs/a.md:3: P3 aside in brackets",
                "README.md: 1 sentences, average 4.0 words; no findings",
                "docs/a.md: 2 sentences, average 7.0 words; P2 1, P3 2",
                "prose load: 3 finding(s) in 2 files. Advice only: see docs/WRITING.md section 10."])
            self.assertEqual(self._run(root / "missing").returncode, 2)

    def test_single_file_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp) / "standalone.md"
            clean.write_text("A fine sentence here.\n", encoding="utf-8")
            res = self._run(clean)
            self.assertEqual(res.returncode, 0)
            self.assertEqual(res.stdout.splitlines(), [
                f"{clean.as_posix()}: 1 sentences, average 4.0 words; no findings",
                "prose load: no findings (1 file)"])
            bad = Path(tmp) / "notes.md"
            bad.write_text(self.BAD + "\n")
            res = self._run(bad)
            self.assertEqual(res.returncode, 0, "advice must not fail a run")
            self.assertEqual(res.stdout.splitlines(), [
                f"{bad.as_posix()}:1: P3 aside in brackets",
                f"{bad.as_posix()}: 1 sentences, average 7.0 words; P3 1",
                "prose load: 1 finding(s) in 1 file. Advice only: see docs/WRITING.md section 10."])
            self.assertEqual(self._run(Path(tmp) / "missing.md").returncode, 2)


if __name__ == "__main__":
    unittest.main()
