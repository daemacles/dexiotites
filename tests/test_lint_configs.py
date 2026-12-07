"""Integration tests for the doc-linter configs in instructions/lint/.

Each test copies a compliant fixture project and a non-compliant one, `good` and `bad`, from
tests/fixtures/lint/ into a temporary folder, installs the distributed config there, runs
the language's finish-gate command from COMMENTING.md section 8, and expects the good
project to pass and the bad one to fail. A test is skipped when its tool isn't installed:
    Kotlin  detekt 2.0 CLI: `detekt` on PATH, or DETEKT_CLI_JAR=<path to detekt-cli-*-all.jar>
    Rust    cargo with clippy
    Python  ruff
    Lua     lua-language-server

The engineering guide has two gate scripts of its own, `check_portable_paths.py` and
`check_markdown_width.py`. Their commands are read from SOFTWARE-ENGINEERING.md section 9 and
need only Python.

The Lua gate has a second command, `check_lua_docs.py`, which needs only Python and so always
runs. Its test also pins down why it exists: it must report the functions the language server
passes.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
LINT = REPO_ROOT / "instructions" / "lint"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "lint"


def _run(cmd: list[str] | str, cwd: Path, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a command and capture its output. A string, unlike a list, runs through the shell."""
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=600, env=env,
                          shell=isinstance(cmd, str))


def gate_commands(language: str) -> list[str]:
    """Return the finish-gate commands COMMENTING.md section 8 gives for `language`.

    The tests run these exact strings, so the commands agents are told to run are the ones
    proven against the fixtures.
    """
    guide = (REPO_ROOT / "instructions" / "COMMENTING.md").read_text(encoding="utf-8")
    section = guide.split("\n## 8.", 1)[1].split("\n## ", 1)[0]
    for line in section.splitlines():
        cells = line.split("|")
        if len(cells) >= 4 and cells[1].strip() == language:
            return re.findall(r"`([^`]+)`", cells[3])
    raise AssertionError(f"COMMENTING.md section 8 has no gate row for {language}")


def engineering_gates() -> dict[str, str]:
    """Return the finish-gate commands of SOFTWARE-ENGINEERING.md section 9, by script name."""
    guide = (REPO_ROOT / "instructions" / "SOFTWARE-ENGINEERING.md").read_text(encoding="utf-8")
    section = guide.split("\n## 9.", 1)[1].split("\n## ", 1)[0]
    commands = re.findall(r"\| `(python3 scripts/(\S+) [^`]*)` \|", section)
    assert len(commands) == 2, f"expected two gate commands in section 9, found {commands}"
    return {script: command for command, script in commands}


def _detekt_cmd() -> list[str] | None:
    if shutil.which("detekt"):
        return ["detekt"]
    jar = os.environ.get("DETEKT_CLI_JAR")
    if jar and Path(jar).is_file() and shutil.which("java"):
        return ["java", "-jar", jar]
    return None


