"""End-to-end tests for install.py, the project installer.

Every test builds a throwaway dexiotites source and one or more throwaway projects, then runs
the installer as a subprocess exactly as a user would. The source is this checkout's shipped
files committed to a fresh git repository, so a later commit there stands in for "dexiotites
was updated".

The properties checked are the installer's safety rules:
- Nothing is written when any change is unsafe.
- A second run changes nothing.
- Content the project owns is never replaced without `--force`.
- The commit holds the installer's changes and none of the user's uncommitted work.
- What it installs works: the installed checker runs.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import ntpath
import os
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
GIT_ID = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
CARGO = '[package]\nname = "demo"\nversion = "0.1.0"\nedition = "2021"\n\n[dependencies]\n'
MARK = "<!-- dexiotites:begin"
# The installer commits with whatever identity git has; give it one so the tests run anywhere.
COMMIT_ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
              "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}


# The skills a project gets without `--with-jim`, sorted. A new skill in `skills/` is added here
# by hand, so that a skill never becomes installed-everywhere without a test noticing.
def _installer():
    """Load install.py of this checkout as a module, for the text it writes into files."""
    spec = importlib.util.spec_from_file_location("install_for_tests", REPO_ROOT / "install.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["install_for_tests"] = module
    spec.loader.exec_module(module)
    return module


INSTALLER = _installer()


def as_installed(rel: str, source_file: Path) -> bytes:
    """Return a dexiotites file's bytes as the installer writes them at `rel`: with its header."""
    return INSTALLER.stamp(rel, source_file.read_bytes())


def imports(*lines: str, begin: str = "") -> str:
    """Return the marked region the installer keeps at the top of a harness's rules file."""
    return "\n".join([begin or INSTALLER.IMPORTS_BEGIN, *lines, INSTALLER.IMPORTS_END]) + "\n"



PORTABLE_SKILLS = ["annotate-code", "dex-baseline-findings", "dex-code-review", "dex-cold-read", "dex-dataviz", "dex-distill-learnings", "dex-new-issue", "distill-spec",
                   "fix-escaped-defect", "write-retrospective"]


def git(cwd: Path, *args: str) -> str:
    """Run a git command in a folder and return its output; raises CalledProcessError on failure."""
    return subprocess.run(["git", *GIT_ID, "-C", str(cwd), *args], check=True,
                          capture_output=True, text=True).stdout


def snapshot(root: Path) -> dict[str, tuple]:
    """Capture the state of every file in a folder, leaving out git's own data.

    Returns:
        A mapping of relative path to the file's bytes and executable bit, or to its target
        if it is a symlink. Two snapshots are equal exactly when nothing changed.
    """
    snap = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root).as_posix()
        if rel.startswith(".git/") or rel == ".git":
            continue
        if path.is_symlink():
            snap[rel] = ("link", os.readlink(path))
        elif path.is_file():
            snap[rel] = (path.read_bytes(), os.access(path, os.X_OK))
    return snap


def link_text(link: Path) -> str:
    """Return a symlink's target with `/` separators, whichever ones the platform puts on disk."""
    return os.readlink(link).replace(os.sep, "/")


class InstallTestCase(unittest.TestCase):
    """Shared fixtures: a temporary source repository and helpers to build and install projects."""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="dex-install-test-")).resolve()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.source = self.tmp / "dexiotites"
        self.source.mkdir()
        for name in ("instructions", "skills"):
            shutil.copytree(REPO_ROOT / name, self.source / name,
                            ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy2(REPO_ROOT / "install.py", self.source / "install.py")
        # Files a real checkout has but a project must never be affected by.
        (self.source / "tests" / "fixtures").mkdir(parents=True)
        (self.source / "tests" / "fixtures" / "Bad.kt").write_text("class Bad\n")
        (self.source / "tests" / "test_x.py").write_text("x = 1\n")
        git(self.source, "init", "-q", "-b", "main")
        self.commit_source("v1")

    def commit_source(self, message: str) -> None:
        git(self.source, "add", "-A")
        git(self.source, "commit", "-q", "-m", message)

    def project(self, name: str = "proj", files: dict[str, str] | None = None) -> Path:
        """Create a git project with one commit holding the given files.

        Args:
            name: Folder name under the test's temporary folder.
            files: Relative path to contents. Defaults to a one-file Rust crate.
        """
        root = self.tmp / name
        root.mkdir()
        files = {"Cargo.toml": CARGO, "src/main.rs": "fn main() {}\n"} if files is None else files
        for rel, text in files.items():
            (root / rel).parent.mkdir(parents=True, exist_ok=True)
            (root / rel).write_text(text)
        git(root, "init", "-q", "-b", "main")
        git(root, "add", "-A")
        git(root, "commit", "-q", "--allow-empty", "-m", "init")
        return root

    def install(self, *args: object, cwd: Path | None = None) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(self.source / "install.py"), *map(str, args)],
                              cwd=cwd or self.tmp, capture_output=True, text=True, env=COMMIT_ENV)

    def source_hash(self) -> str:
        """First six characters of the source's current commit, as the commit message shows it."""
        return git(self.source, "rev-parse", "HEAD")[:6]

    def agent_part(self, guide: str) -> str:
        """Return a master guide up to its sections for the human reader, which are not installed."""
        text = (self.source / "instructions" / guide).read_text()
        text = re.sub(r"<!-- dexiotites:with [^>]*-->\n.*?<!-- dexiotites:end-with -->\n\n?", "", text, flags=re.S)
        text = text.split("<!-- dexiotites:repo-only -->", 1)[0]
        # As installed, the guide opens with the managed-file header.
        return INSTALLER.stamp(f"docs/{guide}", text.encode()).decode()

    def edit_source(self, rel: str, old: str, new: str) -> None:
        path = self.source / rel
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))


