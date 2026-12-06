"""Tests for instructions/lint/check_bug_patterns.py, the bug-pattern gate.

Two kinds of test. The first kind puts stand-in programs named like the linters on the
`PATH`; each records its command line and exits with a chosen status. They cover which tool
runs for which files, what each is told, and how the exit statuses combine. The second kind
runs a real linter on a clean and a faulty sample, and is skipped where that linter is not
installed. detekt was not installed where this file was written, so its command line has
only ever met the stand-in.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

SCRIPT = Path(__file__).resolve().parents[1] / "instructions" / "lint" / "check_bug_patterns.py"
PROGRAMS = ("ruff", "cargo", "clang-tidy", "detekt", "biome")

# A stand-in for any of the linters. It appends its name and arguments to the file named by
# FAKE_LOG as one JSON line, with the text of any settings file it was given under "settings",
# prints FAKE_<NAME>_OUTPUT, and exits with FAKE_<NAME>_STATUS. Asked for its version, it
# prints FAKE_<NAME>_VERSION.
# Its first line names this interpreter, because the tests' PATH holds no python3.
FAKE_TOOL = f"""#!{sys.executable}
import json, os, sys
name = os.path.basename(sys.argv[0])
key = name.upper().replace("-", "_")
if sys.argv[1:] == ["clippy", "--version"]:
    sys.exit(int(os.environ.get("FAKE_CLIPPY_MISSING", "0")))
if sys.argv[1:] == ["--version"]:
    print("Version: " + os.environ.get("FAKE_" + key + "_VERSION", "2.6.10"))
    sys.exit(0)
settings = [open(path).read() for path in (arg.split("=", 1)[-1] for arg in sys.argv[1:])
            if os.path.isfile(path) and "-bugs." in path]
with open(os.environ["FAKE_LOG"], "a") as log:
    log.write(json.dumps(dict(name=name, args=sys.argv[1:], settings=settings)) + chr(10))