class TestDocLinterConfigs(unittest.TestCase):
    def _copy(self, lang: str, case: str, tmp: str) -> Path:
        dest = Path(tmp) / f"{lang}-{case}"
        shutil.copytree(FIXTURES / lang / case, dest)
        return dest

    @unittest.skipUnless(_detekt_cmd(), "detekt CLI not available (set DETEKT_CLI_JAR)")
    def test_kotlin_detekt(self) -> None:
        cmd = _detekt_cmd()
        assert cmd is not None
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = self._copy("kotlin", case, tmp)
                res = _run(cmd + ["--input", str(proj), "--config", str(LINT / "detekt-comments.yml"),
                                  "--build-upon-default-config"], proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if not should_pass:
                    for rule in ("UndocumentedPublicClass", "UndocumentedPublicFunction",
                                 "UndocumentedPublicProperty", "OutdatedDocumentation"):
                        self.assertIn(rule, res.stdout + res.stderr)

    @unittest.skipUnless(shutil.which("cargo") and _run(["cargo", "clippy", "--version"], REPO_ROOT).returncode == 0,
                         "cargo clippy not available")
    def test_rust_clippy_and_rustdoc(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = self._copy("rust", case, tmp)
                with (proj / "Cargo.toml").open("a", encoding="utf-8") as f:
                    f.write("\n" + (LINT / "rust-cargo-lints.toml").read_text(encoding="utf-8"))
                env = dict(os.environ, CARGO_TARGET_DIR=str(Path(tmp) / "target"))
                clippy_cmd, doc_cmd = gate_commands("Rust")
                clippy = _run(clippy_cmd, proj, env)
                doc = _run(doc_cmd, proj, env)
                passed = clippy.returncode == 0 and doc.returncode == 0
                self.assertEqual(passed, should_pass, f"{case}:\n{clippy.stderr}{doc.stderr}")
                if not should_pass:
                    # Each shipped lint must be reported as an error, not merely a warning.
                    for finding in ("missing documentation for", "missing `# Errors` section",
                                    "missing `# Panics` section", "missing a `# Safety` section",
                                    "unsafe block missing a safety comment"):
                        self.assertRegex(clippy.stderr, rf"(?m)^error: .*{re.escape(finding)}")
                    self.assertIn("unresolved link", doc.stderr)
                else:
                    # The good fixture has a clippy style warning: the gate must show it, not fail on it.
                    self.assertIn("needless_return", clippy.stderr)

    @unittest.skipUnless(shutil.which("ruff"), "ruff not available")
    def test_python_ruff(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = self._copy("python", case, tmp)
                shutil.copy(LINT / "ruff-docstrings.toml", proj / "ruff.toml")
                (gate,) = gate_commands("Python")
                res = _run(gate, proj, dict(os.environ, RUFF_NO_CACHE="true"))
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if not should_pass:
                    for code in ("D100", "D103", "D417"):
                        self.assertIn(code, res.stdout)

    @unittest.skipUnless(shutil.which("lua-language-server"), "lua-language-server not available")
    def test_lua_luals(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = self._copy("lua", case, tmp)
                shutil.copy(LINT / "luarc-docs.json", proj / ".luarc.json")
                (gate, _checker) = gate_commands("Lua")
                res = _run(f"{gate} --logpath={Path(tmp) / 'log'}", proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")

    def test_portable_paths_gate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for case, text, should_pass in (("good", 'DATA = "~/data"  # or /home/<name>/data\n', True),
                                            ("bad", 'DATA = "/home/dana/data"\n', False)):
                proj = Path(tmp) / case
                (proj / "scripts").mkdir(parents=True)
                shutil.copy(LINT / "check_portable_paths.py", proj / "scripts" / "check_portable_paths.py")
                (proj / "settings.py").write_text(text)
                res = _run(engineering_gates()["check_portable_paths.py"], proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if not should_pass:
                    self.assertIn("settings.py:1: home-directory path `/home/dana`", res.stdout)

    def test_markdown_width_gate(self) -> None:
        long_line = "This sentence is prose, and it runs on well past the eightieth column of the page.\n"
        table = "| A cell | " + "a long cell " * 8 + "|\n"
        with tempfile.TemporaryDirectory() as tmp:
            for case, text, should_pass in (("good", "# Notes\n\n" + table + "\nShort prose.\n", True),
                                            ("bad", "# Notes\n\n" + long_line, False)):
                proj = Path(tmp) / case
                (proj / "scripts").mkdir(parents=True)
                shutil.copy(LINT / "check_markdown_width.py", proj / "scripts" / "check_markdown_width.py")
                (proj / "NOTES.md").write_text(text)
                gate = engineering_gates()["check_markdown_width.py"]
                res = _run(gate, proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if not should_pass:
                    self.assertIn("NOTES.md:3: line is 82 columns; the limit is 80", res.stdout)
                    # The fix mode named in the guide's section 11 clears the finding.
                    fix = _run(gate.replace("check_markdown_width.py ", "check_markdown_width.py --fix "), proj)
                    self.assertEqual(fix.returncode, 0, fix.stdout + fix.stderr)
                    self.assertEqual(_run(gate, proj).returncode, 0)

    def test_lua_checker(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = self._copy("lua", case, tmp)
                (proj / "scripts").mkdir()
                shutil.copy(LINT / "check_lua_docs.py", proj / "scripts" / "check_lua_docs.py")
                (_luals, gate) = gate_commands("Lua")
                res = _run(gate, proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if not should_pass:
                    # `clamp` is a local used only in the file, `scale` a local returned in a
                    # table, `M.slant_range` a function declared as a field. lua-language-server
                    # 3.19.2 reports none of the three.
                    for finding in ("geo.lua:1: the file must start with a `--` header comment",
                                    "function `M.slant_range` has no `---` doc comment",
                                    "function `M.add` has no `---@param b` line",
                                    "function `GlobalHelper` has no `---` doc comment",
                                    "function `clamp` has no `---` doc comment",
                                    "function `scale` has no `---` doc comment"):
                        self.assertIn(finding, res.stdout)


class TestProseScore(unittest.TestCase):
    """The command docs/WRITING.md gives for `check_prose_load.py`, on a project."""

    def test_the_guides_command_runs_the_script_and_never_fails(self) -> None:
        guide = (REPO_ROOT / "instructions" / "WRITING.md").read_text(encoding="utf-8")
        (command,) = set(re.findall(r"`(python3 scripts/check_prose_load\.py [^`]*)`", guide))
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "scripts").mkdir()
            shutil.copy(LINT / "check_prose_load.py", proj / "scripts" / "check_prose_load.py")
            (proj / "README.md").write_text("The check (a new one) ran `a`, `b` and `c` here.\n")
            res = _run(command, proj)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("README.md:1: P2 3 code names in one sentence", res.stdout)
            self.assertIn("prose load: 2 finding(s) in 1 file.", res.stdout)


class TestBugPatternGate(unittest.TestCase):
    """The command the engineering guide gives for `check_bug_patterns.py`, on a project.

    What the script does with each linter is tested in tests/test_check_bug_patterns.py.
    """

    def test_the_guides_command_runs_the_script(self) -> None:
        guide = (REPO_ROOT / "instructions" / "SOFTWARE-ENGINEERING.md").read_text(encoding="utf-8")
        part = guide.split("<!-- dexiotites:with bug-lints -->", 1)[1].split("<!-- dexiotites:end-with -->", 1)[0]
        (gate,) = re.findall(r"`(python3 scripts/check_bug_patterns\.py [^`]*)`", part)
        with tempfile.TemporaryDirectory() as tmp:
            proj = Path(tmp)
            (proj / "scripts").mkdir()
            shutil.copy(LINT / "check_bug_patterns.py", proj / "scripts" / "check_bug_patterns.py")
            if shutil.which("ruff") is None:
                self.skipTest("ruff is not installed")
            # Without a manifest the copied script is a project file, and passes its own rules.
            res = _run(gate, proj)
            self.assertEqual((res.returncode, res.stdout), (0, "bug patterns: no findings (1 file)\n"), res.stderr)
            (proj / "a.py").write_text("def f():\n    return undefined_name\n")
            res = _run(gate, proj)
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn("a.py:2:12: F821", res.stdout)


class TestJsGate(unittest.TestCase):
    """`check_js_docs.py` on a compliant and a non-compliant project, by the guide's command."""

    def test_gate(self) -> None:
        self.assertEqual(gate_commands("TypeScript"), gate_commands("JavaScript"))
        (gate,) = gate_commands("TypeScript")
        with tempfile.TemporaryDirectory() as tmp:
            for case, should_pass in (("good", True), ("bad", False)):
                proj = Path(tmp) / case
                shutil.copytree(FIXTURES / "js" / case, proj)
                (proj / "scripts").mkdir()
                shutil.copy(LINT / "check_js_docs.py", proj / "scripts" / "check_js_docs.py")
                res = _run(gate, proj)
                self.assertEqual(res.returncode == 0, should_pass, f"{case}:\n{res.stdout}{res.stderr}")
                if should_pass:
                    self.assertEqual(res.stdout, "js docs: no findings (2 files)\n")
                    continue
                for finding in ("src/geo.ts:1: the file must start with a header comment",
                                "src/geo.ts:3: type `Point` has no `/** */` doc comment",
                                "src/geo.ts:8: function `area` has no `/** */` doc comment",
                                "src/geo.ts:17: function `perimeter` has no `@param heightM` line",
                                "src/geo.ts:21: function `distance` has no `/** */` doc comment",
                                "src/geo.ts:25: method `Track.add` has no `/** */` doc comment",
                                "src/geo.ts:27: method `Track.length` has no `/** */` doc comment"):
                    self.assertIn(finding, res.stdout)
                self.assertIn("7 finding(s)", res.stdout)


# A stand-in for Doxygen. It reads the configuration from standard input, as the real program
# does when its argument is `-`, and writes the warnings named in FAKE_DOXYGEN_WARNINGS to the
# log file the configuration names. FAKE_DOXYGEN_STATUS sets its exit status.
FAKE_DOXYGEN = """#!/usr/bin/env python3
import os, re, sys
config = sys.stdin.read()
assert sys.argv[1:] == ["-"], sys.argv
log = re.search(r'WARN_LOGFILE\\s*=\\s*"([^"]+)"', config).group(1)
inputs = re.search(r'INPUT\\s*=\\s*(.*)', config).group(1)
with open(os.environ["FAKE_DOXYGEN_SEEN"], "w") as seen:
    seen.write(inputs)
with open(log, "w") as out:
    for line in os.environ.get("FAKE_DOXYGEN_WARNINGS", "").split("|"):
        if line:
            out.write(os.path.join(os.getcwd(), line) + "\\n")
sys.exit(int(os.environ.get("FAKE_DOXYGEN_STATUS", "0")))
"""


class TestCppGate(unittest.TestCase):
    """`check_cpp_docs.py`: what it hands to Doxygen, and what it makes of the answer."""

    GATE = "python3 scripts/check_cpp_docs.py ."

    def _project(self, tmp: str, case: str) -> Path:
        proj = Path(tmp) / case
        shutil.copytree(FIXTURES / "cpp" / case, proj)
        (proj / "scripts").mkdir()
        shutil.copy(LINT / "check_cpp_docs.py", proj / "scripts" / "check_cpp_docs.py")
        return proj

    def _env(self, tmp: str, with_doxygen: bool = True, **extra: str) -> dict[str, str]:
        """Build an environment whose PATH holds python3 and git, and the stand-in if asked."""
        tools = Path(tmp) / ("tools-with" if with_doxygen else "tools-without")
        if not tools.exists():
            tools.mkdir()
            for name in ("python3", "git"):
                (tools / name).symlink_to(shutil.which(name))
            if with_doxygen:
                (tools / "doxygen").write_text(FAKE_DOXYGEN)
                (tools / "doxygen").chmod(0o755)
        return {**os.environ, "PATH": str(tools), "FAKE_DOXYGEN_SEEN": str(Path(tmp) / "seen.txt"), **extra}

    def _gate(self, proj: Path, env: dict[str, str]) -> subprocess.CompletedProcess:
        return subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True, env=env)

    def test_gate_command_is_the_guides(self) -> None:
        self.assertEqual(gate_commands("C++"), [self.GATE])

    def test_clean_project_passes_and_doxygen_gets_only_the_projects_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = self._project(tmp, "good")
            (proj / "third_party").mkdir()
            (proj / "third_party" / "lib.hpp").write_text("int undocumented();\n")
            (proj / ".cpp-docs-ignore").write_text("# not ours\nthird_party/\n")
            (proj / "notes.txt").write_text("not C++\n")
            res = self._gate(proj, self._env(tmp))
            self.assertEqual((res.returncode, res.stdout), (0, "cpp docs: no findings (2 files)\n"), res.stderr)
            self.assertEqual((Path(tmp) / "seen.txt").read_text(), '"src/geo.cpp" "src/geo.hpp"')
            self.assertEqual(sorted(p.name for p in proj.iterdir()),
                             [".cpp-docs-ignore", "notes.txt", "scripts", "src", "third_party"],
                             "Doxygen's output must not be left in the project")

    def test_findings_are_doxygens_warnings_and_files_without_a_file_comment(self) -> None:
        warnings = ("src/geo.hpp:11: warning: Member area(double width_m, double height_m) (function) "
                    "of namespace geo is not documented.|"
                    "src/geo.hpp:18: warning: The following parameter of geo::perimeter(double width_m, "
                    "double height_m) is not documented:")
        with tempfile.TemporaryDirectory() as tmp:
            proj = self._project(tmp, "bad")
            res = self._gate(proj, self._env(tmp, FAKE_DOXYGEN_WARNINGS=warnings))
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            lines = res.stdout.splitlines()
            self.assertEqual(lines[0], "src/nofile.hpp:1: no `@file` doc comment; Doxygen checks nothing in a "
                                       "file without one")
            self.assertEqual(lines[1:3], warnings.split("|"), "paths must be relative to the project")
            self.assertIn("3 finding(s)", res.stdout)

    def test_a_gate_that_could_not_run_does_not_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = self._project(tmp, "good")
            missing = self._gate(proj, self._env(tmp, with_doxygen=False))
            self.assertEqual(missing.returncode, 2)
            self.assertIn("Doxygen is not installed or not on the PATH, so 2 files could not be checked",
                          missing.stdout)
            self.assertIn("https://www.doxygen.nl/download.html", missing.stdout)
            failed = self._gate(proj, self._env(tmp, FAKE_DOXYGEN_STATUS="3"))
            self.assertEqual(failed.returncode, 2)
            self.assertIn("doxygen failed", failed.stderr)
            # With no C++ file there is nothing to run Doxygen for, installed or not.
            shutil.rmtree(proj / "src")
            empty = self._gate(proj, self._env(tmp, with_doxygen=False))
            self.assertEqual((empty.returncode, empty.stdout), (0, "cpp docs: no files to check\n"))

    def test_installer_owned_files_are_left_out(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            proj = self._project(tmp, "good")
            (proj / "src" / "shipped.h").write_text("int undocumented();\n")
            (proj / ".dexiotites.json").write_text('{"files": {"src/shipped.h": "0"}}')
            res = self._gate(proj, self._env(tmp))
            self.assertEqual(res.stdout, "cpp docs: no findings (2 files)\n", res.stderr)

    @unittest.skipUnless(shutil.which("doxygen"), "doxygen not available")
    def test_with_the_real_doxygen(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            good = subprocess.run(self.GATE, cwd=self._project(tmp, "good"), shell=True, capture_output=True, text=True)
            self.assertEqual((good.returncode, good.stdout), (0, "cpp docs: no findings (2 files)\n"), good.stderr)
            bad = subprocess.run(self.GATE, cwd=self._project(tmp, "bad"), shell=True, capture_output=True, text=True)
            self.assertEqual(bad.returncode, 1, bad.stdout + bad.stderr)
            self.assertIn("src/nofile.hpp:1: no `@file` doc comment", bad.stdout)
            self.assertRegex(bad.stdout, r"src/geo\.hpp:\d+: warning: .*area.* is not documented")
            self.assertRegex(bad.stdout, r"src/geo\.hpp:\d+: warning: .*perimeter")
            self.assertRegex(bad.stdout, r"src/geo\.hpp:\d+: warning: .*x_m.* is not documented")


if __name__ == "__main__":
    unittest.main()