class TestFreshInstall(InstallTestCase):
    def test_layout_manifest_and_working_checker(self) -> None:
        proj = self.project(files={"Cargo.toml": CARGO, "src/main.rs": "fn main() {}\n",
                                   "scripts/run.lua": "print(1)\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

        guide = (proj / "docs/COMMENTING.md").read_text()
        master = (self.source / "instructions/COMMENTING.md").read_text()
        numbered = r"^## \d+\. .*$"
        self.assertEqual(re.findall(numbered, guide, re.M), re.findall(numbered, master, re.M))
        for rel in ("docs/COMMENTING.md", "docs/SOFTWARE-ENGINEERING.md"):
            text = (proj / rel).read_text()
            self.assertEqual(re.findall(r"dexiotites:[\w-]+", text), ["dexiotites:managed"])
            self.assertNotIn("for the human reader", text)
            self.assertIn(f"/blob/main/instructions/{Path(rel).name}\n", text)
        checker = proj / ".agents/skills/annotate-code/scripts/comment_diff_check.py"
        self.assertTrue(os.access(checker, os.X_OK), "checker lost its executable bit")
        self.assertEqual(link_text(proj / ".claude/skills/annotate-code"),
                         "../../.agents/skills/annotate-code")
        self.assertTrue((proj / ".claude/skills/annotate-code/SKILL.md").is_file())
        self.assertEqual((proj / "CLAUDE.md").read_text(), imports("@AGENTS.md"))
        agents = (proj / "AGENTS.md").read_text()
        self.assertEqual(agents.count(MARK), 1)
        self.assertRegex(agents, r"<!-- dexiotites:end -->\n\n## Project Rules\n\n<!-- [^>]*-->\n\Z")
        self.assertEqual((proj / ".luarc.json").read_bytes(),
                         as_installed(".luarc.json", self.source / "instructions/lint/luarc-docs.json"))
        self.assertEqual((proj / "scripts/check_lua_docs.py").read_bytes(),
                         as_installed("scripts/check_lua_docs.py", self.source / "instructions/lint/check_lua_docs.py"))
        self.assertFalse((proj / "ruff.toml").exists(), "no Python here: must not install ruff.toml")
        self.assertFalse((proj / "config").exists(), "no Kotlin here: must not install detekt config")

        manifest = json.loads((proj / ".dexiotites.json").read_text())
        self.assertEqual(manifest["skills"], PORTABLE_SKILLS)
        self.assertEqual(manifest["languages"], ["Rust", "Lua"])
        self.assertNotIn("skills_excluded", manifest)
        for rel, digest in manifest["files"].items():
            self.assertEqual(hashlib.sha256((proj / rel).read_bytes()).hexdigest(), digest, rel)
        self.assertEqual(manifest["commit"], git(self.source, "rev-parse", "HEAD").strip())

        cargo = (proj / "Cargo.toml").read_text()
        self.assertTrue(cargo.startswith(CARGO), "original Cargo.toml content must be kept intact")
        self.assertIn('[lints.rust]\nmissing_docs = "warn"', cargo)
        if sys.version_info >= (3, 11):
            import tomllib
            self.assertIn("clippy", tomllib.loads(cargo)["lints"])

        # Every project path the installed instructions tell agents to use must exist.
        block = agents[agents.index(MARK):]
        skill = (proj / ".agents/skills/annotate-code/SKILL.md").read_text().split("## Embedded")[0]
        for text in (block, skill):
            for rel in re.findall(r"`((?:docs|\.agents|\.claude)/[A-Za-z0-9_./-]+)`", text):
                self.assertTrue((proj / rel).exists(), f"installed instructions name `{rel}`, not installed")
        self.assertIn("`docs/COMMENTING.md`", block)

        # The installed checker must run from the project: comment-only edit passes, code edit fails.
        self.assertEqual(git(proj, "status", "--porcelain"), "", "the install must be committed")
        (proj / "src/main.rs").write_text("// entry point\nfn main() {}\n")
        ok = subprocess.run([sys.executable, str(checker), "--strict", "src/main.rs"],
                            cwd=proj, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        (proj / "src/main.rs").write_text("fn main() { let _x = 1; }\n")
        bad = subprocess.run([sys.executable, str(checker), "--strict", "src/main.rs"],
                             cwd=proj, capture_output=True, text=True)
        self.assertNotEqual(bad.returncode, 0)

    def test_second_run_changes_nothing(self) -> None:
        # A Rust-only project: the installed checker (.py) must not turn it into a "Python project".
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 0)
        self.assertIn("already up to date", res.stdout)
        self.assertEqual(snapshot(proj), before)
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_check_reports_pending_and_writes_nothing(self) -> None:
        proj = self.project()
        before = snapshot(proj)
        res = self.install(proj, "--check")
        self.assertEqual(res.returncode, 1)
        self.assertEqual(snapshot(proj), before)

    def test_default_project_is_current_directory(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(cwd=proj).returncode, 0)
        self.assertTrue((proj / "docs/COMMENTING.md").is_file())

    def test_several_projects_and_worst_exit_code(self) -> None:
        good = self.project("good")
        bad = self.project("bad", {"docs/COMMENTING.md": "our own, unrelated guide\n"})
        res = self.install(good, bad)
        self.assertEqual(res.returncode, 1)
        self.assertTrue((good / ".dexiotites.json").is_file())
        self.assertFalse((bad / ".dexiotites.json").exists())

    def test_non_git_folder_warns_but_installs(self) -> None:
        plain = self.tmp / "plain"
        plain.mkdir()
        (plain / "tool.py").write_text('"""Tool."""\n')
        res = self.install(plain)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("not the root of a git repository", res.stdout)
        self.assertTrue((plain / "ruff.toml").is_file())

    def test_refuses_to_install_into_the_source(self) -> None:
        before = snapshot(self.source)
        res = self.install(self.source)
        self.assertEqual(res.returncode, 2)
        self.assertEqual(snapshot(self.source), before)

    def test_unknown_skill_is_an_error(self) -> None:
        proj = self.project()
        for option in ("--skill", "--no-skill"):
            res = self.install(proj, option, "no-such-skill")
            self.assertEqual(res.returncode, 2, option)
            self.assertIn("no such skill: no-such-skill", res.stdout + res.stderr)
        self.assertFalse((proj / "docs").exists())


class TestEngineeringGuides(InstallTestCase):
    """The engineering guides: one for every project, two more with `--with-agentic`."""

    GATE = "python3 scripts/check_portable_paths.py ."
    MD_GATE = "python3 scripts/check_markdown_width.py ."
    OPT_IN = ("docs/AGENTIC-ENGINEERING.md", "docs/AGENT-HARNESSES.md")

    def block(self, proj: Path) -> str:
        """Return the text between the dexiotites markers in the project's AGENTS.md."""
        text = (proj / "AGENTS.md").read_text()
        return text.split("<!-- dexiotites:begin", 1)[1].split("<!-- dexiotites:end -->", 1)[0]

    def test_universal_guide_section_and_gate_in_every_project(self) -> None:
        proj = self.project()
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((proj / "docs/SOFTWARE-ENGINEERING.md").read_text().startswith(
            self.agent_part("SOFTWARE-ENGINEERING.md")))
        for rel in self.OPT_IN:
            self.assertFalse((proj / rel).exists(), f"{rel} needs --with-agentic")
        block = self.block(proj)
        self.assertLess(block.index("## Code Comments"), block.index("## Engineering Practice"))
        self.assertNotIn("## Agent-Run Engineering", block)
        self.assertIn(f"`{self.GATE}`", block)
        # Every file a section names is installed, and the installed project passes the gate.
        for doc in set(re.findall(r"`(docs/[A-Z-]+\.md)`", block)):
            self.assertTrue((proj / doc).is_file(), f"AGENTS.md names {doc}, which is not installed")
        for command in (self.GATE, self.MD_GATE):
            self.assertIn(f"`{command}`", " ".join(block.split()))
            gate = subprocess.run(command, cwd=proj, shell=True, capture_output=True, text=True)
            self.assertEqual(gate.returncode, 0, f"{command}:\n{gate.stdout}{gate.stderr}")
        committed = git(proj, "show", "--name-only", "--format=", "HEAD").split()
        for rel in ("docs/SOFTWARE-ENGINEERING.md", "scripts/check_portable_paths.py",
                    "scripts/check_markdown_width.py", "AGENTS.md"):
            self.assertIn(rel, committed)

    def test_gate_reports_a_home_directory_path_in_the_project(self) -> None:
        proj = self.project(files={"lib.rs": "//! Crate.\n", "run.sh": "cd /home/dana/work\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        gate = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertEqual(gate.returncode, 1, gate.stdout + gate.stderr)
        self.assertIn("run.sh:1: home-directory path `/home/dana`", gate.stdout)

    def test_with_agentic_adds_both_guides_and_is_remembered(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        res = self.install(proj, "--with-agentic")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for rel in self.OPT_IN:
            self.assertTrue((proj / rel).read_text().startswith(self.agent_part(Path(rel).name)), rel)
        block = self.block(proj)
        self.assertLess(block.index("## Engineering Practice"), block.index("## Agent-Run Engineering"))
        for doc in set(re.findall(r"`(docs/[A-Z-]+\.md)`", block)):
            self.assertTrue((proj / doc).is_file(), f"AGENTS.md names {doc}, which is not installed")
        self.assertTrue(json.loads((proj / ".dexiotites.json").read_text())["with_agentic"])
        for command in (self.GATE, self.MD_GATE):
            gate = subprocess.run(command, cwd=proj, shell=True, capture_output=True, text=True)
            self.assertEqual(gate.returncode, 0, f"{command}:\n{gate.stdout}{gate.stderr}")
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)      # remembered without the flag
        self.assertEqual(snapshot(proj), before)
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_install_from_before_the_guides_gains_them_on_update(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        # Put the project back to what an older installer left: the commenting section alone.
        text = (proj / "AGENTS.md").read_text()
        start = text.index("\n## Engineering Practice")
        (proj / "AGENTS.md").write_text(text[:start].rstrip("\n") + "\n<!-- dexiotites:end -->\n")
        (proj / "docs/SOFTWARE-ENGINEERING.md").unlink()
        (proj / "scripts/check_portable_paths.py").unlink()
        manifest = json.loads((proj / ".dexiotites.json").read_text())
        for rel in ("docs/SOFTWARE-ENGINEERING.md", "scripts/check_portable_paths.py"):
            del manifest["files"][rel]
        (proj / ".dexiotites.json").write_text(json.dumps(manifest, indent=2) + "\n")
        git(proj, "add", "-A")
        git(proj, "commit", "-qm", "an install from before the engineering guides")
        self.assertEqual(self.install(proj, "--check").returncode, 1)
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("## Engineering Practice", self.block(proj))
        self.assertTrue((proj / "docs/SOFTWARE-ENGINEERING.md").is_file())
        self.assertTrue((proj / "scripts/check_portable_paths.py").is_file())

    def test_projects_own_guide_of_the_same_name_is_a_conflict(self) -> None:
        own = "# Our engineering notes\n"
        proj = self.project(files={"lib.rs": "//! Crate.\n", "docs/SOFTWARE-ENGINEERING.md": own})
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("docs/SOFTWARE-ENGINEERING.md", res.stdout)
        self.assertEqual(snapshot(proj), before, "a conflict must mean nothing is written")
        self.assertEqual(self.install(proj, "--force").returncode, 0)
        self.assertNotEqual((proj / "docs/SOFTWARE-ENGINEERING.md").read_text(), own)

    def test_no_lint_removes_the_gate_script_and_keeps_the_guide(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(self.install(proj, "--no-lint").returncode, 0)
        self.assertFalse((proj / "scripts").exists())
        self.assertTrue((proj / "docs/SOFTWARE-ENGINEERING.md").is_file())

    def test_users_edits_outside_the_block_survive_a_section_update(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        path = proj / "AGENTS.md"
        path.write_text("# Our project\n\n" + path.read_text() + "\n## Our own rules\n- Be kind.\n")
        git(proj, "commit", "-qam", "our own text around the block")
        self.edit_source("instructions/AGENTS-engineering-section.md", "- **Gate:**", "- **Finish gate:**")
        self.commit_source("v2")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        text = path.read_text()
        self.assertTrue(text.startswith("# Our project\n"))
        self.assertTrue(text.endswith("## Our own rules\n- Be kind.\n"))
        self.assertIn("- **Finish gate:**", self.block(proj))


class TestSkills(InstallTestCase):
    """Which skills a project gets: all of `skills/`, less personal ones and left-out ones."""

    PORTABLE = PORTABLE_SKILLS
    PERSONAL = ["prompt-guide-update", "prompt-lint", "sync-skills-repo"]

    def installed(self, proj: Path) -> list[str]:
        return sorted(p.name for p in (proj / ".agents/skills").iterdir())

    def linked(self, proj: Path) -> list[str]:
        return sorted(p.name for p in (proj / ".claude/skills").iterdir())

    def test_every_skill_but_the_personal_ones_by_default(self) -> None:
        proj = self.project()
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.installed(proj), self.PORTABLE)
        self.assertEqual(self.linked(proj), self.PORTABLE)
        self.assertIn("note      .agents/skills/distill-spec/  (may not work outside Claude", res.stdout)
        self.assertNotIn(".agents/skills/annotate-code/  (may not work", res.stdout)
        self.assertNotIn(".agents/skills/write-retrospective/  (may not work", res.stdout)
        # The note comes with installs and updates only, not with every run.
        self.assertNotIn("may not work outside Claude", self.install(proj).stdout)
        res = self.install(proj, "--skill", "prompt-lint")
        self.assertEqual(res.returncode, 2)
        self.assertIn("installed only with --with-jim", res.stdout + res.stderr)

    def test_with_jim_adds_the_personal_skills(self) -> None:
        proj = self.project()
        res = self.install(proj, "--with-jim")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.installed(proj), sorted(self.PORTABLE + self.PERSONAL))
        self.assertEqual(self.linked(proj), sorted(self.PORTABLE + self.PERSONAL))
        for skill in ("distill-spec", *self.PERSONAL):
            self.assertIn(f".agents/skills/{skill}/  (may not work outside Claude", res.stdout)
        # The scripts in a skill keep their executable bit.
        script = proj / ".agents/skills/sync-skills-repo/scripts/sync_classify.py"
        self.assertTrue(os.access(script, os.X_OK))
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)      # remembered without the flag
        self.assertEqual(snapshot(proj), before)

    def test_left_out_skill_is_removed_remembered_and_restorable(self) -> None:
        proj = self.project(files={"lib.rs": "//! Crate.\n", ".claude/skills/mine/SKILL.md": "mine\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        res = self.install(proj, "--no-skill", "distill-spec")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        kept = [s for s in PORTABLE_SKILLS if s != "distill-spec"]
        self.assertEqual(self.installed(proj), kept)
        self.assertEqual(self.linked(proj), sorted([*kept, "mine"]), "the project's own skill must stay")
        manifest = json.loads((proj / ".dexiotites.json").read_text())
        self.assertEqual((manifest["skills"], manifest["skills_excluded"]), (kept, ["distill-spec"]))
        self.assertEqual(git(proj, "status", "--porcelain"), "", "the removal must be committed")
        self.assertNotIn(".claude/skills/distill-spec", git(proj, "ls-files"))

        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)      # a bare rerun keeps it out
        self.assertEqual(snapshot(proj), before)
        self.assertEqual(self.install(proj, "--with-jim").returncode, 0)
        self.assertNotIn("distill-spec", self.installed(proj))  # and so does --with-jim
        self.assertEqual(self.install(proj, "--skill", "distill-spec").returncode, 0)
        self.assertIn("distill-spec", self.installed(proj))
        self.assertNotIn("skills_excluded", json.loads((proj / ".dexiotites.json").read_text()))

    def test_core_skill_cannot_be_left_out(self) -> None:
        proj = self.project()
        res = self.install(proj, "--no-skill", "annotate-code")
        self.assertEqual(res.returncode, 2)
        self.assertIn("cannot be left out", res.stdout + res.stderr)
        self.assertFalse((proj / "docs").exists())

    def test_new_skill_in_the_source_reaches_installed_projects(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        (self.source / "skills/new-thing").mkdir()
        (self.source / "skills/new-thing/SKILL.md").write_text("---\nname: new-thing\n---\n")
        self.commit_source("add a skill")
        self.assertEqual(self.install(proj, "--check").returncode, 1)
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("new-thing", self.installed(proj))
        # A skill with no SKILL_RULES entry is not presented as portable.
        self.assertIn(".agents/skills/new-thing/  (may not work outside Claude", res.stdout)

        shutil.rmtree(self.source / "skills/new-thing")
        self.commit_source("drop it")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("new-thing", self.installed(proj))
        self.assertFalse((proj / ".claude/skills/new-thing").is_symlink())

    def test_old_manifest_with_a_skill_list_gets_every_skill(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        path = proj / ".dexiotites.json"
        manifest = json.loads(path.read_text())
        manifest["skills"] = ["annotate-code"]
        path.write_text(json.dumps(manifest, indent=2) + "\n")
        shutil.rmtree(proj / ".agents/skills/distill-spec")
        (proj / ".claude/skills/distill-spec").unlink()
        git(proj, "commit", "-qam", "an install from before every skill was installed")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.installed(proj), self.PORTABLE)
        self.assertEqual(json.loads(path.read_text())["skills"], self.PORTABLE)


class TestAgentsAndClaudeFiles(InstallTestCase):
    def body(self) -> str:
        text = (self.source / "instructions/AGENTS-commenting-section.md").read_text()
        return text.split("\n", 1)[1]

    def test_existing_agents_content_is_kept_and_block_appended(self) -> None:
        proj = self.project(files={"AGENTS.md": "# Rules\n\n## 1. Build\nUse make.\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertTrue(agents.startswith("# Rules\n\n## 1. Build\nUse make.\n\n" + MARK))

    def test_numbered_legacy_section_is_adopted_and_keeps_its_heading(self) -> None:
        # A hand-made install from the previous dexiotites version, renumbered by the project.
        legacy = ("# Rules\n\n## 5. Build\nUse make.\n\n"
                  "## 6. Code Comments (Purpose-First Documentation)\n" + self.body() +
                  "\n## 7. Release\nTag it.\n")
        proj = self.project(files={"AGENTS.md": legacy})
        self.edit_source("instructions/AGENTS-commenting-section.md",
                         "**Keep comments true:**", "**Keep every comment true:**")
        self.commit_source("v2: reword a rule")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        agents = (proj / "AGENTS.md").read_text()
        self.assertIn("-->\n## 6. Code Comments (Purpose-First Documentation)\n", agents)
        self.assertIn("**Keep every comment true:**", agents)
        self.assertNotIn("**Keep comments true:**", agents)
        self.assertTrue(agents.startswith("# Rules\n\n## 5. Build\nUse make.\n\n" + MARK))
        self.assertTrue(agents.endswith("<!-- dexiotites:end -->\n\n## 7. Release\nTag it.\n"))
        # Later updates rewrite only the block and still keep the project's heading.
        self.edit_source("instructions/AGENTS-commenting-section.md",
                         "**Keep every comment true:**", "**Comments stay true:**")
        self.commit_source("v3")
        self.assertEqual(self.install(proj).returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertIn("-->\n## 6. Code Comments (Purpose-First Documentation)\n", agents)
        self.assertIn("**Comments stay true:**", agents)
        self.assertEqual(agents.count("Code Comments (Purpose-First"), 1)

    def test_customized_legacy_section_blocks_the_whole_run_until_forced(self) -> None:
        legacy = "## Code Comments (Purpose-First Documentation)\n" + self.body() + "- Our own extra rule.\n"
        proj = self.project(files={"AGENTS.md": legacy})
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1)
        self.assertIn("NOTHING WRITTEN", res.stdout)
        self.assertEqual(snapshot(proj), before, "a conflict must leave the project untouched")
        self.assertEqual(self.install(proj, "--force").returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertNotIn("Our own extra rule", agents)
        self.assertEqual(agents.count(MARK), 1)

    def test_malformed_markers_are_an_error(self) -> None:
        proj = self.project(files={"AGENTS.md": MARK + " -->\n## Code Comments\nno end marker\n"})
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 2)
        self.assertEqual(snapshot(proj), before)

    def test_claude_md_variants(self) -> None:
        with_import = self.project("a", {"CLAUDE.md": "@AGENTS.md\n\nNotes.\n"})
        without = self.project("b", {"CLAUDE.md": "Notes.\n"})
        linked = self.project("c", {"AGENTS.md": "# Rules\n"})
        (linked / "CLAUDE.md").symlink_to("AGENTS.md")
        reverse = self.project("d", {"CLAUDE.md": "# Rules\n"})
        (reverse / "AGENTS.md").symlink_to("CLAUDE.md")
        for proj in (with_import, without, linked, reverse):
            res = self.install(proj)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        # A bare import line from an earlier version is moved into the region, not repeated.
        self.assertEqual((with_import / "CLAUDE.md").read_text(), imports("@AGENTS.md") + "\nNotes.\n")
        self.assertEqual((without / "CLAUDE.md").read_text(), imports("@AGENTS.md") + "\nNotes.\n")
        self.assertTrue((linked / "CLAUDE.md").is_symlink())
        self.assertIn(MARK, (linked / "AGENTS.md").read_text())
        self.assertNotIn("@AGENTS.md", (linked / "AGENTS.md").read_text(), "wrote through the symlink")
        # AGENTS.md -> CLAUDE.md: the block lands in the real file, with no self-import line.
        self.assertTrue((reverse / "AGENTS.md").is_symlink())
        text = (reverse / "CLAUDE.md").read_text()
        self.assertIn(MARK, text)
        self.assertNotIn("@AGENTS.md", text)

    def test_claude_skills_folder_variants(self) -> None:
        shared = self.project("shared")
        (shared / ".claude").mkdir()
        (shared / ".agents/skills").mkdir(parents=True)
        (shared / ".claude/skills").symlink_to(Path("../.agents/skills"))
        self.assertEqual(self.install(shared).returncode, 0)
        self.assertTrue((shared / ".claude/skills/annotate-code/SKILL.md").is_file())
        self.assertFalse((shared / ".agents/skills/annotate-code").is_symlink())

        blocked = self.project("blocked", {".claude/skills/annotate-code/SKILL.md": "stale copy\n"})
        res = self.install(blocked)
        self.assertEqual(res.returncode, 0)
        self.assertIn("Claude Code may load a stale copy", res.stdout)
        self.assertEqual((blocked / ".claude/skills/annotate-code/SKILL.md").read_text(), "stale copy\n")

        wrong = self.project("wrong")
        (wrong / ".claude/skills").mkdir(parents=True)
        (wrong / ".claude/skills/annotate-code").symlink_to("/nonexistent")
        self.assertEqual(self.install(wrong).returncode, 0)
        self.assertEqual(link_text(wrong / ".claude/skills/annotate-code"),
                         "../../.agents/skills/annotate-code")


class TestUpdatesAndConflicts(InstallTestCase):
    def test_update_follows_the_source_and_removes_dropped_files(self) -> None:
        extra = self.source / "skills/annotate-code/reference/notes.md"
        extra.parent.mkdir()
        extra.write_text("notes\n")
        self.commit_source("v1 with an extra file")
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertTrue((proj / ".agents/skills/annotate-code/reference/notes.md").is_file())

        extra.unlink()
        self.edit_source("instructions/COMMENTING.md", "## 1.", "## 1. (revised)")
        self.commit_source("v2")
        self.assertEqual(self.install(proj, "--check").returncode, 1)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertIn("## 1. (revised)", (proj / "docs/COMMENTING.md").read_text())
        self.assertFalse((proj / ".agents/skills/annotate-code/reference").exists())
        manifest = json.loads((proj / ".dexiotites.json").read_text())
        self.assertEqual(manifest["commit"], git(self.source, "rev-parse", "HEAD").strip())
        self.assertNotIn(".agents/skills/annotate-code/reference/notes.md", manifest["files"])
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_unrelated_source_commit_leaves_the_project_untouched(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        before = snapshot(proj)
        (self.source / "README.md").write_text("docs only\n")
        self.commit_source("unrelated")
        self.assertEqual(self.install(proj, "--check").returncode, 0)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(snapshot(proj), before)

    def test_locally_edited_copy_blocks_the_update_until_forced(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        guide = proj / "docs/COMMENTING.md"
        guide.write_text(guide.read_text() + "\nLocal rule.\n")
        self.edit_source("skills/annotate-code/SKILL.md", "## Steps", "## Steps (v2)")
        self.commit_source("v2")
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1)
        self.assertIn("edited in this project", res.stdout)
        self.assertEqual(snapshot(proj), before, "the safe skill update must not be applied either")
        self.assertEqual(self.install(proj, "--check").returncode, 1)
        self.assertEqual(self.install(proj, "--force").returncode, 0)
        self.assertNotIn("Local rule.", guide.read_text())
        self.assertIn("## Steps (v2)", (proj / ".agents/skills/annotate-code/SKILL.md").read_text())
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_hand_made_install_of_an_older_version_is_updated_without_force(self) -> None:
        proj = self.project()
        (proj / "docs").mkdir()
        shutil.copy2(self.source / "instructions/COMMENTING.md", proj / "docs/COMMENTING.md")
        shutil.copytree(self.source / "skills/annotate-code", proj / ".agents/skills/annotate-code")
        self.edit_source("instructions/COMMENTING.md", "## 1.", "## 1. (revised)")
        self.edit_source("skills/annotate-code/SKILL.md", "## Steps", "## Steps (v2)")
        self.commit_source("v2")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("## 1. (revised)", (proj / "docs/COMMENTING.md").read_text())
        self.assertIn("## Steps (v2)", (proj / ".agents/skills/annotate-code/SKILL.md").read_text())

    def test_file_the_project_wrote_itself_is_a_conflict(self) -> None:
        proj = self.project(files={"docs/COMMENTING.md": "our own, unrelated guide\n"})
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1)
        self.assertIn("not a version dexiotites shipped", res.stdout)
        self.assertEqual(snapshot(proj), before)

    def test_a_conflict_is_followed_by_its_source_and_a_diff(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        script = proj / "scripts/check_portable_paths.py"
        script.write_text(script.read_text() + "# an edit made in this project\n")
        git(proj, "commit", "-qam", "edit")
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(snapshot(proj), before)
        out = res.stdout
        head = out.index("conflict  scripts/check_portable_paths.py  (edited in this project since it was installed)")
        report = out[head:].split("NOTHING WRITTEN")[0].splitlines()[1:]
        self.assertEqual(report[:3], [
            f"            source: {self.source / 'instructions/lint/check_portable_paths.py'}",
            "            --- scripts/check_portable_paths.py (in this project)",
            "            +++ scripts/check_portable_paths.py (what the installer would write)"])
        self.assertIn("            -# an edit made in this project", report)
        # This file is copied as it is, so nothing is said about a made version.
        self.assertNotIn("makes its version", out)

    def test_a_conflict_with_a_compiled_guide_is_diffed_against_the_compiled_text(self) -> None:
        own = "# Our engineering notes\n"
        proj = self.project(files={"lib.rs": "//! Crate.\n", "docs/SOFTWARE-ENGINEERING.md": own})
        res = self.install(proj)
        self.assertEqual(res.returncode, 1)
        out = res.stdout
        self.assertIn(f"            source: {self.source / 'instructions/SOFTWARE-ENGINEERING.md'}\n", out)
        self.assertIn("the installer makes its version from the source for this project", out)
        self.assertIn("            -# Our engineering notes\n", out)
        self.assertIn("            +# Engineering Practice for AI Coding Agents\n", out)
        # The repository's own part of the guide is not in what would be written.
        self.assertNotIn("+## References (for the human reader)", out)
        cut = "more line(s) of diff; rerun with --full-diff to see them"
        self.assertIn(cut, out)
        shown = [line for line in out.splitlines() if line.startswith(("            +", "            -", "            @"))]
        self.assertLessEqual(len(shown), 60)
        whole = self.install(proj, "--full-diff").stdout
        self.assertNotIn(cut, whole)
        self.assertIn("+## 12. ", whole)
        self.assertGreater(len(whole.splitlines()), len(out.splitlines()) + 100)

    def test_a_conflict_with_nothing_to_compare_names_the_source_only(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        (proj / "scripts/check_markdown_width.py").mkdir(parents=True)
        (proj / "docs").mkdir()
        (proj / "docs/WRITING.md").write_bytes(b"\xff\xfe not text")
        res = self.install(proj)
        self.assertEqual(res.returncode, 1)
        folder = res.stdout.split("conflict  scripts/check_markdown_width.py", 1)[1].splitlines()[1:3]
        self.assertEqual(folder[0], f"            source: {self.source / 'instructions/lint/check_markdown_width.py'}")
        self.assertFalse(folder[1].startswith("            ---"), folder)
        binary = res.stdout.split("conflict  docs/WRITING.md", 1)[1]
        self.assertIn("            no diff: one of the two files is not text\n", binary)

    def test_a_conflict_in_agents_md_names_the_sections_it_is_made_from(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n",
                                   "AGENTS.md": "# Rules\n\n## Code Comments\n\nOur own comment rules.\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        out = res.stdout
        self.assertIn("conflict  AGENTS.md  (has a Code Comments section that differs from every shipped version)", out)
        for section in ("AGENTS-commenting-section.md", "AGENTS-engineering-section.md"):
            self.assertIn(f"            source: {self.source / 'instructions' / section}\n", out)
        self.assertIn("the installer makes its version from the source for this project", out)
        self.assertIn("            -Our own comment rules.\n", out)

    def test_lost_executable_bit_is_repaired(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        checker = proj / ".agents/skills/annotate-code/scripts/comment_diff_check.py"
        checker.chmod(0o644)
        self.assertEqual(self.install(proj, "--check").returncode, 1)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertTrue(os.access(checker, os.X_OK))


class TestEveryInstalledFileSaysWhoOwnsIt(InstallTestCase):
    """Each installed path carries a header, a marked region, or is a link to files that do.

    The header is for a file the installer owns as a whole. The region is for a file it
    shares with the project.
    """

    OWN = {"README.md": "# P\n\nText.\n", "a.py": "x = 1\n", "src/main.rs": "fn main() {}\n", "A.kt": "class A\n",
           "t.lua": "print(1)\n", "g.cpp": "int f();\n", "web/b.ts": "let b = 1;\n", "Cargo.toml": CARGO,
           "CLAUDE.md": "Notes of the project.\n"}
    REGIONS = {"AGENTS.md": ("<!-- dexiotites:begin (", "<!-- dexiotites:end -->"),
               "README.md": ("<!-- dexiotites:readme-begin (", "<!-- dexiotites:readme-end -->"),
               "Cargo.toml": ("# dexiotites:begin doc lints (", "# dexiotites:end"),
               "CLAUDE.md": ("<!-- dexiotites:begin imports (", "<!-- dexiotites:end imports -->")}

    def test_with_every_option_on(self) -> None:
        proj = self.project(files=self.OWN)
        res = self.install(proj, "--with-jim", "--with-agentic", "--with-bug-lints")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        installed = sorted(set(git(proj, "ls-files").split()) - (set(self.OWN) - set(self.REGIONS)))
        kinds = {"header": 0, "region": 0, "link": 0}
        for rel in installed:
            path = proj / rel
            with self.subTest(path=rel):
                if path.is_symlink():
                    # A link cannot hold text. What it points to must be stamped.
                    self.assertIn("dexiotites:managed", (path / "SKILL.md").read_text())
                    kinds["link"] += 1
                    continue
                text = path.read_text()
                if rel in self.REGIONS:
                    begin, end = self.REGIONS[rel]
                    (opening,) = [line for line in text.splitlines() if line.startswith(begin)]
                    self.assertEqual(text.count(end + "\n"), 1)
                    self.assertLess(text.index(opening), text.index(end + "\n"))
                    self.assertRegex(opening, r"outside these markers", "the marker says where the project writes")
                    kinds["region"] += 1
                    continue
                if rel.endswith(".json"):
                    notice = json.loads(text)["dexiotites:managed"]
                else:
                    head = "\n".join(text.splitlines()[:14])
                    self.assertIn("dexiotites:managed. The dexiotites installer owns this file", head)
                    notice = " ".join(line.lstrip("# ") for line in text.split("dexiotites:managed.", 1)[1].splitlines()[:8])
                if rel != ".dexiotites.json":
                    self.assertIn("is reported as a conflict and stops the update", notice)
                    self.assertRegex(notice, r" To (add|change|leave|keep) ", "says what to do in place of an edit")
                kinds["header"] += 1
        self.assertGreater(kinds["header"], 25)
        self.assertEqual(kinds["region"], 4)
        self.assertGreater(kinds["link"], 5)
        # The project's own text in the four shared files is still there, outside the markers.
        self.assertTrue((proj / "CLAUDE.md").read_text().endswith("\nNotes of the project.\n"))
        self.assertTrue((proj / "README.md").read_text().startswith("# P\n\nText.\n"))
        self.assertTrue((proj / "Cargo.toml").read_text().startswith(CARGO))

    def test_a_header_goes_where_the_file_type_allows(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n", "t.lua": "print(1)\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        # Below the interpreter line, which must stay first for the script to run.
        script = (proj / ".agents/skills/annotate-code/scripts/comment_diff_check.py").read_text().splitlines()
        self.assertEqual(script[0], "#!/usr/bin/env python3")
        self.assertTrue(script[1].startswith("# dexiotites:managed. "))
        run = subprocess.run([str(proj / ".agents/skills/annotate-code/scripts/comment_diff_check.py"), "--help"],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        # Below the frontmatter, which a harness reads from the first line.
        skill = (proj / ".agents/skills/annotate-code/SKILL.md").read_text()
        self.assertTrue(skill.startswith("---\nname: "), skill[:40])
        self.assertIn("\n---\n\n<!-- dexiotites:managed. ", skill)
        # In JSON, as a key, and the tool that reads the file still reads it.
        settings = json.loads((proj / ".luarc.json").read_text())
        self.assertEqual(list(settings)[:2], ["$schema", "dexiotites:managed"])
        # A check script's header names its own ignore file, unbroken.
        self.assertIn("name them in its ignore file, .portable-paths-ignore.",
                      " ".join(line.lstrip("# ") for line in (proj / "scripts/check_portable_paths.py").read_text().splitlines()[:6]))
        # The header does not stop the installed checks from running.
        for script in ("check_portable_paths.py", "check_markdown_width.py", "check_prose_load.py"):
            run = subprocess.run([sys.executable, f"scripts/{script}", "."], cwd=proj, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, script + run.stdout + run.stderr)

    def test_stamp_and_unstamp(self) -> None:
        cases = {"scripts/check_x.py": b'"""Doc."""\nIGNORE_FILE = ".x-ignore"\n',
                 ".agents/skills/s/run.py": b"#!/usr/bin/env python3\nprint(1)\n",
                 "docs/GUIDE.md": b"# Guide\n\nText.\n",
                 ".agents/skills/s/SKILL.md": b"---\nname: s\n---\n\n# s\n\nText.\n",
                 "ruff.toml": b"[lint]\n", "config/detekt/detekt-comments.yml": b"a: 1\n"}
        for rel, data in cases.items():
            stamped = INSTALLER.stamp(rel, data)
            self.assertIn(b"dexiotites:managed. ", stamped, rel)
            self.assertEqual(INSTALLER.unstamp(stamped), data, rel)
            self.assertEqual(INSTALLER.unstamp(data), data, rel)
            self.assertLessEqual(max(len(line) for line in stamped.decode().splitlines()[:8]), 82, rel)
        # A kind of file with no answer to "how do I extend it", or no place for a comment,
        # is an error: a new kind cannot be installed without one.
        for rel in ("somewhere/else.py", "docs/picture.png", "scripts/check_x.sh"):
            with self.assertRaises(INSTALLER.InstallError, msg=rel):
                INSTALLER.stamp(rel, b"text\n")

    def test_a_stamped_file_is_still_known_when_the_manifest_is_lost(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        (proj / ".dexiotites.json").unlink()
        git(proj, "commit", "-qam", "lose the manifest")
        # dexiotites moves on, so the installed copy is an older version, with its header.
        self.edit_source("instructions/lint/check_portable_paths.py", "import fnmatch\n", "import fnmatch  # later\n")
        self.commit_source("a later version")
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("conflict", res.stdout)
        self.assertIn("import fnmatch  # later", (proj / "scripts/check_portable_paths.py").read_text())


class TestLinterConfigs(InstallTestCase):
    def test_cargo_with_its_own_lints_or_a_workspace_is_left_alone(self) -> None:
        own = CARGO + '\n[lints.clippy]\npedantic = "warn"\n'
        workspace = '[workspace]\nmembers = ["a"]\n'
        for name, text in (("own", own), ("ws", workspace)):
            proj = self.project(name, {"Cargo.toml": text})
            res = self.install(proj)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((proj / "Cargo.toml").read_text(), text)
            self.assertIn("by hand", res.stdout)

    def test_cargo_block_is_replaced_in_place_on_update(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        cargo = proj / "Cargo.toml"
        cargo.write_text(cargo.read_text() + '\n[profile.release]\nlto = true\n')
        self.edit_source("instructions/lint/rust-cargo-lints.toml",
                         'missing_panics_doc = "deny"', 'missing_panics_doc = "forbid"')
        self.commit_source("v2")
        self.assertEqual(self.install(proj).returncode, 0)
        text = cargo.read_text()
        self.assertEqual(text.count("[lints.rust]"), 1)
        self.assertIn('missing_panics_doc = "forbid"', text)
        self.assertTrue(text.startswith(CARGO))
        self.assertTrue(text.endswith('\n[profile.release]\nlto = true\n'))

    def test_python_and_kotlin_configs(self) -> None:
        proj = self.project(files={"app/main.py": '"""App."""\n', "android/A.kt": "class A\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((proj / "ruff.toml").read_bytes(),
                         as_installed("ruff.toml", self.source / "instructions/lint/ruff-docstrings.toml"))
        self.assertTrue((proj / "config/detekt/detekt-comments.yml").is_file())
        self.assertIn("Kotlin", res.stdout)

    def test_existing_linter_configs_are_never_touched(self) -> None:
        files = {"a.py": "x = 1\n", "b.lua": "print(1)\n",
                 "pkg/pyproject.toml": "[tool.ruff]\nline-length = 100\n",
                 ".luarc.json": '{"runtime.version": "Lua 5.4"}\n'}
        proj = self.project(files=files)
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((proj / "ruff.toml").exists())
        self.assertEqual((proj / ".luarc.json").read_text(), files[".luarc.json"])
        self.assertEqual(res.stdout.count("by hand"), 2)
        # The Lua checker script is no linter config: it is installed beside the project's own.
        self.assertTrue((proj / "scripts/check_lua_docs.py").is_file())
        self.assertNotIn("ruff.toml", json.loads((proj / ".dexiotites.json").read_text())["files"])

    def test_no_lint_removes_what_was_installed_and_lint_restores_it(self) -> None:
        proj = self.project(files={"Cargo.toml": CARGO, "src/main.rs": "fn main() {}\n", "a.lua": "print(1)\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        with_lint = snapshot(proj)
        self.assertEqual(self.install(proj, "--no-lint").returncode, 0)
        self.assertFalse((proj / ".luarc.json").exists())
        self.assertFalse((proj / "scripts").exists())
        self.assertEqual((proj / "Cargo.toml").read_text(), CARGO)
        self.assertEqual(self.install(proj).returncode, 0)          # the choice is remembered
        self.assertFalse((proj / ".luarc.json").exists())
        self.assertEqual(self.install(proj, "--lint").returncode, 0)
        self.assertEqual(snapshot(proj), with_lint)


class TestLuaChecker(InstallTestCase):
    """The Lua doc checker, a Python script the installer copies into the project's own tree."""

    LUA = {"world.lua": "-- A world script.\n\nlocal function step() end\n\nreturn { step = step }\n"}
    GATE = "python3 scripts/check_lua_docs.py ."

    def test_installed_checker_runs_with_the_guides_command(self) -> None:
        proj = self.project(files=self.LUA)
        self.assertEqual(self.install(proj).returncode, 0)
        guide = (proj / "docs/COMMENTING.md").read_text()
        self.assertIn(f"`{self.GATE}`", guide.split("\n## 8.", 1)[1].split("\n## ", 1)[0])
        res = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("world.lua:3: function `step` has no `---` doc comment", res.stdout)
        self.assertIn("scripts/check_lua_docs.py", git(proj, "show", "--name-only", "--format=", "HEAD"))

    def test_installed_script_does_not_make_the_project_python(self) -> None:
        proj = self.project(files=self.LUA)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertFalse((proj / "ruff.toml").exists())
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(snapshot(proj), before, "the second run changed the project")
        self.assertFalse((proj / "ruff.toml").exists(), "the installed script was taken for project code")
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_projects_own_checker_is_a_conflict_until_forced(self) -> None:
        own = "print('hand-written')\n"
        proj = self.project(files={**self.LUA, "scripts/check_lua_docs.py": own})
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("scripts/check_lua_docs.py", res.stdout)
        self.assertEqual(snapshot(proj), before, "a conflict must mean nothing is written")
        # The project's script is in the way; it is not a sign that the project uses Python.
        res = self.install(proj, "--force")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((proj / "scripts/check_lua_docs.py").read_bytes(),
                         as_installed("scripts/check_lua_docs.py", self.source / "instructions/lint/check_lua_docs.py"))
        self.assertFalse((proj / "ruff.toml").exists())

    def test_edited_copy_blocks_the_update_and_other_scripts_are_untouched(self) -> None:
        proj = self.project(files={**self.LUA, "scripts/run.sh": "#!/bin/sh\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        script = proj / "scripts/check_lua_docs.py"
        script.write_text(script.read_text() + "# local edit\n")
        git(proj, "commit", "-qam", "edit")
        self.edit_source("instructions/lint/check_lua_docs.py", '"""Checks that', '"""Verifies that')
        self.commit_source("v2")
        before = snapshot(proj)
        res = self.install(proj)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(snapshot(proj), before)
        self.assertEqual(self.install(proj, "--force").returncode, 0)
        self.assertIn("Verifies that", script.read_text())
        # Removing the checker leaves the project's own files in `scripts/` alone.
        self.assertEqual(self.install(proj, "--no-lint").returncode, 0)
        self.assertFalse(script.exists())
        self.assertEqual((proj / "scripts/run.sh").read_text(), "#!/bin/sh\n")

    def test_users_uncommitted_work_stays_out_of_the_commit(self) -> None:
        proj = self.project(files=self.LUA)
        (proj / "world.lua").write_text(self.LUA["world.lua"] + "-- work in progress\n")
        (proj / "scripts").mkdir()
        (proj / "scripts/mine.lua").write_text("-- Mine.\n")
        self.assertEqual(self.install(proj).returncode, 0)
        committed = git(proj, "show", "--name-only", "--format=", "HEAD").split()
        self.assertIn("scripts/check_lua_docs.py", committed)
        self.assertNotIn("world.lua", committed)
        self.assertNotIn("scripts/mine.lua", committed)
        self.assertIn(" M world.lua", git(proj, "status", "--porcelain"))


class TestOtherWaysToRunIt(InstallTestCase):
    def test_piped_script_clones_the_source_and_installs(self) -> None:
        proj = self.project()
        env = {**os.environ, "DEXIOTITES_URL": str(self.source)}
        with (self.source / "install.py").open("rb") as script:
            res = subprocess.run([sys.executable, "-"], stdin=script, cwd=proj, env={**COMMIT_ENV, **env},
                                 capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertTrue((proj / ".agents/skills/annotate-code/SKILL.md").is_file())
        self.assertEqual(json.loads((proj / ".dexiotites.json").read_text())["commit"],
                         git(self.source, "rev-parse", "HEAD").strip())

    def test_git_submodule_as_the_source(self) -> None:
        # dexiotites vendored as a submodule, installer run from inside it. The project must end
        # up self-contained: a clone that never fetches the submodule still has a working install.
        proj = self.project()
        git(proj, "-c", "protocol.file.allow=always", "submodule", "add", "-q",
            str(self.source), ".dexiotites")
        res = subprocess.run([sys.executable, ".dexiotites/install.py"], cwd=proj,
                             capture_output=True, text=True, env=COMMIT_ENV)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((proj / "ruff.toml").exists(), "submodule's Python must not count as the project's")
        self.assertFalse((proj / "config").exists(), "submodule's Kotlin fixtures must not count either")
        git(proj, "add", "-A")
        git(proj, "commit", "-q", "-m", "add dexiotites")

        clone = self.tmp / "clone"
        git(self.tmp, "clone", "-q", str(proj), str(clone))          # no --recurse-submodules
        self.assertEqual(list((clone / ".dexiotites").iterdir()), [])
        self.assertTrue((clone / "docs/COMMENTING.md").is_file())
        checker = clone / ".claude/skills/annotate-code/scripts/comment_diff_check.py"
        ok = subprocess.run([sys.executable, str(checker), "--strict", "src/main.rs"],
                            cwd=clone, capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)


class TestCommit(InstallTestCase):
    """The installer commits what it installed, and only that."""

    def subject(self, proj: Path) -> str:
        return git(proj, "log", "-1", "--format=%s").strip()

    def committed_paths(self, proj: Path) -> list[str]:
        return git(proj, "show", "--format=", "--name-only", "HEAD").split()

    def test_install_then_update_are_committed_with_the_agreed_messages(self) -> None:
        proj = self.project()
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.subject(proj), f"dexiotites installed to remote @ {self.source_hash()}")
        self.assertEqual(git(proj, "status", "--porcelain"), "")
        self.assertEqual(git(proj, "ls-tree", "HEAD", ".agents/skills/annotate-code/scripts/comment_diff_check.py")
                         .split()[0], "100755")
        self.assertEqual(git(proj, "ls-tree", "HEAD", ".claude/skills/annotate-code").split()[0], "120000")
        self.assertEqual(self.install(proj, "--check").returncode, 0)

        head = git(proj, "rev-parse", "HEAD")
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(git(proj, "rev-parse", "HEAD"), head, "a second run must not add a commit")

        extra = self.source / "skills/annotate-code/extra.md"
        extra.write_text("extra\n")
        self.commit_source("v2 adds a file")
        self.assertEqual(self.install(proj).returncode, 0)
        extra.unlink()
        self.edit_source("instructions/COMMENTING.md", "## 1.", "## 1. (revised)")
        self.commit_source("v3 drops it again")
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(self.subject(proj), f"dexiotites updated to remote @ {self.source_hash()}")
        self.assertEqual(sorted(self.committed_paths(proj)),
                         [".agents/skills/annotate-code/extra.md", ".dexiotites.json", "docs/COMMENTING.md"])
        self.assertEqual(git(proj, "ls-tree", "HEAD", ".agents/skills/annotate-code/extra.md"), "")
        self.assertEqual(git(proj, "status", "--porcelain"), "")

    def test_dont_add_leaves_everything_uncommitted_until_a_later_run(self) -> None:
        proj = self.project()
        head = git(proj, "rev-parse", "HEAD")
        res = self.install(proj, "--dont-add")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(git(proj, "rev-parse", "HEAD"), head)
        self.assertIn("?? docs/", git(proj, "status", "--porcelain"))
        check = self.install(proj, "--check")
        self.assertEqual(check.returncode, 1)
        self.assertIn("not committed", check.stdout)
        # A plain run later commits the files that are already in place.
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(snapshot(proj), before)
        self.assertEqual(self.subject(proj), f"dexiotites installed to remote @ {self.source_hash()}")
        self.assertEqual(git(proj, "status", "--porcelain"), "")

    def test_users_own_uncommitted_work_stays_out_of_the_commit(self) -> None:
        proj = self.project(files={"Cargo.toml": CARGO, "src/main.rs": "fn main() {}\n",
                                   "CLAUDE.md": "House notes.\n"})
        wip_cargo = CARGO + 'serde = "1"\n'
        (proj / "Cargo.toml").write_text(wip_cargo)                  # modified, not staged
        (proj / "src/main.rs").write_text("fn main() { todo!() }\n")  # modified, not staged
        (proj / "CLAUDE.md").write_text("House notes.\nMore notes in progress.\n")
        (proj / "notes.txt").write_text("staged by the user\n")
        git(proj, "add", "notes.txt")                                 # staged, not committed
        (proj / "junk.txt").write_text("untracked\n")
        (proj / "AGENTS.md").write_text("# Draft rules, not committed yet\n")

        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        paths = self.committed_paths(proj)
        for own in ("src/main.rs", "notes.txt", "junk.txt"):
            self.assertNotIn(own, paths)
        # Files the installer edits in place: the commit holds its edit on the committed version.
        committed_cargo = git(proj, "show", "HEAD:Cargo.toml")
        self.assertTrue(committed_cargo.startswith(CARGO))
        self.assertIn("[lints.rust]", committed_cargo)
        self.assertNotIn("serde", committed_cargo)
        self.assertEqual(git(proj, "show", "HEAD:CLAUDE.md"), imports("@AGENTS.md") + "\nHouse notes.\n")
        self.assertTrue(git(proj, "show", "HEAD:AGENTS.md").startswith(MARK))
        self.assertNotIn("Draft rules", git(proj, "show", "HEAD:AGENTS.md"))
        # The working copies keep both the user's work and the installer's edit.
        self.assertIn("serde", (proj / "Cargo.toml").read_text())
        self.assertIn("[lints.rust]", (proj / "Cargo.toml").read_text())
        self.assertIn("More notes in progress.", (proj / "CLAUDE.md").read_text())
        self.assertIn("Draft rules", (proj / "AGENTS.md").read_text())
        # And git still sees the user's work exactly as uncommitted work.
        self.assertEqual(git(proj, "diff", "--cached", "--name-only").split(), ["notes.txt"])
        self.assertEqual(sorted(git(proj, "diff", "--name-only").split()),
                         ["AGENTS.md", "CLAUDE.md", "Cargo.toml", "src/main.rs"])
        self.assertIn("?? junk.txt", git(proj, "status", "--porcelain"))
        self.assertNotIn("serde", git(proj, "diff", "HEAD~1", "HEAD"))
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_uncommitted_cargo_toml_is_left_for_the_user(self) -> None:
        proj = self.project(files={"README.md": "x\n"})
        (proj / "Cargo.toml").write_text(CARGO)                       # never committed
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("commit Cargo.toml yourself", res.stdout)
        self.assertNotIn("Cargo.toml", self.committed_paths(proj))
        self.assertIn("[lints.rust]", (proj / "Cargo.toml").read_text())

    def test_repository_without_commits_gets_a_first_commit(self) -> None:
        proj = self.tmp / "empty"
        proj.mkdir()
        git(proj, "init", "-q", "-b", "main")
        (proj / "wip.py").write_text('"""Not committed."""\n')
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.subject(proj), f"dexiotites installed to remote @ {self.source_hash()}")
        self.assertNotIn("wip.py", git(proj, "ls-tree", "-r", "--name-only", "HEAD"))
        self.assertIn("docs/COMMENTING.md", git(proj, "ls-tree", "-r", "--name-only", "HEAD"))

    def test_commit_refused_by_git_is_reported_and_files_stay_installed(self) -> None:
        proj = self.project()
        hook = proj / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho 'hook says no' >&2\nexit 1\n")
        hook.chmod(0o755)
        head = git(proj, "rev-parse", "HEAD")
        res = self.install(proj)
        self.assertEqual(res.returncode, 2)
        self.assertIn("git refused to commit", res.stderr)
        self.assertIn("hook says no", res.stderr)
        self.assertEqual(git(proj, "rev-parse", "HEAD"), head)
        self.assertTrue((proj / "docs/COMMENTING.md").is_file())
        self.assertEqual(git(proj, "diff", "--cached", "--name-only"), "", "the user's index must be untouched")


class TestLinkSeparators(InstallTestCase):
    """A symlink's text uses the platform's separator on disk and `/` in every commit.

    Windows does not follow a relative link written with `/`, and no other system follows one
    written with a backslash. Git stores the text as it is given, so a commit made on either
    system has to hold the `/` form. The first test runs the installer's functions under both
    conventions, so that each is checked whatever system runs the suite.
    """

    SKILL_LINK = ".claude/skills/annotate-code"
    COMMITTED = "../../.agents/skills/annotate-code"
    WITH_BACKSLASHES = COMMITTED.replace("/", "\\")

    @contextmanager
    def platform(self, paths: types.ModuleType) -> Iterator[None]:
        """Give install.py the path rules of one platform.

        Args:
            paths: `ntpath` for Windows or `posixpath` for every other system.
        """
        stand_in = types.ModuleType("os")
        stand_in.__dict__.update({**vars(os), "path": paths, "sep": paths.sep})
        with mock.patch.object(INSTALLER, "os", stand_in):
            yield

    def link(self, proj: Path, rel: str, text: str) -> None:
        """Put a symlink holding exactly `text` at `rel`, replacing the link that is there."""
        path = proj / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink(missing_ok=True)
        path.symlink_to(text)

    def test_links_are_native_on_disk_and_portable_in_the_commit(self) -> None:
        claude = INSTALLER.HARNESSES[0]
        linker = INSTALLER.Harness("Linker", rules_file=".linker/RULES.md")
        for paths in (ntpath, posixpath):
            def native(text: str, sep: str = paths.sep) -> str:
                return text.replace("/", sep)

            with self.subTest(paths=paths.__name__), self.platform(paths):
                proj = self.project(paths.__name__)
                changes = [*INSTALLER.plan_skill_links(proj, ["annotate-code"], claude),
                           *INSTALLER.plan_rules_file(proj, linker, [])]
                INSTALLER.apply(proj, changes)
                self.assertEqual(os.readlink(proj / self.SKILL_LINK), native(self.COMMITTED))
                self.assertEqual(os.readlink(proj / ".linker/RULES.md"), native("../AGENTS.md"))
                entries, _ = INSTALLER.uncommitted(proj, changes, write=True)
                self.assertEqual({path: git(proj, "cat-file", "-p", blob) for path, _, blob in entries},
                                 {self.SKILL_LINK: self.COMMITTED, ".linker/RULES.md": "../AGENTS.md"})

                # A rerun knows its own link, and rewrites one that this platform cannot follow.
                again = INSTALLER.plan_skill_links(proj, ["annotate-code"], claude)
                self.assertEqual([c.status for c in again], ["unchanged"])
                other = "/" if paths is ntpath else "\\"
                self.link(proj, self.SKILL_LINK, native(self.COMMITTED, other))
                again = INSTALLER.plan_skill_links(proj, ["annotate-code"], claude)
                self.assertEqual([c.status for c in again], ["update"])

                # A link for a skill no longer installed is removed, whichever system wrote it.
                for sep in ("/", "\\"):
                    self.link(proj, self.SKILL_LINK, native(self.COMMITTED, sep))
                    gone = INSTALLER.plan_skill_links(proj, [], claude)
                    self.assertEqual([(c.path, c.status) for c in gone], [(self.SKILL_LINK, "remove")])

    def test_rerun_repairs_links_committed_with_backslashes(self) -> None:
        proj = self.project()
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        # Put the project in the state an earlier version left it in when run on Windows.
        text = self.tmp / "link-text"
        text.write_bytes(self.WITH_BACKSLASHES.encode())
        blob = git(proj, "hash-object", "-w", "--no-filters", str(text)).strip()
        git(proj, "update-index", "--cacheinfo", f"120000,{blob},{self.SKILL_LINK}")
        git(proj, "commit", "-q", "--allow-empty", "-m", "as committed by an earlier version on Windows")
        self.link(proj, self.SKILL_LINK, self.WITH_BACKSLASHES)
        self.assertEqual(git(proj, "show", f"HEAD:{self.SKILL_LINK}"), self.WITH_BACKSLASHES)
        self.assertEqual(self.install(proj, "--check").returncode, 1)

        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(git(proj, "show", f"HEAD:{self.SKILL_LINK}"), self.COMMITTED)
        self.assertEqual(git(proj, "show", "--format=", "--name-only", "HEAD").split()[0], self.SKILL_LINK)
        self.assertTrue((proj / self.SKILL_LINK / "SKILL.md").is_file())
        self.assertEqual(git(proj, "status", "--porcelain"), "")
        self.assertEqual(self.install(proj, "--check").returncode, 0)


class TestLanguages(InstallTestCase):
    """The commenting guide a project gets holds rules for its own languages and no others."""

    GATE = "python3 scripts/check_portable_paths.py ."

    def parts(self, proj: Path) -> list[str]:
        """Return the names of the language parts in the project's installed section 6."""
        guide = (proj / "docs/COMMENTING.md").read_text()
        section = guide.split("\n## 6.", 1)[1].split("\n## ", 1)[0]
        return re.findall(r"^### (.*)$", section, re.M)

    def languages(self, proj: Path) -> list[str]:
        return json.loads((proj / ".dexiotites.json").read_text())["languages"]

    def test_guide_holds_only_the_projects_languages(self) -> None:
        proj = self.project(files={"tool.lua": "print(1)\n", "README.md": "x\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(self.parts(proj), ["Lua"])
        self.assertEqual(self.languages(proj), ["Lua"])
        guide = (proj / "docs/COMMENTING.md").read_text()
        for absent in ("KDoc", "doctests", "Google style", "detekt", "cargo clippy", "ruff check",
                       "From the GneissFind project", "kotlinx.coroutines"):
            self.assertNotIn(absent, guide)
        for present in ("LuaCATS", "lua-language-server --check", "- Lua: a `--` comment block"):
            self.assertIn(present, guide)
        # The scripts the installer adds are Python. They must not make this a Python project.
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(self.languages(proj), ["Lua"])
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_other_languages_get_the_general_rules(self) -> None:
        cases = {"go": ({"main.go": "package main\n", "a.py": "x = 1\n"}, ["Python", "Other languages"],
                        ["Python", "Other"]),
                 "docs-only": ({"README.md": "x\n"}, ["Other languages"], ["Other"]),
                 "kotlin": ({"app/Main.kt": "fun main() {}\n"}, ["Kotlin"], ["Kotlin"])}
        for name, (files, parts, languages) in cases.items():
            with self.subTest(name=name):
                proj = self.project(name, files)
                self.assertEqual(self.install(proj).returncode, 0)
                self.assertEqual(self.parts(proj), parts)
                self.assertEqual(self.languages(proj), languages)
                guide = (proj / "docs/COMMENTING.md").read_text()
                self.assertEqual("- Other languages: a comment block" in guide, "Other" in languages)
                self.assertEqual("From the GneissFind project" in guide, "Kotlin" in languages)

    def test_cpp_project_gets_its_rules_its_gate_and_a_note_when_doxygen_is_missing(self) -> None:
        proj = self.project(files={"src/geo.cpp": "int f();\n", "include/geo.h": "int f();\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.languages(proj), ["C++"])
        self.assertEqual(self.parts(proj), ["C++"])
        self.assertEqual((proj / "scripts/check_cpp_docs.py").read_bytes(),
                         as_installed("scripts/check_cpp_docs.py", self.source / "instructions/lint/check_cpp_docs.py"))
        guide = (proj / "docs/COMMENTING.md").read_text()
        self.assertIn("python3 scripts/check_cpp_docs.py .", guide)
        self.assertIn("- C++: a `/** @file ... */` block", guide)
        note = "`doxygen` is not on the PATH"
        self.assertEqual(note in res.stdout, shutil.which("doxygen") is None)
        if shutil.which("doxygen") is None:
            self.assertIn("https://www.doxygen.nl/download.html", res.stdout)
        # A C file is not C++: it gets the general rules and no Doxygen gate.
        plain_c = self.project("c", {"main.c": "int main(void) { return 0; }\n"})
        self.assertEqual(self.install(plain_c).returncode, 0)
        self.assertEqual(self.languages(plain_c), ["Other"])
        self.assertFalse((plain_c / "scripts/check_cpp_docs.py").exists())

    def test_typescript_and_javascript_share_one_gate_script(self) -> None:
        cases = {"ts": ({"src/a.ts": "let x = 1;\n", "ui/b.tsx": "let y = 1;\n"}, ["TypeScript"]),
                 "js": ({"index.mjs": "let x = 1;\n"}, ["JavaScript"]),
                 "both": ({"a.ts": "let x = 1;\n", "b.js": "let y = 1;\n"}, ["TypeScript", "JavaScript"])}
        for name, (files, languages) in cases.items():
            with self.subTest(name=name):
                proj = self.project(name, files)
                res = self.install(proj)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertEqual(self.languages(proj), languages)
                self.assertEqual(self.parts(proj), languages)
                self.assertEqual((proj / "scripts/check_js_docs.py").read_bytes(),
                                 as_installed("scripts/check_js_docs.py", self.source / "instructions/lint/check_js_docs.py"))
                guide = (proj / "docs/COMMENTING.md").read_text()
                self.assertEqual(guide.count("| `python3 scripts/check_js_docs.py .` |"), len(languages))
                self.assertEqual("TSDoc" in guide, "TypeScript" in languages)
                self.assertEqual("JSDoc" in guide, "JavaScript" in languages)
                self.assertIn("`check_js_docs.py` requires a header comment", guide)
                gate = subprocess.run("python3 scripts/check_js_docs.py .", cwd=proj, shell=True,
                                      capture_output=True, text=True)
                self.assertEqual(gate.returncode, 1, "the sample files have no header comment")

    def test_a_language_that_appears_later_is_noticed_and_added(self) -> None:
        proj = self.project(files={"tool.lua": "print(1)\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        clean = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertNotIn("note:", clean.stdout)

        (proj / "src").mkdir()
        (proj / "src" / "lib.rs").write_text("pub fn f() {}\n")
        (proj / "build").mkdir()
        (proj / "build" / "gen.kt").write_text("fun g() {}\n")       # a build folder: not counted
        git(proj, "add", "-A")
        git(proj, "commit", "-qm", "add rust")
        noted = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertEqual(noted.returncode, 0, "the note must not fail the gate")
        self.assertRegex(noted.stdout, r"(?m)^note: this project now has files in Rust, and docs/COMMENTING.md")
        self.assertNotIn("Kotlin", noted.stdout)
        self.assertEqual(self.install(proj, "--check").returncode, 1)

        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(self.parts(proj), ["Rust", "Lua"])
        after = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertNotIn("note:", after.stdout)
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_with_references_keeps_the_reading_for_the_maintainer_and_is_remembered(self) -> None:
        proj = self.project(files={"tool.lua": "print(1)\n"})
        self.assertEqual(self.install(proj, "--with-agentic").returncode, 0)
        guides = ("COMMENTING.md", "SOFTWARE-ENGINEERING.md", "AGENTIC-ENGINEERING.md", "AGENT-HARNESSES.md")
        for guide in guides:
            self.assertNotIn("## References", (proj / "docs" / guide).read_text(), guide)
        self.assertEqual(self.install(proj, "--with-references").returncode, 0)
        self.assertEqual(self.install(proj).returncode, 0)             # remembered without the flag
        for guide in guides:
            text = (proj / "docs" / guide).read_text()
            self.assertIn("## References (for the human reader)", text, guide)
            self.assertNotIn("## Sources", text)
        self.assertIn("Exemplar codebases", (proj / "docs/COMMENTING.md").read_text())
        self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_readme_gets_a_section_that_points_to_what_was_installed(self) -> None:
        mine = "# Proj\n\nWhat this project is.\n"
        proj = self.project(files={"README.md": mine, "a.py": "x = 1\n", "web/b.ts": "let b = 1;\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("WARNING   README.md", res.stdout)
        readme = (proj / "README.md").read_text()
        self.assertTrue(readme.startswith(mine + "\n<!-- dexiotites:readme-begin "), readme[:200])
        self.assertTrue(readme.endswith("<!-- dexiotites:readme-end -->\n"))
        section = readme[len(mine):]
        for line in ("- `docs/COMMENTING.md`: how code comments are written.",
                     "- `docs/WRITING.md`: how documents for a person are written.",
                     "- `python3 scripts/check_portable_paths.py .`",
                     "- `python3 scripts/check_js_docs.py .`",
                     "| `scripts/check_markdown_width.py` | `.markdown-width-ignore` |",
                     "| `scripts/check_js_docs.py` | `.js-docs-ignore` |",
                     "| `scripts/check_prose_load.py` | `.prose-load-ignore` |"):
            self.assertIn(line + "\n", section)
        # The advisory script is listed as advice, not among the checks to run.
        checks, advice = section.split("Advice, not a check:")
        self.assertNotIn("check_prose_load", checks)
        self.assertIn("- `python3 scripts/check_prose_load.py .`\n", advice)
        # Only what this project was given is named.
        self.assertNotIn("check_bug_patterns", section)
        self.assertNotIn("check_cpp_docs", section)
        self.assertNotIn("AGENTIC-ENGINEERING", section)
        # The section passes the project's own Markdown gate, and the change is committed.
        gate = subprocess.run([sys.executable, "scripts/check_markdown_width.py", "."], cwd=proj,
                              capture_output=True, text=True)
        self.assertEqual(gate.returncode, 0, gate.stdout)
        self.assertEqual(git(proj, "status", "--porcelain"), "")
        self.assertIn("already up to date", self.install(proj).stdout)

        # Text outside the markers is the project's; text inside is replaced.
        edited = readme.replace("What this project is.", "What this project is now.").replace(
            "Guides:", "Guides (edited by hand):") + "\n## After\n\nMore of the project's text.\n"
        (proj / "README.md").write_text(edited)
        res = self.install(proj, "--with-bug-lints", "--with-agentic")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        readme = (proj / "README.md").read_text()
        self.assertTrue(readme.startswith("# Proj\n\nWhat this project is now.\n\n<!-- dexiotites:readme-begin "))
        self.assertTrue(readme.endswith("<!-- dexiotites:readme-end -->\n\n## After\n\nMore of the project's text.\n"))
        self.assertNotIn("edited by hand", readme)
        self.assertEqual(readme.count("dexiotites:readme-begin"), 1)
        self.assertIn("- `python3 scripts/check_bug_patterns.py .`\n", readme)
        self.assertIn("| `scripts/check_bug_patterns.py` | `.bug-lint-ignore` |\n", readme)
        self.assertIn("- `docs/AGENT-HARNESSES.md`: tooling that runs agents.\n", readme)

    def test_a_missing_or_damaged_readme_is_warned_about_and_left_alone(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        warning = "WARNING   README.md  (this project has no README.md"
        for run in (self.install(proj), self.install(proj), self.install(proj, "--check")):
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            self.assertIn(warning, run.stdout)
        self.assertFalse((proj / "README.md").exists())
        for damaged in ("# Proj\n\n<!-- dexiotites:readme-end -->\n",
                        "# Proj\n\n<!-- dexiotites:readme-begin x -->\ntext\n",
                        "<!-- dexiotites:readme-end -->\n<!-- dexiotites:readme-begin x -->\n"):
            (proj / "README.md").write_text(damaged)
            res = self.install(proj)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("WARNING   README.md  (its dexiotites markers are damaged", res.stdout)
            self.assertEqual((proj / "README.md").read_text(), damaged)

    def test_writing_guide_is_installed_and_the_rules_say_when_to_read_it(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        guide = (proj / "docs/WRITING.md").read_text()
        self.assertIn("## 5. Numbers and evidence", guide)
        self.assertIn("## Where the numbers come from", guide)
        self.assertEqual(re.findall(r"dexiotites:[\w-]+", guide), ["dexiotites:managed"])
        self.assertNotIn("Cowan, N. (2001)", guide, "the reference list stays in the repository")
        self.assertIn("/blob/main/instructions/WRITING.md", guide)
        block = (proj / "AGENTS.md").read_text().split("<!-- dexiotites:end -->")[0]
        self.assertIn("Before writing a document a person will read, read `docs/WRITING.md`.",
                      " ".join(block.split()))
        self.assertTrue((proj / "scripts/check_prose_load.py").is_file())
        # The installed guide and scripts are the installer's, so the score leaves them out.
        score = subprocess.run([sys.executable, "scripts/check_prose_load.py", "."], cwd=proj,
                               capture_output=True, text=True)
        self.assertEqual((score.returncode, score.stdout), (0, "prose load: no files to check\n"))

    def test_bug_gate_is_opt_in_announced_remembered_and_removable(self) -> None:
        gate, info = "scripts/check_bug_patterns.py", "INFO: a bug-pattern gate is available for Python, TypeScript"
        proj = self.project(files={"a.py": "x = 1\n", "b.ts": "let b = 1;\n", "tool.lua": "print(1)\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn(info + ": rerun with --with-bug-lints.", res.stdout)
        self.assertFalse((proj / gate).exists())
        guide = proj / "docs/SOFTWARE-ENGINEERING.md"
        self.assertNotIn("check_bug_patterns", guide.read_text())
        self.assertNotIn("dexiotites:with", guide.read_text())

        res = self.install(proj, "--with-bug-lints")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("INFO:", res.stdout)
        self.assertEqual((proj / gate).read_bytes(),
                         as_installed(gate, self.source / "instructions/lint/check_bug_patterns.py"))
        self.assertIn("`python3 scripts/check_bug_patterns.py .` must also pass", guide.read_text())
        # The rule every session reads names the gate too, inside the managed block.
        gate_rule = "Also run `python3 scripts/check_bug_patterns.py .` and fix every finding."
        self.assertIn(gate_rule, (proj / "AGENTS.md").read_text().split("<!-- dexiotites:end -->")[0])
        self.assertNotIn("dexiotites:with", (proj / "AGENTS.md").read_text())
        self.assertNotIn("dexiotites:with", guide.read_text())
        self.assertTrue(json.loads((proj / ".dexiotites.json").read_text())["with_bug_lints"])
        # Biome is the project's to install: the installer says how, and says nothing once it is there.
        note = "WARNING   scripts/check_bug_patterns.py  (TypeScript: `biome` is not installed"
        self.assertEqual(note in res.stdout, shutil.which("biome") is None)
        if shutil.which("biome") is None:
            # On every run while the program is missing, also one that changes nothing.
            for again in (self.install(proj), self.install(proj, "--check")):
                self.assertIn(note, again.stdout)
                self.assertEqual(again.returncode, 0, again.stdout)
        if shutil.which("biome") is None:
            self.assertIn("npm install --save-dev --save-exact @biomejs/biome", res.stdout)
            self.assertIn("https://github.com/biomejs/biome/releases", res.stdout)
            self.assertIn("Looked on the PATH, in the project's node_modules/.bin, .venv/bin, venv/bin", res.stdout)
        self.assertEqual("Python: `ruff` is not installed" in res.stdout, shutil.which("ruff") is None)
        self.assertNotIn("Lua:", res.stdout)                 # no warning for a language without a tool
        (proj / "node_modules/.bin").mkdir(parents=True)
        (proj / "node_modules/.bin/biome").write_text("")
        (proj / ".gitignore").write_text("node_modules/\n")
        res = self.install(proj)                                       # remembered without the flag
        self.assertNotIn(note, res.stdout)
        self.assertNotIn("INFO:", res.stdout)
        self.assertTrue((proj / gate).is_file())
        # The installed script does not make the project one that needs itself checked.
        self.assertEqual(self.languages(proj), ["Python", "Lua", "TypeScript"])

        res = self.install(proj, "--no-bug-lints")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((proj / gate).exists())
        self.assertNotIn("check_bug_patterns", guide.read_text())
        self.assertNotIn("check_bug_patterns", (proj / "AGENTS.md").read_text())
        self.assertNotIn("with_bug_lints", json.loads((proj / ".dexiotites.json").read_text()))
        self.assertIn(info, self.install(proj).stdout)
        # A project in languages the gate has no tool for is not told about it.
        other = self.project("other", {"tool.lua": "print(1)\n", "main.c": "int main(void) { return 0; }\n"})
        self.assertNotIn("INFO:", self.install(other).stdout)

    def test_lang_and_no_lang_are_remembered(self) -> None:
        proj = self.project(files={"tool.lua": "print(1)\n", "old.py": "x = 1\n"})
        res = self.install(proj, "--lang", "rust", "--no-lang", "Python")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("commenting rules for: Rust, Lua", res.stdout)
        self.assertEqual(self.parts(proj), ["Rust", "Lua"])
        self.assertEqual(self.install(proj).returncode, 0)             # remembered without the flags
        self.assertEqual(self.parts(proj), ["Rust", "Lua"])
        gate = subprocess.run(self.GATE, cwd=proj, shell=True, capture_output=True, text=True)
        self.assertNotIn("note:", gate.stdout, "a language left out by choice must not be reported")
        self.assertEqual(self.install(proj, "--lang", "Python", "--no-lang", "Rust").returncode, 0)
        self.assertEqual(self.parts(proj), ["Python", "Lua"])
        bad = self.install(proj, "--lang", "Cobol")
        self.assertEqual(bad.returncode, 2)
        self.assertIn("unknown language: Cobol", bad.stderr)


class TestWritingRules(InstallTestCase):
    """The rules for writing to a person are in every project's always-loaded block."""

    def test_every_install_carries_the_writing_rules_after_the_engineering_rules(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        block = agents.split("<!-- dexiotites:begin", 1)[1].split("<!-- dexiotites:end -->", 1)[0]
        self.assertIn("## Writing for the Person", block)
        for rule in ("Ground every reference", "Do not compress", "dex-cold-read"):
            self.assertIn(rule, block)
        self.assertLess(block.index("## Engineering Practice"), block.index("## Writing for the Person"))
        self.assertTrue((proj / ".agents/skills/dex-cold-read/SKILL.md").is_file())
        self.assertIn("## 13. The cold-read check", (proj / "docs/WRITING.md").read_text())

    def test_the_agentic_section_still_follows_when_it_is_on(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj, "--with-agentic").returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertLess(agents.index("## Writing for the Person"), agents.index("## Agent-Run Engineering"))


class TestStopRuleForUnrunnableChecks(InstallTestCase):
    """The rule for a check the environment cannot run reaches every project (issue 9)."""

    def test_every_install_carries_the_stop_rule_in_the_block_and_in_the_guide(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        block = " ".join((proj / "AGENTS.md").read_text().split())
        self.assertIn("after two failures with the same environmental cause, stop", block)
        guide = (proj / "docs/SOFTWARE-ENGINEERING.md").read_text()
        self.assertIn("### When the environment cannot run the check", guide)
        # The guard against using the rule to skip a real check travels with it.
        self.assertIn("Never hand off the project's own checks this way", guide)
        self.assertLess(guide.index("### When the environment cannot run the check"),
                        guide.index("## 3. Fix the cause"))


class TestReaderSection(InstallTestCase):
    """A project can say who reads its documents, and is told when it has not (issue 6)."""

    NOTE = 'has no "## Reader" section'

    def test_a_project_without_a_reader_section_gets_a_note_and_the_rule_to_look_for_one(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        first = self.install(proj)
        self.assertEqual(first.returncode, 0)
        self.assertIn(self.NOTE, first.stdout)
        block = " ".join((proj / "AGENTS.md").read_text().split())
        self.assertIn('section headed "Reader" outside the dexiotites block', block)
        self.assertIn("Use the project's description of its reader", (proj / "docs/WRITING.md").read_text())
        # The installed block names the heading; that mention is not a description.
        self.assertIn(self.NOTE, self.install(proj).stdout)

    def test_a_reader_heading_in_the_projects_own_text_ends_the_note(self) -> None:
        cases = (("AGENTS.md", "## Reader"), ("AGENTS.md", "### Readers of these documents"),
                 ("PROJECT_INSTRUCTIONS.md", "# reader"))
        for number, (name, heading) in enumerate(cases):
            with self.subTest(file=name, heading=heading):
                proj = self.project(f"proj{number}", files={
                    "a.py": "x = 1\n", name: f"# Rules\n\n{heading}\n\nField technicians.\n"})
                done = self.install(proj)
                self.assertEqual(done.returncode, 0)
                self.assertNotIn(self.NOTE, done.stdout)
                self.assertNotIn(self.NOTE, self.install(proj).stdout)

    def test_a_heading_that_only_contains_the_word_does_not_count(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n", "AGENTS.md": "# Rules\n\n## Card reader driver\n\nNotes.\n"})
        self.assertIn(self.NOTE, self.install(proj).stdout)


class TestFeatureSummary(InstallTestCase):
    """The table of what is on and off, and the flags that turn features off again."""

    def rows(self, text: str) -> dict[str, tuple[str, str]]:
        """Map each summary line's flag text to its state and its description."""
        lines = text.splitlines()
        start = next(i for i, line in enumerate(lines) if line.strip().startswith("features ("))
        found = {}
        for line in lines[start + 1:]:
            if not line.startswith("    "):
                break
            state, rest = line[4:7].strip(), line[9:]
            flag, _, label = rest.partition("  ")
            found[flag.strip()] = (state, label.strip())
        return found

    def test_a_default_install_shows_each_feature_with_the_flag_that_changes_it(self) -> None:
        rows = self.rows(self.install(self.project(files={"a.py": "x = 1\n"})).stdout)
        self.assertEqual(rows["--no-lint"], ("on", "doc-linter configs and gate scripts"))
        for flag in ("--with-bug-lints", "--with-agentic", "--with-references", "--with-jim"):
            self.assertEqual(rows[flag][0], "off", flag)
        self.assertEqual(rows["--no-lang NAME"], ("on", "commenting rules for: Python"))
        self.assertEqual(rows["--lang NAME"][0], "off")
        self.assertEqual(rows["--no-skill NAME"][0], "on")
        self.assertIn("annotate-code", rows["--no-skill NAME"][1])
        self.assertNotIn("--skill NAME", rows)

    def test_every_feature_turned_on_shows_the_flag_that_turns_it_off(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        res = self.install(proj, "--with-jim", "--with-agentic", "--with-references", "--with-bug-lints",
                           "--no-lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        rows = self.rows(res.stdout)
        self.assertEqual(rows["--lint"][0], "off")
        for flag in ("--no-bug-lints", "--no-agentic", "--no-references", "--no-jim"):
            self.assertEqual(rows[flag][0], "on", flag)

    def test_names_left_out_or_added_by_choice_are_shown_with_their_own_flags(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n", "m.rs": "fn main() {}\n"})
        res = self.install(proj, "--no-skill", "distill-spec", "--no-skill", "dex-dataviz",
                           "--no-lang", "Rust", "--lang", "Lua")
        rows = self.rows(res.stdout)
        self.assertEqual(rows["--lang Rust"], ("off", "commenting rules left out by choice: Rust"))
        self.assertEqual(rows["--no-lang Lua"], ("", "of these, added by choice: Lua"))
        self.assertEqual(rows["--skill dex-dataviz --skill distill-spec"],
                         ("off", "skills left out: dex-dataviz, distill-spec"))
        self.assertNotIn("distill-spec", rows["--no-skill NAME"][1])

    def test_the_summary_is_printed_when_checking_and_describes_the_recorded_state(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.install(proj, "--with-agentic")
        res = self.install(proj, "--check")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(self.rows(res.stdout)["--no-agentic"][0], "on")

    def test_each_off_flag_removes_what_its_on_flag_installed_and_forgets_the_choice(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        self.install(proj, "--with-jim", "--with-agentic", "--with-references")
        installed = ["docs/AGENTIC-ENGINEERING.md", "docs/AGENT-HARNESSES.md",
                     ".agents/rules/jim-defaults.md", ".agents/skills/prompt-lint/SKILL.md"]
        for rel in installed:
            self.assertTrue((proj / rel).is_file(), rel)
        with_refs = (proj / "docs/COMMENTING.md").read_text()
        res = self.install(proj, "--no-jim", "--no-agentic", "--no-references")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for rel in installed:
            self.assertFalse((proj / rel).exists(), rel)
        self.assertNotIn("jim-defaults", (proj / "CLAUDE.md").read_text())
        self.assertLess(len((proj / "docs/COMMENTING.md").read_text()), len(with_refs))
        manifest = json.loads((proj / ".dexiotites.json").read_text())
        for key in ("with_jim", "with_agentic", "with_references"):
            self.assertNotIn(key, manifest)
        # The choice is forgotten, not only overridden for one run.
        after = self.install(proj)
        self.assertIn("already up to date", after.stdout)
        self.assertEqual(self.rows(after.stdout)["--with-jim"][0], "off")

    def test_an_off_flag_wins_over_its_on_flag_in_the_same_run(self) -> None:
        proj = self.project(files={"a.py": "x = 1\n"})
        res = self.install(proj, "--with-agentic", "--no-agentic")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertFalse((proj / "docs/AGENTIC-ENGINEERING.md").exists())


class TestProjectAndPersonalInstructions(InstallTestCase):
    """Where the project's own rules go, the legacy file for them, and the opt-in personal defaults."""

    LEGACY = "PROJECT_INSTRUCTIONS.md"
    POINTER = ".agents/rules/project-instructions.md"

    def test_project_rules_go_in_agents_md_and_no_separate_file_is_made(self) -> None:
        proj = self.project()
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertFalse((proj / self.LEGACY).exists())
        self.assertFalse((proj / self.POINTER).exists())
        self.assertNotIn(self.LEGACY, (proj / "CLAUDE.md").read_text())
        self.assertFalse((proj / ".agents/rules/jim-defaults.md").exists(), "personal defaults are opt-in")
        agents = (proj / "AGENTS.md").read_text()
        block_end = agents.index("<!-- dexiotites:end -->")
        self.assertGreater(agents.index("## Project Rules"), block_end, "the heading must be outside the block")
        self.assertEqual(git(proj, "status", "--porcelain"), "")

        # Rules the project writes there survive an update, and the heading is not added twice.
        (proj / "AGENTS.md").write_text(agents + "- Use metric units.\n")
        git(proj, "commit", "-qam", "project rule")
        self.edit_source("instructions/AGENTS-commenting-section.md", "Core rules:", "Core rules, revised:")
        self.commit_source("v2")
        self.assertEqual(self.install(proj).returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertIn("Core rules, revised:", agents)
        self.assertTrue(agents.endswith("- Use metric units.\n"))
        self.assertEqual(agents.count("## Project Rules"), 1)

    def test_existing_agents_md_gets_no_heading(self) -> None:
        proj = self.project(files={"AGENTS.md": "# House rules\n\nBe kind.\n"})
        self.assertEqual(self.install(proj).returncode, 0)
        agents = (proj / "AGENTS.md").read_text()
        self.assertTrue(agents.startswith("# House rules\n\nBe kind.\n"))
        self.assertNotIn("## Project Rules", agents)

    def test_legacy_file_with_rules_keeps_its_pointer_and_is_never_changed(self) -> None:
        proj = self.project(files={self.LEGACY: "Use metric units.\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertRegex(res.stdout, rf"note\s+{self.LEGACY}.*move them into AGENTS.md")
        self.assertEqual((proj / self.LEGACY).read_text(), "Use metric units.\n")
        self.assertIn(f"@{self.LEGACY}", (proj / "CLAUDE.md").read_text())
        rule = (proj / self.POINTER).read_text()
        self.assertIn(f"`{self.LEGACY}`", rule)
        # Antigravity drops a rule file that does not open with trigger frontmatter.
        self.assertTrue(rule.startswith("---\ntrigger: always_on\n"), rule[:60])
        self.assertEqual(self.install(proj, "--check").returncode, 0)

        # Text written after the install is never committed by the installer.
        (proj / self.LEGACY).write_text("Use metric units.\nPrefer tabs.\n")
        self.edit_source("instructions/COMMENTING.md", "## 1.", "## 1. (revised)")
        self.commit_source("v2")
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(git(proj, "show", f"HEAD:{self.LEGACY}"), "Use metric units.\n")
        self.assertEqual((proj / self.LEGACY).read_text(), "Use metric units.\nPrefer tabs.\n")

    def test_bare_legacy_import_from_an_earlier_install_is_removed(self) -> None:
        # An earlier installer wrote both import lines bare, with no markers around them.
        bare = f"@AGENTS.md\n@{self.LEGACY}\n\nNotes.\n"
        gone = self.project("gone", {"CLAUDE.md": bare})
        self.assertEqual(self.install(gone).returncode, 0)
        self.assertEqual((gone / "CLAUDE.md").read_text(), imports("@AGENTS.md") + "\nNotes.\n")
        # While the legacy file still holds rules, its import is kept, inside the markers.
        kept = self.project("kept", {"CLAUDE.md": bare, self.LEGACY: "Use metric units.\n"})
        self.assertEqual(self.install(kept).returncode, 0)
        self.assertEqual((kept / "CLAUDE.md").read_text(),
                         imports("@AGENTS.md", f"@{self.LEGACY}") + "\nNotes.\n")

    def test_legacy_setup_is_removed_once_the_file_is_empty_or_gone(self) -> None:
        for how in ("emptied", "deleted"):
            with self.subTest(how=how):
                proj = self.project(how, {self.LEGACY: "Use metric units.\n", "CLAUDE.md": "Notes.\n"})
                self.assertEqual(self.install(proj).returncode, 0)
                self.assertEqual((proj / "CLAUDE.md").read_text(),
                                 imports("@AGENTS.md", f"@{self.LEGACY}") + "\nNotes.\n")
                if how == "emptied":
                    (proj / self.LEGACY).write_text("")
                else:
                    (proj / self.LEGACY).unlink()
                git(proj, "add", "-A")
                git(proj, "commit", "-qm", "rules moved into AGENTS.md")
                res = self.install(proj)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertFalse((proj / self.LEGACY).exists())
                self.assertFalse((proj / self.POINTER).exists())
                self.assertEqual((proj / "CLAUDE.md").read_text(), imports("@AGENTS.md") + "\nNotes.\n")
                self.assertEqual(git(proj, "status", "--porcelain"), "")
                self.assertEqual(self.install(proj, "--check").returncode, 0)

    def test_with_jim_installs_the_personal_defaults_and_is_remembered(self) -> None:
        proj = self.project(files={"CLAUDE.md": "@AGENTS.md\n\nNotes.\n"})
        self.assertEqual(self.install(proj, "--with-jim").returncode, 0)
        self.assertEqual((proj / ".agents/rules/jim-defaults.md").read_bytes(),
                         as_installed(".agents/rules/jim-defaults.md", self.source / "instructions/rules/jim-defaults.md"))
        self.assertEqual((proj / "CLAUDE.md").read_text(),
                         imports("@AGENTS.md", "@.agents/rules/jim-defaults.md") + "\nNotes.\n")
        self.assertEqual(git(proj, "status", "--porcelain"), "")
        self.edit_source("instructions/rules/jim-defaults.md", "Teach me terms of art", "Teach me the terms of art")
        self.commit_source("v2")
        self.assertEqual(self.install(proj).returncode, 0)        # no flag: remembered
        self.assertIn("Teach me the terms of art", (proj / ".agents/rules/jim-defaults.md").read_text())
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(snapshot(proj), before)


class TestExtensionTables(InstallTestCase):
    """The README's claim that one table entry in install.py adds a linter or a harness."""

    def test_one_lint_config_entry_supports_a_new_language(self) -> None:
        (self.source / "instructions/lint/godoc-lint.yml").write_text("rules: [exported]\n")
        self.edit_source("install.py", "LINT_CONFIGS = (\n",
                         'LINT_CONFIGS = (\n    LintConfig("Go", (".go",), "godoc-lint.yml", '
                         '".godoc-lint.yml", rivals=(".godoc-lint.yml",)),\n')
        self.commit_source("add Go")
        fresh = self.project("fresh", {"main.go": "package main\n"})
        res = self.install(fresh)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        config = (fresh / ".godoc-lint.yml").read_text()
        self.assertTrue(config.startswith("# dexiotites:managed. "), config)
        self.assertTrue(config.endswith("#   skill.\nrules: [exported]\n"), config)
        self.assertIn(".godoc-lint.yml", json.loads((fresh / ".dexiotites.json").read_text())["files"])
        before = snapshot(fresh)
        self.assertEqual(self.install(fresh).returncode, 0)
        self.assertEqual(snapshot(fresh), before)

        own = self.project("own", {"main.go": "package main\n", ".godoc-lint.yml": "rules: []\n"})
        res = self.install(own)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((own / ".godoc-lint.yml").read_text(), "rules: []\n")
        self.assertIn("Go: existing linter config", res.stdout)

        rust_only = self.project("rust-only")
        self.assertEqual(self.install(rust_only).returncode, 0)
        self.assertFalse((rust_only / ".godoc-lint.yml").exists())

    def test_one_harness_entry_supports_a_new_harness(self) -> None:
        self.edit_source("install.py", "HARNESSES = (\n",
                         'HARNESSES = (\n'
                         '    Harness("Importer", rules_file="IMPORTER.md", import_format="!include {path}", '
                         'skills_dir=".importer/tools/skills"),\n'
                         '    Harness("Linker", rules_file=".linker/RULES.md"),\n')
        self.commit_source("add two harnesses")
        proj = self.project(files={"Cargo.toml": CARGO, "src/main.rs": "fn main() {}\n",
                                   "IMPORTER.md": "House rules.\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        # A harness with an import syntax: the line is added, existing content kept, skills linked.
        self.assertEqual((proj / "IMPORTER.md").read_text(), imports("!include AGENTS.md") + "\nHouse rules.\n")
        self.assertEqual(link_text(proj / ".importer/tools/skills/annotate-code"),
                         "../../../.agents/skills/annotate-code")
        self.assertTrue((proj / ".importer/tools/skills/annotate-code/SKILL.md").is_file())
        # A harness without one: its rules file is a symlink that resolves to AGENTS.md.
        self.assertEqual(link_text(proj / ".linker/RULES.md"), "../AGENTS.md")
        self.assertIn(MARK, (proj / ".linker/RULES.md").read_text())
        # Claude Code's entry still works alongside them.
        self.assertEqual((proj / "CLAUDE.md").read_text(), imports("@AGENTS.md"))
        before = snapshot(proj)
        self.assertEqual(self.install(proj).returncode, 0)
        self.assertEqual(snapshot(proj), before)

    def test_rules_file_in_the_way_of_a_symlink_is_left_alone(self) -> None:
        self.edit_source("install.py", "HARNESSES = (\n",
                         'HARNESSES = (\n    Harness("Linker", rules_file="RULES.md"),\n')
        self.commit_source("add a harness")
        proj = self.project(files={"RULES.md": "Our own rules.\n"})
        res = self.install(proj)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual((proj / "RULES.md").read_text(), "Our own rules.\n")
        self.assertIn("Linker will not load the commenting rules", res.stdout)


if __name__ == "__main__":
    unittest.main()
