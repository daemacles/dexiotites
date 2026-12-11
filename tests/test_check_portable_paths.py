"""Tests for instructions/lint/check_portable_paths.py, the engineering guide's finish gate.

Three things are covered. The pattern: which paths count as a home directory and which are
placeholders. The two ways to accept a path: the mark on a line and the ignore file. The file
selection: which files are read.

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

SCRIPT_PATH = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_portable_paths.py"
_spec = importlib.util.spec_from_file_location("check_portable_paths", SCRIPT_PATH)
assert _spec is not None and _spec.loader is not None
cpp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpp)


def findings(line: str) -> list[str]:
    """Return the checker's messages for a one-line file."""
    return cpp.check_text(line + "\n", "f.txt")


class TestPattern(unittest.TestCase):
    def test_home_directories_on_each_system_are_findings(self) -> None:
        for line, shown in (('data = "/home/dana/sets"', "/home/dana"),
                            ("cd /Users/dana/code", "/Users/dana"),
                            (r"C:\Users\Dana\code", r"C:\Users\Dana"),
                            (r'"C:\\Users\\Dana\\code"', r"C:\\Users\\Dana"),
                            ("D:/Users/dana/code", "D:/Users/dana"),
                            ("file:///home/dana/x", "/home/dana"),
                            ("PATH=/bin:/home/dana/bin", "/home/dana")):
            with self.subTest(line=line):
                self.assertEqual(findings(line), [f"f.txt:1: home-directory path `{shown}`"])

    def test_placeholders_are_not_findings(self) -> None:
        for line in ("/home/user/data", "/home/<name>/data", "/home/$USER/data", "/home/${USER}/x",
                     "/Users/username/x", "/home/USER/x", "/Users/Shared/x", "/home/*/x", "~/data",
                     r"C:\Users\<name>\x"):
            with self.subTest(line=line):
                self.assertEqual(findings(line), [])

    def test_paths_that_only_contain_the_word_are_not_findings(self) -> None:
        for line in ("https://example.com/home/about", "see docs/home/intro.md", "./home/dana",
                     "${ROOT}/home/dana", "$ROOT/home/dana", "src/Users/dana.py", "/homes/dana"):
            with self.subTest(line=line):
                self.assertEqual(findings(line), [])

    def test_every_finding_on_a_line_is_reported_with_its_line_number(self) -> None:
        got = cpp.check_text("ok\n/home/dana/a and /Users/kim/b\n", "f.txt")
        self.assertEqual(got, ["f.txt:2: home-directory path `/home/dana`",
                               "f.txt:2: home-directory path `/Users/kim`"])

    def test_allow_mark_accepts_its_own_line_only(self) -> None:
        text = "WORKDIR /home/node/app  # portable-paths: allow\nCOPY . /home/node/app\n"
        self.assertEqual(cpp.check_text(text, "Dockerfile"),
                         ["Dockerfile:2: home-directory path `/home/node`"])