print(os.environ.get("FAKE_" + key + "_OUTPUT", ""), end="")
sys.exit(int(os.environ.get("FAKE_" + key + "_STATUS", "0")))
"""

SAMPLES = {
    "a.py": "x = 1\n", "Cargo.toml": "[package]\n", "src/lib.rs": "pub fn f() {}\n", "geo.cpp": "int f();\n",
    "geo.hpp": "int f();\n", "A.kt": "class A\n", "b.ts": "let b = 1;\n", "c.mjs": "let c = 1;\n",
}


def write_tree(root: Path, files: dict[str, str]) -> None:
    """Write each file of a mapping from relative path to text below `root`."""
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")


class TestWithStandInTools(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tmp = Path(self._tmp.name)
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.log = self.tmp / "log.jsonl"
        self.proj = self.tmp / "proj"
        self.proj.mkdir()
        self.fake(*PROGRAMS)

    def fake(self, *programs: str, folder: Path | None = None) -> None:
        """Install the stand-in under each program name, in `folder` or on the test's PATH."""
        for program in programs:
            path = (folder or self.bin) / program
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(FAKE_TOOL)
            path.chmod(0o755)

    def run_gate(self, **env: str) -> subprocess.CompletedProcess:
        # The PATH holds the stand-ins and nothing else, so a linter installed on this
        # machine is never run; git is then missing too, and the script walks the folder.
        # HOME is a folder of the test's, so a linter in the real home folder is not found.
        return subprocess.run([sys.executable, str(SCRIPT), str(self.proj)], capture_output=True, text=True,
                              env={"PATH": str(self.bin), "HOME": str(self.tmp / "home"),
                                   "FAKE_LOG": str(self.log), **env})

    def records(self) -> list[dict]:
        """Return what each run of a stand-in recorded, in order."""
        return [json.loads(line) for line in self.log.read_text().splitlines()] if self.log.is_file() else []

    def calls(self) -> dict[str, list[list[str]]]:
        """Return the stand-ins' recorded argument lists, by program name."""
        out: dict[str, list[list[str]]] = {}
        for record in self.records():
            out.setdefault(record["name"], []).append(record["args"])
        return out

    def settings(self, program: str) -> str:
        """Return the settings file the last run of a program was given."""
        (text,) = [r for r in self.records() if r["name"] == program][-1]["settings"]
        return text

    def test_each_language_gets_its_tool_and_its_own_settings(self) -> None:
        write_tree(self.proj, SAMPLES)
        res = self.run_gate()
        self.assertEqual((res.returncode, res.stdout), (0, "bug patterns: no findings (6 files)\n"), res.stderr)
        calls = self.calls()
        self.assertEqual(sorted(calls), sorted(PROGRAMS))
        (ruff,), (cargo,), (tidy,), (detekt,), (biome,) = (calls[p] for p in PROGRAMS)
        self.assertEqual(ruff[:4], ["check", "--no-cache", "--quiet", "--output-format"])
        self.assertEqual(ruff[ruff.index("--") + 1:], ["a.py"])
        self.assertTrue(ruff[ruff.index("--config") + 1].endswith("ruff-bugs.toml"))
        self.assertEqual(cargo, ["clippy", "--all-targets", "--quiet", "--",
                                 "-D", "clippy::correctness", "-D", "clippy::suspicious"])
        # Headers are not handed to clang-tidy. With no compile flags on file it gets a standard.
        self.assertEqual(tidy[0], "--quiet")
        self.assertTrue(tidy[1].startswith("--config-file=") and tidy[1].endswith("clang-tidy-bugs.yaml"))
        self.assertEqual(tidy[2:], ["geo.cpp", "--", "-std=c++17"])
        self.assertEqual(detekt[0], "--build-upon-default-config")
        self.assertEqual(detekt[detekt.index("--input") + 1], "A.kt")
        self.assertEqual(biome[:2], ["lint", "--error-on-warnings"])
        self.assertTrue(biome[2].startswith("--config-path=") and biome[2].endswith("biome-bugs.json"))
        self.assertEqual(biome[3:], ["b.ts", "c.mjs"])

    def test_a_tool_runs_only_where_its_language_is(self) -> None:
        self.assertEqual(self.run_gate().stdout, "bug patterns: no files to check\n")
        write_tree(self.proj, {"a.py": "x = 1\n", "notes.md": "text\n", "src/lib.rs": "pub fn f() {}\n"})
        res = self.run_gate()
        self.assertEqual(res.stdout, "bug patterns: no findings (1 file)\n")
        # Rust files without a Cargo.toml in the checked folder are no crate clippy can read.
        self.assertEqual(sorted(self.calls()), ["ruff"])

    def test_findings_fail_and_name_the_tool(self) -> None:
        write_tree(self.proj, SAMPLES)
        res = self.run_gate(FAKE_RUFF_STATUS="1", FAKE_RUFF_OUTPUT="a.py:1:1: F821 Undefined name\n",
                            FAKE_BIOME_STATUS="1", FAKE_BIOME_OUTPUT="b.ts lint/suspicious/noDebugger\n")
        self.assertEqual(res.returncode, 1)
        self.assertIn("a.py:1:1: F821 Undefined name", res.stdout)
        self.assertIn("b.ts lint/suspicious/noDebugger", res.stdout)
        self.assertIn("bug patterns: findings from ruff, biome.", res.stdout)
        self.assertNotIn("no findings", res.stdout)
        for program, name in (("CARGO", "cargo clippy"), ("CLANG_TIDY", "clang-tidy")):
            res = self.run_gate(**{f"FAKE_{program}_STATUS": "101"})
            self.assertEqual(res.returncode, 1, program)
            self.assertIn(f"findings from {name}.", res.stdout)

    def test_detekt_and_ruff_statuses_tell_findings_from_a_failed_run(self) -> None:
        write_tree(self.proj, {"A.kt": "class A\n", "a.py": "x = 1\n"})
        self.assertEqual(self.run_gate(FAKE_DETEKT_STATUS="2").returncode, 1)
        for failed in ({"FAKE_DETEKT_STATUS": "1"}, {"FAKE_DETEKT_STATUS": "3"}, {"FAKE_RUFF_STATUS": "2"}):
            res = self.run_gate(**failed)
            self.assertEqual(res.returncode, 2, failed)
            self.assertIn("could not run", res.stderr)
            self.assertNotIn("no findings", res.stdout)

    def test_a_missing_tool_is_not_a_pass(self) -> None:
        write_tree(self.proj, SAMPLES)
        (self.bin / "clang-tidy").unlink()
        res = self.run_gate()
        self.assertEqual(res.returncode, 2)
        self.assertIn("the program `clang-tidy` (clang-tidy) was not found, so 1 file(s) were not checked. "
                      "Looked on the PATH, in this project's node_modules/.bin, .venv/bin, venv/bin, and in "
                      "~/.local/bin and ~/.cargo/bin. Install it: https://clang.llvm.org/extra/clang-tidy/",
                      res.stderr)
        self.assertNotIn("no findings", res.stdout)
        # The other tools still ran, and their findings come first.
        self.assertEqual(sorted(self.calls()), ["biome", "cargo", "detekt", "ruff"])
        self.assertEqual(self.run_gate(FAKE_RUFF_STATUS="1").returncode, 1)
        # cargo without its clippy component counts as missing.
        self.fake("clang-tidy")
        res = self.run_gate(FAKE_CLIPPY_MISSING="1")
        self.assertEqual(res.returncode, 2)
        self.assertIn("the program `cargo` (cargo clippy) was not found", res.stderr)

    def test_a_tool_outside_the_path_is_found_in_the_project_and_the_home_folder(self) -> None:
        write_tree(self.proj, {"a.py": "x = 1\n", "b.ts": "let b = 1;\n"})
        for program in ("ruff", "biome"):
            (self.bin / program).unlink()
        res = self.run_gate()
        self.assertEqual(res.returncode, 2)
        self.assertIn("npm install --save-dev --save-exact @biomejs/biome, or without npm the standalone program "
                      "from https://github.com/biomejs/biome/releases", res.stderr)
        self.assertIn("the PyPI package named biome is something else", res.stderr)
        self.fake("ruff", folder=self.proj / ".venv" / "bin")
        self.fake("biome", folder=self.tmp / "home" / ".local" / "bin")
        res = self.run_gate()
        self.assertEqual((res.returncode, res.stdout), (0, "bug patterns: no findings (2 files)\n"), res.stderr)
        self.assertEqual(sorted(self.calls()), ["biome", "ruff"])

    def test_ruff_checks_against_the_projects_python_version(self) -> None:
        write_tree(self.proj, {"a.py": "x = 1\n"})
        cases = (({}, None),
                 ({"pyproject.toml": '[project]\nrequires-python = ">= 3.14"\n'}, "py314"),
                 ({"pyproject.toml": '[project]\nrequires-python = ">=3.9,<4"\n'}, "py39"),
                 ({"pyproject.toml": '[project]\nrequires-python = ">=3.9"\n[tool.ruff]\ntarget-version = "py312"\n'},
                  "py312"),
                 ({"pyproject.toml": '[project]\nrequires-python = ">=3.9"\n', "ruff.toml": "target-version = 'py311'\n"},
                  "py311"),
                 ({"pyproject.toml": '[project]\nname = "p"\n'}, None))
        for files, expected in cases:
            with self.subTest(files=files):
                for name in ("pyproject.toml", "ruff.toml"):
                    (self.proj / name).unlink(missing_ok=True)
                write_tree(self.proj, files)
                self.run_gate()
                settings = self.settings("ruff")
                if expected is None:
                    self.assertNotIn("target-version", settings)
                    self.assertTrue(settings.startswith("[lint]\n"))
                else:
                    # Above [lint]: ruff rejects the key inside that table.
                    self.assertTrue(settings.startswith(f'target-version = "{expected}"\n\n[lint]\n'), settings)

    def test_biome_settings_use_the_key_its_version_knows(self) -> None:
        write_tree(self.proj, {"b.ts": "let b = 1;\n"})
        for version, key in (("2.6.10", '"preset": "recommended"'), ("2.5.0", '"preset": "recommended"'),
                             ("2.4.9", '"recommended": true'), ("2.0.0", '"recommended": true')):
            self.run_gate(FAKE_BIOME_VERSION=version)
            settings = json.loads(self.settings("biome"))["linter"]["rules"]
            self.assertEqual(self.settings("biome").count(key), 2, version)
            self.assertEqual(settings["suspicious"]["noExplicitAny"], "off")
            self.assertEqual("preset" in settings, key.startswith('"preset'), version)
            self.assertEqual("recommended" in settings, not key.startswith('"preset'), version)

    def test_clang_tidy_uses_the_projects_compile_flags(self) -> None:
        write_tree(self.proj, {"geo.cpp": "int f();\n", "build/compile_commands.json": "[]\n"})
        self.run_gate()
        (tidy,) = self.calls()["clang-tidy"]
        self.assertEqual(tidy[2:], [f"-p={(self.proj / 'build').resolve()}", "geo.cpp"])
        self.log.unlink()
        (self.proj / "build/compile_commands.json").unlink()
        (self.proj / "compile_flags.txt").write_text("-std=c++20\n")
        self.run_gate()
        self.assertEqual(self.calls()["clang-tidy"][0][2:], ["geo.cpp"])
        # The note about missing flags is printed only with findings, where it explains them.
        (self.proj / "compile_flags.txt").unlink()
        res = self.run_gate(FAKE_CLANG_TIDY_STATUS="1", FAKE_CLANG_TIDY_OUTPUT="geo.cpp:1: error\n3 warnings generated.\n")
        self.assertIn("no compile_commands.json or compile_flags.txt", res.stdout)
        self.assertNotIn("warnings generated", res.stdout)
        self.assertNotIn("compile_flags", self.run_gate().stdout)

    def test_biome_from_the_project_is_preferred(self) -> None:
        write_tree(self.proj, {"b.ts": "let b = 1;\n"})
        self.fake("biome", folder=self.proj / "node_modules" / ".bin")
        # With one on the PATH too, the project's runs: the PATH's would fail here.
        (self.bin / "biome").write_text(f"#!{sys.executable}\nimport sys\nsys.exit(1)\n")
        res = self.run_gate()
        self.assertEqual((res.returncode, res.stdout), (0, "bug patterns: no findings (1 file)\n"), res.stderr)
        (self.bin / "biome").unlink()
        res = self.run_gate()
        self.assertEqual((res.returncode, res.stdout), (0, "bug patterns: no findings (1 file)\n"), res.stderr)

    def test_which_files_are_handed_over(self) -> None:
        names = ("a.py", "vendor/v.py", "shipped/s.py", ".hidden/h.py", "node_modules/p/n.py", "target/t.py",
                 "lib.min.js", "app.js")
        write_tree(self.proj, {name: "x = 1\n" for name in names})
        write_tree(self.proj, {".bug-lint-ignore": "# not ours\nvendor/\n",
                               ".dexiotites.json": json.dumps({"files": {"shipped/s.py": "0" * 64}})})
        self.run_gate()
        calls = self.calls()
        self.assertEqual(calls["ruff"][0][-1:], ["a.py"])
        self.assertEqual(calls["biome"][0][3:], ["app.js"])

    def test_many_files_go_to_a_tool_in_several_runs(self) -> None:
        write_tree(self.proj, {f"m{n:03}.py": "x = 1\n" for n in range(450)})
        res = self.run_gate()
        self.assertEqual(res.stdout, "bug patterns: no findings (450 files)\n")
        runs = self.calls()["ruff"]
        self.assertEqual([len(run[run.index("--") + 1:]) for run in runs], [200, 200, 50])

    def test_a_folder_that_does_not_exist(self) -> None:
        res = subprocess.run([sys.executable, str(SCRIPT), str(self.tmp / "missing")], capture_output=True, text=True)
        self.assertEqual(res.returncode, 2)


