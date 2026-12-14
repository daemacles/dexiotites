"""Repository-wide structural and hygiene checks for `dexiotites`.

Acts as the mechanical oracle paired with `MAINTENANCE.md`, verifying invariants
across all skills, their scripts, documentation tables, and tracked text files
so lower-tier models cannot introduce structural drift.
"""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = REPO_ROOT / "skills"
LINT_DIR = REPO_ROOT / "instructions" / "lint"
CHECKER_DIR = SKILLS_DIR / "annotate-code" / "scripts"

# A script a SKILL.md names by its path inside the skill folder, as in `scripts/tool.py`.
SCRIPT_NAMED_RE = re.compile(r"(?<![\w/.-])scripts/([\w-]+\.py)\b")


def _logical_lines(text: str) -> list[str]:
    """Join the wrapped lines of each paragraph and list item into one line.

    The Markdown in this repo is wrapped at 80 columns, so a sentence may run over several
    lines. Tests that look for two things "on the same line" mean the same paragraph or list
    item. Headings, table rows, HTML lines, fences and blank lines stay lines of their own.
    """
    alone = ("#", "|", "<", "```", "~~~", "---")
    out: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        joins = (out and stripped and out[-1].strip()
                 and not stripped.startswith(alone) and not out[-1].lstrip().startswith(alone)
                 and not re.match(r"\s*([-*+]|\d+[.)])\s", line))
        if joins:
            out[-1] += " " + stripped
        else:
            out.append(line)
    return out


def _parse_frontmatter(text: str) -> dict[str, str] | None:
    """Parse top-level YAML `key: value` strings (including `>-`/`|` blocks) from `SKILL.md`.

    Args:
        text: Full UTF-8 contents of a `SKILL.md` file.

    Returns:
        Mapping of frontmatter keys to stripped string values, or `None` if the file
        does not open with a `--- ... ---` YAML frontmatter block.
    """
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---\n", 4)
    if end < 0:
        return None

    fields: dict[str, str] = {}
    current_key: str | None = None
    block_lines: list[str] = []

    def flush_block() -> None:
        nonlocal current_key
        if current_key is not None and block_lines:
            fields[current_key] = " ".join(line.strip() for line in block_lines if line.strip())
            block_lines.clear()
            current_key = None

    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        if line[0] in (" ", "\t") and current_key is not None:
            block_lines.append(line)
            continue
        flush_block()
        if ":" not in line:
            continue
        key, raw_val = line.split(":", 1)
        key = key.strip()
        val = raw_val.strip()
        if val in ("", ">", ">-", "|", "|-"):
            current_key = key
        else:
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
                val = val[1:-1]
            fields[key] = val

    flush_block()
    return fields


