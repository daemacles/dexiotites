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
    return [" ".join(finding.split(":", 2)[1:]).split()[0] + " " + finding.split(": ", 1)[1][:2]
            for finding in cpl.check_text(text, "f.md")[0]]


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
                     "| " + self.BAD + " | x |\n",
                     "> " + self.BAD + "\n",
                     "<!-- " + self.BAD + " -->\n",
                     "## " + self.BAD + "\n"):
            self.assertEqual(codes(text), [], text)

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