BAD_PYPROJECT = '[project]\nname = "p"\nversion = "0"\nrequires-python = ">=3.14"\n'
BAD = {
    "ruff": ({"a.py": "def f(x=[]):\n    return undefined_name + x\n",
              "pyproject.toml": '[project]\nname = "p"\nversion = "0"\nrequires-python = ">=3.14"\n'},
             ("F821", "B006")),
    "cargo": ({"Cargo.toml": '[package]\nname = "p"\nversion = "0.1.0"\nedition = "2021"\n',
               "src/lib.rs": "pub fn f(mut x: i32) -> i32 {\n    x =- 1;\n    x\n}\n"},
              ("suspicious_assignment_formatting",)),
    "clang-tidy": ({"compile_flags.txt": "-std=c++17\n",
                    "geo.cpp": "int f(int a) {\n  if (a > 1);\n  { return 1; }\n  return 0;\n}\n"},
                   ("bugprone-suspicious-semicolon",)),
    "biome": ({"b.ts": "export function f(a: number): boolean {\n  debugger;\n  return a === NaN;\n}\n"},
              ("noDebugger", "useIsNan")),
}
GOOD = {
    # Style a general linter would report, and this gate must not: a long line, a camelCase
    # name in Python, `any` in TypeScript.
    # Also a class named in its own method's annotation, which Python 3.14 resolves later.
    "ruff": {"a.py": "import os\n\n\ndef Fn(x=None):\n    return os.sep if x is None else x  " + "# long " * 30 + "\n"
                     "\n\nclass Engine:\n    def clone(self) -> Engine:\n        return self\n",
             "pyproject.toml": BAD_PYPROJECT},
    "cargo": {"Cargo.toml": BAD["cargo"][0]["Cargo.toml"],
              "src/lib.rs": "pub fn f(v: &[u32]) -> u32 {\n    let mut n = 0;\n"
                            "    for i in 0..v.len() {\n        n += v[i];\n    }\n    return n;\n}\n"},
    "clang-tidy": {"compile_flags.txt": "-std=c++17\n", "geo.cpp": "int F_(int a) {\n  return a + 1;\n}\n"},
    "biome": {"b.ts": "export function f(a: any): string {\n  return String(a);\n}\n"},
}