class TestRepoHygiene(unittest.TestCase):
    """Enforces mechanical repository invariants across `skills/`, `instructions/`, and root docs."""

    def test_every_skill_has_valid_frontmatter(self) -> None:
        skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
        self.assertGreater(len(skill_dirs), 0, "Expected at least one skill in skills/")
        for skill_dir in skill_dirs:
            skill_md = skill_dir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md in {skill_dir.name}")
            fm = _parse_frontmatter(skill_md.read_text(encoding="utf-8"))
            self.assertIsNotNone(fm, f"{skill_md} must start with YAML frontmatter (--- ... ---)")
            assert fm is not None
            self.assertEqual(
                fm.get("name"),
                skill_dir.name,
                f"{skill_md}: frontmatter name {fm.get('name')!r} must match directory {skill_dir.name!r}",
            )
            desc = fm.get("description", "")
            self.assertGreaterEqual(
                len(desc),
                20,
                f"{skill_md}: frontmatter description is missing or too short",
            )

    def test_scripts_are_files_and_never_text_inside_a_skill(self) -> None:
        # A script copied into SKILL.md is read into the agent's context on every use of the
        # skill. As a file it is run without being read.
        for skill_md in sorted(SKILLS_DIR.glob("*/SKILL.md")):
            text = skill_md.read_text(encoding="utf-8")
            self.assertNotIn(
                "<!-- embedded-file:", text,
                f"{skill_md} embeds a file; keep it in the skill's scripts/ folder instead",
            )
            self.assertIsNone(
                re.search(r"^```python\n#!", text, re.MULTILINE),
                f"{skill_md} holds a whole script in a code block; keep it in scripts/ instead",
            )
            for name in sorted(set(SCRIPT_NAMED_RE.findall(text))):
                if (LINT_DIR / name).is_file():
                    continue        # a gate script the installer puts in the project's scripts/
                self.assertTrue(
                    (skill_md.parent / "scripts" / name).is_file(),
                    f"{skill_md} names scripts/{name}, which is not in {skill_md.parent / 'scripts'}",
                )

        # Every `#!` script anywhere under skills/ must be executable.
        for path in sorted(SKILLS_DIR.rglob("*")):
            if path.is_file() and not path.is_symlink():
                raw = path.read_bytes()
                if raw.startswith(b"#!"):
                    self.assertTrue(
                        path.stat().st_mode & 0o111,
                        f"Script with shebang lacks +x permission: {path}",
                    )

    def test_no_pycache_or_bytecode_inside_skills(self) -> None:
        bad = [
            p
            for p in SKILLS_DIR.rglob("*")
            if p.name == "__pycache__" or p.suffix in {".pyc", ".pyo"}
        ]
        self.assertEqual(bad, [], f"Bytecode artifacts must not exist inside skills/: {bad}")

    def test_readme_skills_tables_match_skills_directory(self) -> None:
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        skills_section = readme.split("\n## Skills\n", 1)[1]
        listed_in_readme = set(re.findall(r"^\|\s*`([a-z0-9-]+)`\s*\|", skills_section, re.MULTILINE))
        actual_skill_dirs = {p.name for p in SKILLS_DIR.iterdir() if p.is_dir()}
        self.assertEqual(
            listed_in_readme,
            actual_skill_dirs,
            "Skills listed under `## Skills` in README.md must match `skills/*/` directories",
        )

    def test_readme_personal_table_matches_the_installer(self) -> None:
        """The README's personal-skills table lists exactly the skills `--with-jim` installs.

        The installer reads `SKILL_RULES`; a reader of the README reads the table. When they
        disagree, a user gets skills the README told them were for the maintainer only.
        """
        sys.path.insert(0, str(REPO_ROOT))
        try:
            import install
        finally:
            sys.path.remove(str(REPO_ROOT))
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        personal_section = readme.split("\n### Personal workflow", 1)[1].split("\n### ", 1)[0]
        listed = set(re.findall(r"^\|\s*`([a-z0-9-]+)`\s*\|", personal_section, re.MULTILINE))
        self.assertEqual(listed, {n for n, r in install.SKILL_RULES.items() if r.personal})

    def test_readme_skills_tables_list_external_requirements(self) -> None:
        """Every README skills table has a filled-in External requirements column.

        The dependency audit in MAINTENANCE.md §1 has authors list each skill's connectors,
        CLI tools and external skills in that column.
        """
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        skills_section = readme.split("\n## Skills\n", 1)[1].split("\n## ", 1)[0]
        headers = re.findall(r"^\|\s*Skill\s*\|.*$", skills_section, re.MULTILINE)
        self.assertTrue(headers, "No skills table found under `## Skills` in README.md")
        for header in headers:
            self.assertEqual(
                [c.strip() for c in header.strip().strip("|").split("|")],
                ["Skill", "What it does", "External requirements"],
                f"Skills table needs an External requirements column: {header}",
            )
        for row in re.findall(r"^\|\s*`[a-z0-9-]+`\s*\|.*$", skills_section, re.MULTILINE):
            cells = [c.strip() for c in row.strip().strip("|").split("|")]
            self.assertEqual(len(cells), 3, f"Skills table row needs exactly 3 cells: {row}")
            self.assertTrue(all(cells), f"Skills table row has an empty cell: {row}")

    def test_all_text_files_end_with_newline_and_json_parses(self) -> None:
        tracked = subprocess.run(
            ["git", "--no-optional-locks", "ls-files"],
            cwd=REPO_ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.splitlines()
        candidates = {REPO_ROOT / rel for rel in tracked}
        for folder in ("instructions", "skills", "tests", ".agents"):
            candidates.update((REPO_ROOT / folder).rglob("*"))
        for doc in ("AGENTS.md", "CLAUDE.md", "MAINTENANCE.md", "README.md", ".gitignore"):
            candidates.add(REPO_ROOT / doc)

        for path in sorted(candidates):
            if "__pycache__" in path.parts or not path.exists():
                continue
            if path.is_dir() or path.is_symlink() or path.name == ".gitkeep":
                continue
            data = path.read_bytes()
            if data:
                self.assertTrue(
                    data.endswith(b"\n"),
                    f"File missing trailing newline: {path.relative_to(REPO_ROOT)}",
                )
            if path.suffix == ".json":
                try:
                    json.loads(data.decode("utf-8"))
                except json.JSONDecodeError as exc:
                    self.fail(f"Invalid JSON in {path.relative_to(REPO_ROOT)}: {exc}")


    def test_guide_parts_for_an_installer_option(self) -> None:
        """A `with` block is kept only when its option is on, and its option must be known."""
        install = self._install()
        text = "a\n<!-- dexiotites:with bug-lints -->\nb\n<!-- dexiotites:end-with -->\nc\n"
        self.assertEqual(install.compile_guide(text, ["Other"]), "a\nc\n")
        self.assertEqual(install.compile_guide(text, ["Other"], options=("bug-lints",)), "a\nb\nc\n")
        for broken in (text.replace("bug-lints", "nonsense"), text.replace("<!-- dexiotites:end-with -->\n", ""),
                       text.replace("end-with", "end-only")):
            with self.assertRaises(install.InstallError):
                install.compile_guide(broken, ["Other"], options=("bug-lints",))
        guide = (REPO_ROOT / "instructions" / "SOFTWARE-ENGINEERING.md").read_text(encoding="utf-8")
        self.assertIn("check_bug_patterns.py", install.compile_guide(guide, ["Other"], options=("bug-lints",)))
        self.assertNotIn("check_bug_patterns.py", install.compile_guide(guide, ["Other"]))

    def test_mutation_audit_runs_every_test_module(self) -> None:
        """A test module the audit does not list is never run against a mutant."""
        audit = (REPO_ROOT / "tests" / "mutation_audit.py").read_text(encoding="utf-8")
        listed = re.search(r"^MODULES = \[(.*?)\]", audit, re.MULTILINE | re.DOTALL)
        self.assertIsNotNone(listed)
        modules = set(re.findall(r'"(test_\w+)"', listed.group(1)))
        self.assertEqual(modules, {path.stem for path in (REPO_ROOT / "tests").glob("test_*.py")})

    def test_checker_languages_are_documented_everywhere(self) -> None:
        """Every extension the checker supports appears wherever supported types are listed."""
        sys.path.insert(0, str(CHECKER_DIR))
        try:
            import comment_diff_check as cdc
        finally:
            sys.path.remove(str(CHECKER_DIR))
        supported = sorted(cdc.C_LIKE | cdc.LUA | cdc.CPP | cdc.JS | {".py"})
        for ext in supported:
            self.assertIsNotNone(cdc.code_only("x" + ext, ""), f"code_only does not handle {ext}")
        places = {
            "README.md": (REPO_ROOT / "README.md").read_text(encoding="utf-8"),
            "skills/annotate-code/SKILL.md": (SKILLS_DIR / "annotate-code" / "SKILL.md").read_text(encoding="utf-8"),
        }
        for name, text in places.items():
            for ext in supported:
                self.assertIn(f"`{ext}`", text, f"{name} does not list supported extension {ext}")

    # Files in instructions/lint/ that enforce a guide other than COMMENTING.md.
    LINT_FILE_GUIDES = {"check_portable_paths.py": "SOFTWARE-ENGINEERING.md",
                        "check_markdown_width.py": "SOFTWARE-ENGINEERING.md",
                        "check_bug_patterns.py": "SOFTWARE-ENGINEERING.md",
                        "check_prose_load.py": "WRITING.md"}

    def test_lint_configs_are_documented_and_tested(self) -> None:
        """Each file in instructions/lint/ is referenced by the README, its guide, and the lint tests.

        A file's guide is COMMENTING.md unless `LINT_FILE_GUIDES` names another.
        """
        configs = sorted(p.name for p in LINT_DIR.iterdir() if p.is_file())
        self.assertGreater(len(configs), 0)
        for cfg in configs:
            guide = self.LINT_FILE_GUIDES.get(cfg, "COMMENTING.md")
            for rel in ("README.md", f"instructions/{guide}", "tests/test_lint_configs.py"):
                text = (REPO_ROOT / rel).read_text(encoding="utf-8")
                self.assertIn(cfg, text, f"{rel} does not mention instructions/lint/{cfg}")

    def test_toml_files_parse(self) -> None:
        """The shipped TOML configs parse. Skipped where Python has no TOML parser."""
        try:
            import tomllib
        except ImportError:
            self.skipTest("tomllib needs Python 3.11+")
        for path in [*LINT_DIR.glob("*.toml"), REPO_ROOT / "ruff.toml"]:
            with path.open("rb") as f:
                tomllib.load(f)

    @unittest.skipUnless(shutil.which("ruff"), "ruff not available")
    def test_repo_python_passes_its_own_doc_linter(self) -> None:
        """This repo's Python meets the same docstring gate it ships to projects."""
        res = subprocess.run(["ruff", "check", "--no-cache", "--select", "D", "."], cwd=REPO_ROOT,
                             capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def _install(self):
        """Import the installer module from the repository root."""
        sys.path.insert(0, str(REPO_ROOT))
        try:
            import install
        finally:
            sys.path.remove(str(REPO_ROOT))
        return install

    def test_guide_compiler_keeps_and_drops_the_right_lines(self) -> None:
        """`compile_guide` keeps a language's lines only for that language, and keeps the rest."""
        install = self._install()
        master = "\n".join([
            "# Guide", "", "<!-- dexiotites:by-language -->", "- Kotlin: block comment.",
            "- Lua: dashes,", "  on two lines.", "- Other languages: whatever fits.", "- A plain item.",
            "<!-- dexiotites:end-by-language -->", "", "<!-- dexiotites:only Kotlin, Rust -->", "### Kotlin and Rust",
            "Shared text.", "<!-- dexiotites:end-only -->", "", "<!-- dexiotites:by-language -->",
            "| Language | Tool |", "|---|---|", "| Kotlin | detekt |", "| x | Lua |",
            "<!-- dexiotites:end-by-language -->", "", "Always.", ""])
        lua = install.compile_guide(master, ["Lua"])
        self.assertEqual(lua, "\n".join([
            "# Guide", "", "- Lua: dashes,", "  on two lines.", "- A plain item.", "",
            "| Language | Tool |", "|---|---|", "| x | Lua |", "", "Always.", ""]))
        both = install.compile_guide(master, ["Kotlin", "Other"])
        self.assertIn("### Kotlin and Rust\nShared text.", both)
        self.assertIn("- Other languages: whatever fits.", both)
        self.assertNotIn("Lua", both)
        self.assertNotIn("dexiotites:", both)
        for broken in ("<!-- dexiotites:only Cobol -->\nx\n<!-- dexiotites:end-only -->",
                       "<!-- dexiotites:only Lua -->\nx", "x\n<!-- dexiotites:end-only -->",
                       "<!-- dexiotites:only Lua -->\n<!-- dexiotites:by-language -->\n"
                       "<!-- dexiotites:end-by-language -->\n<!-- dexiotites:end-only -->",
                       "<!-- dexiotites:by-language -->\nx\n<!-- dexiotites:end-only -->"):
            with self.subTest(broken=broken), self.assertRaises(install.InstallError):
                install.compile_guide(broken, ["Lua"])

    def test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate(self) -> None:
        """Whatever a project's languages, the guide has the same numbered sections and wraps at 80.

        Other files cite the guide's sections by number, and the Markdown gate does not check
        installed files in a project, so both are checked here for every single language.
        """
        install = self._install()
        spec = importlib.util.spec_from_file_location("check_markdown_width", LINT_DIR / "check_markdown_width.py")
        width = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(width)
        names = [*install.LANGUAGES, install.OTHER]
        commenting = (REPO_ROOT / "instructions" / "COMMENTING.md").read_text(encoding="utf-8")
        self.assertIn(f"only {install.OTHER} -->", commenting, "no rules for other languages")
        for name in install.LANGUAGES:
            self.assertRegex(commenting, rf"(?m)^<!-- dexiotites:only {re.escape(name)} -->\n### {re.escape(name)}$",
                             f"COMMENTING.md has no marked part for {name}")
        for guide in (*install.CORE_GUIDES, *install.AGENTIC_GUIDES):
            master = (REPO_ROOT / "instructions" / guide).read_text(encoding="utf-8")
            headings = re.findall(r"^## \d+\. .*$", master, re.M)
            # Reading for the human maintainer stays in this repository, with a link in its place.
            self.assertRegex(master, r"(?m)^<!-- dexiotites:repo-only -->\n## .*\(for the human reader\)$")
            self.assertTrue(master.rstrip().endswith("<!-- dexiotites:end-repo-only -->"), guide)
            for chosen in ([name] for name in names):
                text = install.compile_guide(master, chosen, guide)
                self.assertEqual(re.findall(r"^## \d+\. .*$", text, re.M), headings, f"{guide} for {chosen}")
                self.assertNotIn("for the human reader)", text, f"{guide} installs reading meant for the maintainer")
                self.assertEqual(text.count(f"## Sources\n\n"), 1)
                self.assertIn(f"{install.SOURCE_URL}/blob/main/instructions/{guide}\n", text)
                self.assertTrue(text.endswith("\n") and not text.endswith("\n\n"))
                self.assertEqual(width.check_text(text, guide), [], f"{guide} for {chosen}")
                others = [n for n in install.LANGUAGES if n not in chosen]
                self.assertEqual([n for n in map(re.escape, others)
                                  if re.search(rf"(?m)^### {n}$|^\| {n} \||^- {n}:", text)], [],
                                 f"{guide} for {chosen} still holds another language's part")
            everything = install.compile_guide(master, names, guide, references=True,
                                               options=tuple(install.GUIDE_OPTIONS))
            self.assertEqual(everything.split(), re.sub(r"<!-- dexiotites:[^>]*-->", "", master).split())
            self.assertNotIn("## Sources", everything)

    def test_gate_script_knows_the_same_languages_as_the_installer(self) -> None:
        """`check_portable_paths.py` carries copies of three installer tables; they must match."""
        install = self._install()
        spec = importlib.util.spec_from_file_location("check_portable_paths", LINT_DIR / "check_portable_paths.py")
        gate = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(gate)
        self.assertEqual(gate.LANGUAGES, install.LANGUAGES)
        self.assertEqual(gate.OTHER_SUFFIXES, install.OTHER_SUFFIXES)
        self.assertEqual(gate.SKIP_DIRS, install.SKIP_DIRS)
        for name, suffixes in install.LANGUAGES.items():
            self.assertFalse(set(suffixes) & set(install.OTHER_SUFFIXES), f"{name}'s suffixes are also in OTHER_SUFFIXES")

    def test_projects_are_told_how_to_report_upstream(self) -> None:
        """Every installed thing an agent must not edit says where a fault in it is reported.

        The `dex-new-issue` skill holds the steps, because a skill's description stays in an
        agent's context where a guide read long ago does not. The skill names this
        repository, gives the command that works in a cloud session as well as the usual
        one, and matches the issue template's fields. The guide's section 12 keeps the
        standing rule and names the skill.
        """
        guide = " ".join(_logical_lines((REPO_ROOT / "instructions" / "SOFTWARE-ENGINEERING.md")
                                        .read_text(encoding="utf-8").split("\n## 12.", 1)[1].split("\n## ", 1)[0]))
        self.assertIn("Do not edit those copies", guide)
        self.assertIn("`dex-new-issue` skill", guide)
        self.assertIn("Ask before filing", guide)
        skill = (SKILLS_DIR / "dex-new-issue" / "SKILL.md").read_text(encoding="utf-8")
        repo = "daemacles/dexiotites"
        self.assertIn(f"gh issue create -R {repo} ", skill)
        self.assertIn(f"gh api repos/{repo}/issues ", skill)
        self.assertIn("stop and wait for the user's reply", " ".join(skill.split()))
        for field in ("Installed commit", "What was observed", "What was expected", "Suggestion"):
            self.assertIn(field, skill, f"the skill does not name the template's field {field!r}")
        template = (REPO_ROOT / ".github" / "ISSUE_TEMPLATE" / "report.md").read_text(encoding="utf-8")
        self.assertTrue(template.startswith("---\nname: "), "GitHub ignores a template without frontmatter")
        for field in ("Installed commit", "What was observed", "What was expected", "Suggestion"):
            self.assertIn(field, template)
        self.assertIn("public", template)
        pointer = "dex-new-issue skill"
        sys.path.insert(0, str(REPO_ROOT))
        try:
            import install
        finally:
            sys.path.pop(0)
        for script in sorted(LINT_DIR.glob("check_*.py")):
            self.assertIn(pointer, " ".join(script.read_text(encoding="utf-8").split()),
                          f"{script.name} does not say where to report a fault")
        self.assertIn(pointer, install.BEGIN, "the AGENTS.md block does not say where to report a fault")
        self.assertRegex(install.BEGIN, install.BEGIN_RE)

    def test_check_scripts_share_one_rule_for_installer_owned_files(self) -> None:
        """Every shipped check script leaves out installer-owned files, by the same function.

        Each script is installed as a single file, so the function is repeated in each. If
        the copies differed, one gate could fail a project on a file another gate exempts,
        and the project may not edit that file.
        """
        scripts = sorted(LINT_DIR.glob("check_*.py"))
        self.assertGreaterEqual(len(scripts), 3)
        copies = set()
        for script in scripts:
            text = script.read_text(encoding="utf-8")
            found = re.search(r"^def installed_files\(.*?(?=^def )", text, re.M | re.S)
            self.assertIsNotNone(found, f"{script.name} has no installed_files function")
            copies.add(found.group(0))
            self.assertRegex(text, r"\bowned = .*installed_files\(root\)|, owned = ",
                             f"{script.name} does not use installed_files when choosing files")
            self.assertRegex(text, r" in owned\b", f"{script.name} does not leave out installer-owned files")
        self.assertEqual(len(copies), 1, "installed_files differs between the check scripts")

    @unittest.skipUnless(shutil.which("ruff"), "ruff not available")
    def test_shipped_scripts_pass_ruff_as_a_project_would_run_it(self) -> None:
        """The gate scripts raise no ruff finding, under this repo's settings or ruff's defaults.

        Projects get these scripts as files they must not edit, and lint them with their own
        ruff. `--isolated` stands in for a project that has no ruff settings of its own.
        """
        for extra in ([], ["--isolated"]):
            res = subprocess.run(["ruff", "check", "--no-cache", *extra, "instructions/lint"],
                                 cwd=REPO_ROOT, capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"ruff check {' '.join(extra)}:\n{res.stdout}{res.stderr}")

    # ---- cross-file references: an edit in one file must not silently invalidate another ----

    # COMMENTING.md section numbers that other files cite, with a word each title must contain.
    # Citations live in annotate-code's SKILL.md, the AGENTS.md section, the lint config
    # headers, README.md and MAINTENANCE.md, and in every project that installed them.
    GUIDE_SECTIONS = {2: "Required", 3: "Prohibited", 4: "Rationale", 5: "Keeping comments true",
                      6: "Language specifics", 8: "linters", 9: "Retrofitting", 10: "Voice"}
    GUIDE_CITERS = ("skills/annotate-code/SKILL.md", "instructions/AGENTS-commenting-section.md",
                    "instructions/lint/detekt-comments.yml", "instructions/lint/ruff-docstrings.toml",
                    "instructions/lint/rust-cargo-lints.toml", "README.md", "MAINTENANCE.md")

    def test_guide_section_numbers_keep_their_meaning(self) -> None:
        """Sections of COMMENTING.md cited by number elsewhere still exist under that number."""
        guide = (REPO_ROOT / "instructions" / "COMMENTING.md").read_text(encoding="utf-8")
        titles = {int(n): t for n, t in re.findall(r"^## (\d+)\. (.+)$", guide, re.MULTILINE)}
        for number, word in self.GUIDE_SECTIONS.items():
            self.assertIn(number, titles, f"COMMENTING.md has no section {number}")
            self.assertIn(word.lower(), titles[number].lower(),
                          f"COMMENTING.md section {number} is now '{titles[number]}', but other files "
                          f"cite section {number} as the one about '{word}'. Add new sections at the "
                          f"end, or update every citation and GUIDE_SECTIONS.")
        cite = re.compile(r"(?:COMMENTING\.md`? (?:§|section )|guide's section |[( ]section |COMMENTING\.md` §)(\d+)")
        for rel in self.GUIDE_CITERS:
            text = (REPO_ROOT / rel).read_text(encoding="utf-8")
            if rel in ("README.md", "MAINTENANCE.md"):       # these also cite their own sections
                text = "\n".join(line for line in text.splitlines() if "COMMENTING.md" in line)
            for number in map(int, cite.findall(text)):
                self.assertIn(number, self.GUIDE_SECTIONS,
                              f"{rel} cites COMMENTING.md section {number}; add it to GUIDE_SECTIONS")

    # The engineering guides: file, the section template that cites it, and a word that each
    # numbered section's title must keep. The templates are installed into every project's
    # AGENTS.md, so a renumbered guide would leave stale citations there.
    ENGINEERING_GUIDES = {
        "SOFTWARE-ENGINEERING.md": {1: "Who this is for", 2: "Checks decide", 3: "Fix the cause",
                                    4: "Stay inside", 5: "truth in files", 6: "portable",
                                    7: "defect escapes", 8: "Human acceptance", 9: "Enforcement",
                                    10: "numbers", 11: "Markdown", 12: "upstream"},
        "AGENTIC-ENGINEERING.md": {1: "Premises", 2: "Specifications", 3: "Architecture",
                                   4: "Verification", 5: "Defect Escape", 6: "Prohibited", 7: "Numbers"},
        "AGENT-HARNESSES.md": {1: "Audit the Harness", 2: "Ergonomics", 3: "Telemetry",
                               4: "Standing-Rule", 5: "Benchmarking", 6: "Numbers"},
    }
    ENGINEERING_CITERS = ("AGENTS-engineering-section.md", "AGENTS-agentic-section.md",
                          "SOFTWARE-ENGINEERING.md", "AGENTIC-ENGINEERING.md", "AGENT-HARNESSES.md",
                          "lint/check_portable_paths.py", "lint/check_markdown_width.py")

    def test_engineering_guide_sections_keep_their_meaning(self) -> None:
        """Every section an engineering text cites by number exists, under the same subject.

        A citation is `§N`, `§N.M` or `section N`. Inside a guide, it belongs to the guide named
        earlier in the same paragraph or list item, or to the guide itself. In any other file, it belongs to the
        guide named most recently before it.
        """
        instructions = REPO_ROOT / "instructions"
        headings = {}
        for guide, expected in self.ENGINEERING_GUIDES.items():
            text = (instructions / guide).read_text(encoding="utf-8")
            titles = {int(n): t for n, t in re.findall(r"^## (\d+)\. (.+)$", text, re.MULTILINE)}
            self.assertEqual(sorted(titles), sorted(expected), f"{guide}: numbered sections changed")
            for number, word in expected.items():
                self.assertIn(word.lower(), titles[number].lower(),
                              f"{guide} section {number} is now '{titles[number]}', but it is cited "
                              f"as the one about '{word}'. Add new sections at the end.")
            headings[guide] = set(map(str, titles)) | set(re.findall(r"^### (\d+\.\d+) ", text, re.MULTILINE))
        token = re.compile(r"(" + "|".join(map(re.escape, headings)) + r")|§(\d+(?:\.\d+)?)|[Ss]ection (\d+)\b")
        for rel in self.ENGINEERING_CITERS:
            current = None
            cited = 0
            for line in _logical_lines((instructions / rel).read_text(encoding="utf-8")):
                if rel in headings:
                    current = rel
                for guide, para, word in token.findall(line):
                    if guide:
                        current = guide
                        continue
                    self.assertIsNotNone(current, f"{rel} cites a section before naming a guide")
                    self.assertIn(para or word, headings[current],
                                  f"{rel} cites {current} §{para or word}: {line.strip()[:80]}")
                    cited += 1
            if rel.startswith("AGENTS-"):
                self.assertGreaterEqual(cited, 7, f"{rel} should cite a guide section for each rule")

    def test_rule_files_declare_a_trigger_antigravity_accepts(self) -> None:
        """Every shipped rule file starts with frontmatter naming a valid trigger.

        Antigravity silently discards a file in `.agents/rules/` without one. The rules are
        from https://antigravity.google/docs/rules/: `trigger` is one of four snake_case
        values; `model_decision` needs a `description`; `glob` needs `globs`; a file over
        24,000 bytes is truncated.
        """
        rule_files = sorted((REPO_ROOT / "instructions" / "rules").glob("*.md"))
        self.assertGreater(len(rule_files), 0)
        for path in rule_files:
            text = path.read_text(encoding="utf-8")
            fm = _parse_frontmatter(text)
            self.assertIsNotNone(fm, f"{path.name} must start with YAML frontmatter (--- ... ---)")
            assert fm is not None
            trigger = fm.get("trigger")
            self.assertIn(trigger, ("always_on", "model_decision", "glob", "manual"),
                          f"{path.name}: trigger {trigger!r} is not one Antigravity accepts")
            self.assertGreaterEqual(len(fm.get("description", "")), 20,
                                    f"{path.name}: a description is required for model_decision "
                                    "and is the fallback text for always_on")
            if trigger == "glob":
                self.assertTrue(fm.get("globs") or fm.get("glob"), f"{path.name}: a glob rule needs globs")
            self.assertLess(len(text.encode("utf-8")), 24_000, f"{path.name} would be truncated")
            body = text.split("\n---\n", 1)[1]
            self.assertTrue(body.strip(), f"{path.name} has frontmatter and no rule")

    def test_agents_sections_stay_short_and_say_when_to_read_the_guide(self) -> None:
        """Each section installed into AGENTS.md has a read trigger and at most eight rules.

        The sections are loaded in every session of every project. A long one costs adherence
        to all of its rules, so a new rule has to displace an old one.
        """
        install = self._install()
        for path in sorted((REPO_ROOT / "instructions").glob("AGENTS-*-section.md")):
            # As installed, with every option off and with every option on: an option may
            # add words to a rule, never a rule.
            for options in ((), tuple(install.GUIDE_OPTIONS)):
                text = install.compile_guide(path.read_text(encoding="utf-8"), [], path.name, options=options)
                self.assertNotIn("dexiotites:", text)
                lines = _logical_lines(text)
                self.assertTrue(lines[0].startswith("## "), f"{path.name} must start with an H2 heading")
                self.assertRegex(lines[1], r"\bRead\b.*\bbefore\b",
                                 f"{path.name}: line 2 must say when to read the guide")
                rules = [line for line in lines if line.startswith("- ")]
                self.assertLessEqual(len(rules), 8, f"{path.name} has {len(rules)} rules; the limit is 8")
                self.assertEqual(len(rules), len(lines) - 2,
                                 f"{path.name}: everything after the opening paragraph is a rule")

    def test_engineering_gate_command_agrees_everywhere(self) -> None:
        """Each gate command of SOFTWARE-ENGINEERING.md section 9 is the one every other text gives."""
        instructions = REPO_ROOT / "instructions"
        guide = (instructions / "SOFTWARE-ENGINEERING.md").read_text(encoding="utf-8")
        section = guide.split("\n## 9.", 1)[1].split("\n## ", 1)[0]
        commands = re.findall(r"\| `(python3 scripts/(\S+) \.)` \|", section)
        self.assertEqual(len(commands), 2, "section 9 should give exactly two gate commands")
        for command, script in commands:
            self.assertTrue((LINT_DIR / script).is_file(), f"section 9 names {script}, which is not shipped")
            for rel in ("README.md", "AGENTS.md", "instructions/AGENTS-engineering-section.md"):
                text = " ".join(_logical_lines((REPO_ROOT / rel).read_text(encoding="utf-8")))
                if rel == "AGENTS.md":      # this repo runs its own copy, which is not under scripts/
                    text = text.replace("instructions/lint/", "scripts/")
                self.assertIn(command, text, f"{rel} gives a different command for {script}")
            usage = (LINT_DIR / script).read_text(encoding="utf-8")
            self.assertIn(f"python3 scripts/{script} ", usage, f"{script} documents a different path")

    def test_repo_passes_its_own_engineering_gate(self) -> None:
        """This repo's tracked files meet the two engineering gates it ships to projects."""
        for script in ("check_portable_paths.py", "check_markdown_width.py"):
            res = subprocess.run([sys.executable, str(LINT_DIR / script), "."],
                                 cwd=REPO_ROOT, capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, f"{script}:\n{res.stdout}{res.stderr}")

    def test_installed_guides_do_not_point_into_this_repo(self) -> None:
        """A guide or section installed into projects names files by their installed path."""
        for rel in ("SOFTWARE-ENGINEERING.md", "AGENTIC-ENGINEERING.md", "AGENT-HARNESSES.md",
                    "AGENTS-engineering-section.md", "AGENTS-agentic-section.md"):
            text = (REPO_ROOT / "instructions" / rel).read_text(encoding="utf-8")
            self.assertNotIn("instructions/", text, f"{rel} names a path that exists only in dexiotites")
            for doc in re.findall(r"`docs/([A-Z-]+\.md)`", text):
                self.assertTrue(doc == "RETROSPECTIVE.md" or (REPO_ROOT / "instructions" / doc).is_file(),
                                f"{rel} names docs/{doc}, which the installer does not ship")

    def test_finish_gate_commands_agree_everywhere(self) -> None:
        """The gate commands in COMMENTING.md section 8 are the ones the README and configs give."""
        guide = (REPO_ROOT / "instructions" / "COMMENTING.md").read_text(encoding="utf-8")
        section = guide.split("\n## 8.", 1)[1].split("\n## ", 1)[0]
        rows = [line.split("|") for line in section.splitlines()
                if line.startswith("| ") and not line.startswith(("| Language", "|---"))]
        gates = {row[1].strip(): re.findall(r"`([^`]+)`", row[3]) for row in rows}
        self.assertEqual(sorted(gates), sorted(self._install().LANGUAGES))
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        headers = {"Rust": "rust-cargo-lints.toml", "Python": "ruff-docstrings.toml"}
        for language, commands in gates.items():
            self.assertTrue(commands, f"no gate command found for {language}")
            for command in commands:
                self.assertIn(command, readme, f"README.md gives a different {language} gate")
            if language in headers:
                header = (LINT_DIR / headers[language]).read_text(encoding="utf-8")
                self.assertIn(commands[0], header, f"{headers[language]} header gives a different gate")

    def test_repo_paths_named_in_docs_exist(self) -> None:
        """Backticked repo paths in the top-level docs and the installed texts point at real files."""
        docs = ["README.md", "AGENTS.md", "MAINTENANCE.md", "instructions/COMMENTING.md",
                "skills/sync-skills-repo/SKILL.md"]
        pattern = re.compile(r"`((?:instructions|skills|tests)/[A-Za-z0-9_./-]+|install\.py)`")
        for rel in docs:
            for path in pattern.findall((REPO_ROOT / rel).read_text(encoding="utf-8")):
                self.assertTrue((REPO_ROOT / path).exists(), f"{rel} names `{path}`, which does not exist")

    def test_readme_internal_links_resolve(self) -> None:
        """Every in-page link in README.md matches a heading, by GitHub's slug rules."""
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        slugs = set()
        for heading in re.findall(r"^#{1,6} (.+)$", readme, re.MULTILINE):
            slug = re.sub(r"[^a-z0-9 _-]", "", heading.strip().lower()).replace(" ", "-")
            slugs.add(slug)
        for anchor in re.findall(r"\]\(#([^)]+)\)", readme):
            self.assertIn(anchor, slugs, f"README.md links to #{anchor}, but no heading has that slug")

    def test_installer_can_find_what_it_installs(self) -> None:
        """The installer's markers and heading pattern match the texts it writes into projects."""
        sys.path.insert(0, str(REPO_ROOT))
        try:
            import install
        finally:
            sys.path.remove(str(REPO_ROOT))
        template = (REPO_ROOT / install.TEMPLATE).read_text(encoding="utf-8")
        self.assertRegex(template.splitlines()[0], install.HEADING_RE,
                         "the AGENTS.md section's heading no longer matches install.HEADING_RE, so "
                         "the installer could not find or migrate sections it installed earlier")
        self.assertEqual(len([ln for ln in template.splitlines() if re.match(r"#{1,6}\s", ln)]), 1,
                         "the AGENTS.md section must have exactly one heading (its first line)")
        self.assertRegex(install.BEGIN, install.BEGIN_RE)
        self.assertTrue(install.TOML_BEGIN.startswith("# dexiotites:begin doc lints"))
        self.assertTrue((SKILLS_DIR / install.CORE_SKILL / "SKILL.md").is_file(),
                        f"core skill {install.CORE_SKILL} is missing")
        folders = {p.name for p in SKILLS_DIR.iterdir() if (p / "SKILL.md").is_file()}
        self.assertEqual(set(install.SKILL_RULES), folders,
                         "install.SKILL_RULES needs one entry per skill folder: decide whether the "
                         "skill is personal and which Claude-only tools it needs")
        self.assertEqual(install.SKILL_RULES[install.CORE_SKILL].needs, "",
                         "the core skill must work in any agent")
        for name, rule in install.SKILL_RULES.items():
            if rule.personal:
                self.assertTrue(rule.needs, f"{name} is personal, so it should say what it needs")
        readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
        for cfg in install.LINT_CONFIGS:
            self.assertTrue((LINT_DIR / cfg.template).is_file(), f"LINT_CONFIGS names missing {cfg.template}")
            self.assertIn(f"`{cfg.dest}`", readme, f"README.md does not say where {cfg.template} is installed")
        for harness in install.HARNESSES:
            self.assertIn(harness.name, readme, f"README.md does not mention the {harness.name} harness")
        lints = (LINT_DIR / "rust-cargo-lints.toml").read_text(encoding="utf-8")
        self.assertRegex(lints, install.LINTS_TABLE_RE)
        self.assertNotIn("# dexiotites:", lints)


if __name__ == "__main__":
    unittest.main()