class TestFileSelection(unittest.TestCase):
    BAD = "path = /home/dana/x\n"

    def _tree(self, tmp: str, files: dict[str, str]) -> Path:
        root = Path(tmp)
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text, encoding="utf-8")
        return root

    def _run(self, *args: object, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT_PATH), *map(str, args)],
                              capture_output=True, text=True, cwd=cwd)

    def test_exit_codes_and_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"ok.txt": "fine\n"})
            res = self._run(root)
            self.assertEqual((res.returncode, res.stdout), (0, "portable paths: no findings (1 file)\n"))
            (root / "bad.cfg").write_text(self.BAD)
            res = self._run(root)
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stdout.splitlines()[0], "bad.cfg:1: home-directory path `/home/dana`")
            self.assertIn("1 finding(s)", res.stdout)
            self.assertEqual(self._run(root / "missing").returncode, 2)
            self.assertEqual(self._run(cwd=root).returncode, 1)     # default: current directory

    def test_files_the_installer_owns_are_left_out(self) -> None:
        # A project must not edit those files, so it could not clear a finding in one.
        files = {"docs/GUIDE.md": self.BAD, "mine.cfg": "fine\n",
                 ".dexiotites.json": json.dumps({"files": {"docs/GUIDE.md": "0" * 64}})}
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, files)
            self.assertEqual(self._run(root).returncode, 0)
            (root / ".dexiotites.json").write_text("{ not json")
            self.assertEqual(self._run(root).returncode, 1)

    def test_empty_directory_reports_no_files_to_check(self) -> None:
        # A guard that read nothing must not look like a guard that passed.
        with tempfile.TemporaryDirectory() as tmp:
            res = self._run(tmp)
            self.assertEqual((res.returncode, res.stdout), (0, "portable paths: no files to check\n"))
            root = self._tree(tmp, {"vendor/x.txt": "fine\n", ".portable-paths-ignore": "vendor/\n"})
            self.assertEqual(self._run(root).stdout, "portable paths: no files to check\n")

    def test_clean_files_report_checked_count_and_skip_binary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"a.txt": "fine\n", "sub/b.cfg": "also fine\n"})
            (root / "blob.bin").write_bytes(b"\xff\xfe/home/dana/x\x00")
            res = self._run(root)
            self.assertEqual((res.returncode, res.stdout), (0, "portable paths: no findings (2 files)\n"))
            (root / "sub" / "b.cfg").unlink()
            self.assertEqual(self._run(root).stdout, "portable paths: no findings (1 file)\n")
            (root / "a.txt").unlink()               # only the binary file is left: nothing was read
            self.assertEqual(self._run(root).stdout, "portable paths: no files to check\n")

    def test_ignore_file_leaves_out_files_and_folders(self) -> None:
        files = {"vendor/a.txt": self.BAD, "deep/vendor/a.txt": self.BAD, "lock.json": self.BAD,
                 "src/a.txt": self.BAD}
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {**files, ".portable-paths-ignore": "# third-party\nvendor/\n\n*.json\n"})
            # A folder pattern matches from the root only; the ignore file itself is never read.
            self.assertEqual([p.as_posix() for p in cpp.files_to_check(root)],
                             ["deep/vendor/a.txt", "src/a.txt"])

    def test_git_decides_which_files_are_read(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = self._tree(tmp, {"build/a.txt": self.BAD, "new.txt": self.BAD, ".github/ci.yml": self.BAD,
                                    ".cache/a.txt": self.BAD, ".gitignore": "build/\n.cache/\n"})
            # Outside a repository: everything but dot-folders.
            self.assertEqual([p.as_posix() for p in cpp.files_to_check(root)],
                             [".gitignore", "build/a.txt", "new.txt"])
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            # Inside one: tracked and untracked files, dot-folders included, ignored ones not.
            self.assertEqual([p.as_posix() for p in cpp.files_to_check(root)],
                             [".github/ci.yml", ".gitignore", "new.txt"])

    def test_single_file_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clean = Path(tmp) / "ok.txt"
            clean.write_text("fine\n", encoding="utf-8")
            bad = Path(tmp) / "bad.txt"
            bad.write_text(self.BAD, encoding="utf-8")
            blob = Path(tmp) / "blob.bin"
            blob.write_bytes(b"\xff\xfe/home/dana/x\x00")
            res = self._run(clean)
            self.assertEqual((res.returncode, res.stdout), (0, "portable paths: no findings (1 file)\n"))
            res = self._run(bad)
            self.assertEqual(res.returncode, 1)
            self.assertEqual(res.stdout.splitlines()[0], f"{bad.as_posix()}:1: home-directory path `/home/dana`")
            self.assertEqual(self._run(blob).stdout, "portable paths: no files to check\n")
            # A file the ignore file covers is still checked when it is named.
            (Path(tmp) / ".portable-paths-ignore").write_text("bad.txt\n", encoding="utf-8")
            self.assertEqual(self._run(bad).returncode, 1)
            self.assertEqual(self._run(Path(tmp) / "missing.txt").returncode, 2)


if __name__ == "__main__":
    unittest.main()