class TestWithRealTools(unittest.TestCase):
    """Each linter that is installed, on a faulty sample and on one with style faults only."""

    def check(self, program: str) -> None:
        local = Path(os.environ.get("BIOME_BIN", "")) if program == "biome" else None
        if not shutil.which(program) and not (local and local.is_file()):
            self.skipTest(f"{program} is not installed")
        files, expected = BAD[program]
        with tempfile.TemporaryDirectory() as tmp:
            for case, tree in (("bad", files), ("good", GOOD[program])):
                proj = Path(tmp) / case
                write_tree(proj, tree)
                if local and local.is_file():
                    (proj / "node_modules" / ".bin").mkdir(parents=True)
                    (proj / "node_modules" / ".bin" / "biome").symlink_to(local)
                res = subprocess.run([sys.executable, str(SCRIPT), "."], cwd=proj, capture_output=True, text=True,
                                     timeout=600)
                if case == "good":
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertEqual(res.stdout, "bug patterns: no findings (1 file)\n", res.stderr)
                    continue
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                for text in expected:
                    self.assertIn(text, res.stdout)

    def test_ruff(self) -> None:
        self.check("ruff")

    def test_clippy(self) -> None:
        self.check("cargo")

    def test_clang_tidy(self) -> None:
        self.check("clang-tidy")

    def test_biome(self) -> None:
        self.check("biome")


if __name__ == "__main__":
    unittest.main()
