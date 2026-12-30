#!/usr/bin/env python3
"""Check that the test suite notices the mistakes it exists to prevent.

This is mutation testing: break the code on purpose and see whether a test fails.

Each entry in `MUTATIONS` plants one fault in a scratch copy of this repository: either a
safety rule removed from `install.py`, or an edit to one file that leaves another file out of
step with it. The suite is then run on the copy. A fault the suite fails on is CAUGHT; one it
passes on SURVIVED, which means a test is missing or too weak. Faults marked `gap` are ones no
mechanical test is expected to catch, because they need a reader's judgment. They are listed
so the limits of the suite stay visible.

Two things keep the audit short. Test selection: `CAUGHT_BY` names, for each mutation, the one
test known to catch it. That test runs first, and the rest of the suite runs only if it passes,
so a caught mutation costs one test and a verdict of SURVIVED still means the whole suite passed.
Parallel runs: `-j N` mutations run at once, each in a scratch copy of its own.

Usage:
    python3 tests/mutation_audit.py            run every mutation
    python3 tests/mutation_audit.py -k cargo   run mutations whose id or description contains "cargo"
    python3 tests/mutation_audit.py -j 4       run four mutations at a time (default: one per CPU)
    python3 tests/mutation_audit.py --timings  also print the seconds each mutation took

Exit code 0 if every non-gap mutation is caught, 1 if any survives, 2 if the unmodified copy
does not pass or a mutation is stale, since the audit would then be meaningless. Not part of `unittest discover`.
Run it after adding or changing a test, and add a mutation for each new invariant. A new
mutation needs no `CAUGHT_BY` entry: the audit prints the entry to add after its first run.
"""

from __future__ import annotations

import argparse
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import TypeVar

T = TypeVar("T")

REPO_ROOT = Path(__file__).resolve().parents[1]
# unittest's report line for a failed test, e.g. "FAIL: test_x (tests.test_install.TestY.test_x)".
# Group 1 is the test's name below `tests.`.
_FAILED_TEST = re.compile(r"^(?:FAIL|ERROR): \S+ \(tests\.([\w.]+)\)", re.M)
# Fast modules first: the audit stops at the first module that fails.
MODULES = ["test_repo_hygiene", "test_sync_classify", "test_comment_diff_check", "test_comment_load",
           "test_check_lua_docs", "test_check_js_docs", "test_check_bug_patterns", "test_check_prose_load",
           "test_check_portable_paths",
           "test_check_markdown_width", "test_install", "test_lint_configs", "test_dexviz"]

INSTALL = "install.py"
GUIDE = "instructions/COMMENTING.md"
SECTION = "instructions/AGENTS-commenting-section.md"
CHECKER = "skills/annotate-code/scripts/comment_diff_check.py"
LUA_DOCS = "instructions/lint/check_lua_docs.py"
PATHS = "instructions/lint/check_portable_paths.py"
MDW = "instructions/lint/check_markdown_width.py"
JSD = "instructions/lint/check_js_docs.py"
PROSE = "instructions/lint/check_prose_load.py"
BUGS = "instructions/lint/check_bug_patterns.py"
ENG_GUIDE = "instructions/SOFTWARE-ENGINEERING.md"

# (id, description, file, text to find exactly once, replacement). A replacement of None
# deletes the file; `needs` names a CLI tool without which the mutation is skipped.
MUTATIONS: list[dict] = [
    # ---- installer safety rules -------------------------------------------------------
    dict(id="scan-dot-folders", why="installed tooling counted as the project's own code",
         file=INSTALL, old='if any(part.startswith(".") or part in SKIP_DIRS for part in parts[:-1]):',
         new="if any(part in SKIP_DIRS for part in parts[:-1]):"),
    dict(id="trust-any-file", why="any existing file treated as an old dexiotites version",
         file=INSTALL, old='return _git(source, "cat-file", "-e", blob).returncode == 0', new="return True"),
    dict(id="ignore-local-edits", why="a copy edited in the project is overwritten silently",
         file=INSTALL, old="elif rel in recorded and _sha256(cur) != recorded[rel]:", new="elif False:"),
    dict(id="write-despite-conflicts", why="safe changes applied although a conflict was found",
         file=INSTALL, old="    if conflicts:\n        print(", new="    if False:\n        print("),
    dict(id="force-does-nothing", why="--force leaves conflicts unresolved",
         file=INSTALL, old="    if force:\n", new="    if False:\n"),
    dict(id="check-writes", why="--check modifies the project",
         file=INSTALL, old="    if args.check:\n", new="    if False:\n"),
    dict(id="drop-project-heading", why="a project's numbered heading replaced by the template's",
         file=INSTALL, old="heading = inner[0] if inner and HEADING_RE.match(inner[0]) else template[0]",
         new="heading = template[0]"),
    dict(id="adopt-any-section", why="a customized Code Comments section replaced without --force",
         file=INSTALL, old='if _body("\\n".join(inner)) not in shipped_bodies(source):', new="if False:"),
    dict(id="write-through-claude-symlink", why="CLAUDE.md symlink edited through to its target",
         file=INSTALL,
         old='if path.is_symlink() or (path.exists() and (project / "AGENTS.md").resolve() == path.resolve()):',
         new="if False:"),
    dict(id="lose-exec-bit", why="installed checker script not executable",
         file=INSTALL, old="dst.chmod(0o755 if c.executable else 0o644)", new="dst.chmod(0o644)"),
    dict(id="manifest-churn", why="manifest rewritten when nothing in the project changed",
         file=INSTALL, old="    if content_changed or old_view != {k: new_manifest.get(k) for k in old_view}:",
         new="    if True:"),
    dict(id="clobber-cargo-lints", why="a project's own [lints] tables get a second set appended",
         file=INSTALL, old="    if LINTS_TABLE_RE.search(old):", new="    if False:"),
    dict(id="clobber-ruff-config", why="existing ruff configuration shadowed by a new ruff.toml",
         file=INSTALL, old="        if theirs:\n", new="        if False:\n"),
    dict(id="harness-link-ignores-depth", why="skill symlink target wrong for a harness with a deeper skills folder",
         file=INSTALL, old='target = _link_target(f".agents/skills/{skill}", harness.skills_dir)',
         new='target = f"../../.agents/skills/{skill}"'),
    dict(id="link-committed-with-backslashes", why="symlink text committed with the separator of the platform",
         file=INSTALL, old='return os.path.relpath(target, folder).replace(os.sep, "/")',
         new="return os.path.relpath(target, folder)"),
    dict(id="link-written-with-slashes", why="symlink written on Windows with `/`, which it does not follow",
         file=INSTALL, old="dst.symlink_to(_on_disk(c.link))", new="dst.symlink_to(c.link)"),
    dict(id="unusable-link-kept", why="a link with the other platform's separator counted as up to date",
         file=INSTALL, old="if link.is_symlink() and os.readlink(link) == _on_disk(target):",
         new='if link.is_symlink() and os.readlink(link).replace("\\\\", "/") == target:'),
    dict(id="stale-backslash-link-kept", why="a left-out skill's link stays if an earlier version made it on Windows",
         file=INSTALL, old='texts = (made_here, made_here.replace("/", "\\\\"))',
         new="texts = (_on_disk(made_here),)"),
    dict(id="lint-table-names-missing-template", why="a LINT_CONFIGS entry points at a config file that does not exist",
         file=INSTALL, old='LintConfig("Lua", (".lua",), "luarc-docs.json"', new='LintConfig("Lua", (".lua",), "luarc.json"'),
    dict(id="keep-dropped-files", why="files dexiotites stopped shipping stay in projects",
         file=INSTALL, old="        if _sha256(dst.read_bytes()) == recorded[rel]:", new="        if False:"),
    dict(id="install-into-self", why="installer run against the dexiotites repo itself",
         file=INSTALL, old="    if project.resolve() == source.resolve():", new="    if False:"),
    dict(id="guide-installed-elsewhere", why="guide installed where the instructions do not point",
         file=INSTALL, old='{f"docs/{guide}": source', new='{f"doc/{guide}": source'),
    dict(id="forget-excluded-skills", why="a bare rerun reinstalls a skill left out with --no-skill",
         file=INSTALL, old='set(manifest.get("skills_excluded", []))', new="set()"),
    dict(id="personal-skills-for-everyone", why="the maintainer's personal skills installed without --with-jim",
         file=INSTALL, old="and (with_jim or not SKILL_RULES.get(s, UNREVIEWED_SKILL).personal)]", new="]"),
    dict(id="unreviewed-skill-is-portable", why="a skill with no SKILL_RULES entry installed with no warning",
         file=INSTALL, old="needs = SKILL_RULES.get(skill, UNREVIEWED_SKILL).needs",
         new="needs = SKILL_RULES.get(skill, SkillRule()).needs"),
    dict(id="no-claude-only-note", why="a skill that needs Claude-only tools installed with no note",
         file=INSTALL, old='if needs and entry is not None and entry.status in ("create", "update"):',
         new="if False:"),
    dict(id="stale-skill-link-kept", why="a left-out skill's symlink stays behind, dangling",
         file=INSTALL, old="if link.name not in skills and link.is_symlink()", new="if False and link.is_symlink()"),
    dict(id="core-skill-droppable", why="annotate-code can be left out, though AGENTS.md points to it",
         file=INSTALL, old="    if CORE_SKILL in drop:\n", new="    if False:\n"),
    dict(id="skill-without-rule", why="a skill folder has no SKILL_RULES entry",
         file=INSTALL, old='"distill-spec": SkillRule(', new='"distill-spec-old": SkillRule('),
    dict(id="personal-skill-made-public", why="a personal skill stops being personal while the README still says it is",
         file=INSTALL, old='"prompt-lint": SkillRule(personal=True', new='"prompt-lint": SkillRule(personal=False'),
    dict(id="commit-sweeps-in-user-work", why="uncommitted work in a file the installer edits gets committed",
         file=INSTALL, old="data = c.content if c.staged is None else c.staged", new="data = c.content"),
    dict(id="commit-through-the-real-index", why="files the user staged are committed or unstaged by the install",
         file=INSTALL, old='env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}',
         new="env = dict(os.environ)"),
    dict(id="dont-add-ignored", why="--dont-add commits anyway",
         file=INSTALL, old="    if args.dont_add:\n", new="    if False:\n"),
    dict(id="always-says-installed", why="update commits are labelled as first installs",
         file=INSTALL, old='verb = "updated" if', new='verb = "installed" if'),
    dict(id="check-misses-uncommitted-install", why="--check passes although the install is not committed",
         file=INSTALL, old="        if loose:\n", new="        if False:\n"),
    dict(id="commit-loses-exec-bit", why="checker script committed without its executable bit",
         file=INSTALL, old='mode = ("100755" if c.executable else "100644") if', new='mode = "100644" if'),
    dict(id="personal-defaults-for-everyone", why="the maintainer's personal instructions installed without --with-jim",
         file=INSTALL, old="rules = [*([PROJECT_RULE] if legacy else []), *([JIM_RULE] if with_jim else [])]",
         new="rules = [*([PROJECT_RULE] if legacy else []), JIM_RULE]"),
    dict(id="lua-checker-makes-project-python", why="the installed Lua checker script is counted as the project's Python, so a rerun adds ruff.toml",
         file=INSTALL, old="suffixes = {Path(f).suffix for f in files if f not in dests}",
         new="suffixes = {Path(f).suffix for f in files}"),
    dict(id="lua-checker-installed-elsewhere", why="Lua checker installed where the guide's gate command does not look",
         file=INSTALL, old='"check_lua_docs.py", "scripts/check_lua_docs.py")', new='"check_lua_docs.py", "tools/check_lua_docs.py")'),
    dict(id="lua-checker-needs-no-luarc", why="a project with its own .luarc.json gets no Lua checker",
         file=INSTALL, old='LintConfig("Lua", (".lua",), "check_lua_docs.py", "scripts/check_lua_docs.py")',
         new='LintConfig("Lua", (".lua",), "check_lua_docs.py", "scripts/check_lua_docs.py", rivals=(".luarc.json",))'),
    # ---- the engineering guides -------------------------------------------------------
    dict(id="engineering-section-not-installed", why="the engineering rules never reach a project's AGENTS.md",
         file=INSTALL, old='        block += ["", *text.strip().splitlines()]', new='        ["", *text.strip().splitlines()]'),
    dict(id="agentic-guides-for-everyone", why="the opt-in guides are installed without --with-agentic",
         file=INSTALL, old="guides = (*CORE_GUIDES, *(AGENTIC_GUIDES if with_agentic else ()))",
         new="guides = (*CORE_GUIDES, *AGENTIC_GUIDES)"),
    dict(id="agentic-section-without-guides", why="--with-agentic adds the section but not the guides it names",
         file=INSTALL, old="guides = (*CORE_GUIDES, *(AGENTIC_GUIDES if with_agentic else ()))", new="guides = CORE_GUIDES"),
    dict(id="forget-with-agentic", why="a bare rerun drops the opt-in guides",
         file=INSTALL, old='with_agentic = with_agentic or bool(manifest.get("with_agentic"))', new="with_agentic = bool(with_agentic)"),
    dict(id="gate-script-only-with-a-language", why="the engineering gate script is not installed in every project",
         file=INSTALL, old='LintConfig("Every project", (), "check_portable_paths.py"', new='LintConfig("Every project", (".py",), "check_portable_paths.py"'),
    dict(id="gate-script-installed-elsewhere", why="the engineering gate script is installed where the guide's command does not look",
         file=INSTALL, old='"check_portable_paths.py", "scripts/check_portable_paths.py")', new='"check_portable_paths.py", "tools/check_portable_paths.py")'),
    dict(id="engineering-gate-renamed-in-guide", why="the guide's gate command differs from the one in the AGENTS.md section",
         file=ENG_GUIDE, old="| `python3 scripts/check_portable_paths.py .` |", new="| `python3 scripts/check_portable_paths.py --all .` |"),
    dict(id="engineering-section-cites-missing-section", why="the AGENTS.md section cites a guide section that does not exist",
         file="instructions/AGENTS-engineering-section.md", old="(§7)", new="(§17)"),
    dict(id="rule-file-loses-trigger", why="a rule file has no trigger frontmatter, so Antigravity silently drops it",
         file="instructions/rules/project-instructions.md", old="---\ntrigger: always_on\n", new="---\n"),
    dict(id="rule-file-trigger-camelcase", why="a rule file's trigger is spelled in camelCase, which Antigravity rejects",
         file="instructions/rules/jim-defaults.md", old="trigger: always_on", new="trigger: alwaysOn"),
    dict(id="agents-section-grows", why="an always-loaded AGENTS.md section gains a ninth rule",
         file="instructions/AGENTS-engineering-section.md", old="- **Gate:**", new="- **Extra:** one more rule.\n- **Gate:**"),
    dict(id="agents-section-loses-trigger", why="an always-loaded section no longer says when to read its guide",
         file="instructions/AGENTS-engineering-section.md", old="Read\nit before changing code, tests or specs. ", new=""),
    dict(id="engineering-guide-renumbered", why="a section of the universal guide moves while installed sections still cite its number",
         file=ENG_GUIDE, old="## 7. When a defect escapes", new="## 7. Human acceptance, early"),
    dict(id="agentic-section-cites-missing-section", why="the opt-in section cites a subsection that does not exist",
         file="instructions/AGENTS-agentic-section.md", old="(§2.3)", new="(§2.9)"),
    dict(id="guide-fails-its-own-gate", why="a guide's example path would fail the gate in every project that installs it",
         file=ENG_GUIDE, old="`/home/<name>/data`", new="`/home/dana/data`"),
    dict(id="guide-points-into-dexiotites", why="an installed guide names a path that exists only in this repo",
         file=ENG_GUIDE, old="`docs/AGENT-HARNESSES.md`: agent tool design", new="`instructions/AGENT-HARNESSES.md`: agent tool design"),
    dict(id="paths-checker-misses-macos", why="the gate passes a macOS home-directory path",
         file=PATHS, old="(/home/|/Users/|", new="(/home/|"),
    dict(id="paths-checker-flags-placeholders", why="the gate reports placeholder paths, which no edit can clear",
         file=PATHS, old="if match.group(2).lower() not in _PLACEHOLDERS:", new="if True:"),
    dict(id="paths-checker-flags-urls", why="the gate reports /home/ inside a web address",
         file=PATHS, old=r"(?<![\w.}\\-])(/home/", new="(/home/"),
    dict(id="paths-checker-no-allow-mark", why="the allow mark stops working, so a correct path cannot be accepted",
         file=PATHS, old="        if ALLOW_MARK in line:\n            continue\n", new=""),
    dict(id="paths-checker-no-ignore-file", why="the ignore file stops working",
         file=PATHS, old="    skip, owned = (ignore_patterns(root) if use_ignore_file else []), installed_files(root)\n",
         new="    skip, owned = [], installed_files(root)\n"),
    dict(id="paths-checker-reads-ignored-files", why="the gate reads files git ignores, such as build output",
         file=PATHS, old='"ls-files", "--cached", "--others", "--exclude-standard"]', new='"ls-files", "--cached", "--others"]'),
    # ---- where a project's own rules live ---------------------------------------------
    dict(id="legacy-rules-lose-their-pointer", why="a project whose rules are still in PROJECT_INSTRUCTIONS.md stops loading them",
         file=INSTALL, old="    legacy = has_legacy_project_file(project)\n", new="    legacy = False\n"),
    dict(id="legacy-file-with-text-deleted", why="the installer deletes a PROJECT_INSTRUCTIONS.md that holds the project's rules",
         file=INSTALL, old="    return path.is_file() and bool(path.read_bytes().strip())", new="    return False"),
    dict(id="legacy-import-left-behind", why="CLAUDE.md keeps importing PROJECT_INSTRUCTIONS.md after the file is gone",
         file=INSTALL, old="    dropped_imports = [] if legacy else [PROJECT_FILE]", new="    dropped_imports = []"),
    dict(id="project-heading-written-into-existing-file", why="the installer writes a Project Rules heading into an AGENTS.md the project already had",
         file=INSTALL, old="    if not old.strip():\n        new += PROJECT_RULES_STUB", new="    if True:\n        new += PROJECT_RULES_STUB"),
    dict(id="project-heading-inside-block", why="a new AGENTS.md no longer shows where the project's own rules go",
         file=INSTALL, old="        new += PROJECT_RULES_STUB           # only", new="        pass                                # only"),
    # ---- C++ ---------------------------------------------------------------------------
    dict(id="cpp-raw-string-ends-early", why="C++ checker ends a raw string at the first quote, so code after it is read as a string",
         file=CHECKER, old="            if word in _CPP_RAW_PREFIXES and src.startswith('\"', after):", new="            if False:"),
    dict(id="cpp-spliced-comment-ends-early", why="C++ checker treats a line joined to a // comment by a backslash as code",
         file=CHECKER, old='                j += 2 if src[j] == "\\\\" and src.startswith("\\n", j + 1) else 1', new="                j += 1"),
    dict(id="cpp-directive-line-end-lost", why="C++ checker accepts code moved into or out of a preprocessor directive",
         file=CHECKER, old="            if directive:\n                flush()\n                tokens.append(NL)\n", new=""),
    dict(id="cpp-digit-separator-opens-literal", why="C++ checker reads the quote in 1'000 as the start of a character literal",
         file=CHECKER, old="        number = _CPP_NUMBER.match(src, i)\n", new="        number = None\n"),
    dict(id="cpp-header-name-read-as-comment", why="C++ checker reads // inside #include <a//b.h> as a comment",
         file=CHECKER, old='        if include and ch == "<":', new="        if False:"),
    dict(id="cpp-not-dispatched", why="C++ files are reported as an unsupported type",
         file=CHECKER, old='    if ext in CPP:\n        return ("tokens", strip_cpp(src))\n', new=""),
    dict(id="cpp-gate-passes-without-doxygen", why="the C++ gate reports a pass when Doxygen is not installed",
         file="instructions/lint/check_cpp_docs.py", old="              f\"Install it from {DOXYGEN_URL} and run this check again.\")\n        return 2", new="              f\"Install it from {DOXYGEN_URL} and run this check again.\")\n        return 0"),
    dict(id="cpp-gate-misses-undocumented-file", why="the C++ gate passes a file Doxygen checks nothing in",
         file="instructions/lint/check_cpp_docs.py", old="    findings = missing_file_comments(root, files)", new="    findings = []"),
    dict(id="cpp-gate-ignores-doxygen-failure", why="the C++ gate reports a pass when Doxygen ended with an error",
         file="instructions/lint/check_cpp_docs.py", old="        if run.returncode != 0:", new="        if False:"),
    dict(id="cpp-gate-checks-vendored-code", why="the C++ gate hands Doxygen vendored code the project did not write",
         file="instructions/lint/check_cpp_docs.py", old="        for pattern in skip:\n            if pattern.endswith(\"/\") and name.startswith(pattern):\n                return False", new="        for pattern in skip:\n            if False:\n                return False"),
    dict(id="cpp-doxygen-note-missing", why="the installer says nothing when the C++ gate's tool is not installed",
         file=INSTALL, needs="python3", old="        if cfg.tool and shutil.which(cfg.tool) is None:", new="        if False:"),
    dict(id="cpp-voice-score-skips-line-comments", why="the voice score ignores /// doc comments in C++",
         file="skills/annotate-code/scripts/comment_load.py", old='|((?:^[ \\t]*//[/!][^\\n]*\\n)+)", re.S | re.M)', new='", re.S | re.M)'),
    # ---- JavaScript and TypeScript --------------------------------------------------
    dict(id="js-template-text-read-as-code", why="JS checker lexes a template literal's text as code, so a // in it hides the rest of the line",
         file=CHECKER, old='        elif ch == "`":\n            flush()', new='        elif ch == "\\0":\n            flush()'),
    dict(id="js-regex-read-as-division", why="JS checker never reads /.../ as a regular expression, so a // inside one starts a comment",
         file=CHECKER, old='        elif ch == "/" and last in ("", "punct", "keyword"):', new='        elif ch == "/" and last in ("never",):'),
    dict(id="js-division-read-as-regex", why="JS checker reads a / after a name as the start of a regular expression",
         file=CHECKER, old='        elif ch == "/" and last in ("", "punct", "keyword"):', new='        elif ch == "/" and last in ("", "punct", "keyword", "word", "close"):'),
    dict(id="js-line-end-lost", why="JS checker accepts a statement-ending line break removed or added",
         file=CHECKER, old='        if not in_template and (not stack or stack[-1] == "{"):\n            flush()\n            tokens.append(NL)', new='        if False:\n            flush()\n            tokens.append(NL)'),
    dict(id="js-param-wrapping-rejected", why="JS checker rejects a parameter list wrapped to attach comments",
         file=CHECKER, old='        if not in_template and (not stack or stack[-1] == "{"):\n            flush()\n            tokens.append(NL)', new='        if not in_template:\n            flush()\n            tokens.append(NL)'),
    dict(id="js-not-dispatched", why="JavaScript and TypeScript files are reported as an unsupported type",
         file=CHECKER, old='    if ext in JS:\n        return ("tokens", strip_js(src))\n', new=""),
    dict(id="js-gate-accepts-missing-doc", why="the JS gate passes a function with no doc comment",
         file=JSD, old='            findings.append((line_of(start), f"{what} has no `/** */` doc comment"))', new="            pass"),
    dict(id="js-gate-accepts-missing-param", why="the JS gate passes a doc comment that leaves a parameter out",
         file=JSD, old="                if name not in named:", new="                if False:"),
    dict(id="js-gate-accepts-missing-header", why="the JS gate passes a file with no header comment",
         file=JSD, old='        findings.append((1, "the file must start with a header comment"))', new="        pass"),
    dict(id="js-gate-header-documents-first-declaration", why="the JS gate takes the file header for the first declaration's doc comment",
         file=JSD, old="            return docs[k] if k != header else None", new="            return docs[k]"),
    dict(id="js-gate-reads-strings-as-code", why="the JS gate counts a brace inside a string as the start of a block",
         file=JSD, old='            blank(i + 1, j)\n            i, last = min(j + 1, n), "literal"', new='            i, last = min(j + 1, n), "literal"'),
    dict(id="js-gate-reads-templates-as-code", why="the JS gate reports a declaration that is text inside a template literal",
         file=JSD, old="            blank(i + 1, end - 1)", new="            pass"),
    dict(id="js-gate-reads-regex-as-code", why="the JS gate counts a brace inside a regular expression as the start of a block",
         file=JSD, old='        elif ch == "/" and last in ("", "punct", "keyword"):', new='        elif ch == "/" and last in ("never",):'),
    dict(id="js-gate-skips-methods", why="the JS gate checks no class methods",
         file=JSD, old="                        if at > brace and depth_at[at] == 1:", new="                        if False:"),
    dict(id="js-gate-checks-private-methods", why="the JS gate demands doc comments on private methods",
         file=JSD, old='    if name in _NOT_MEMBERS or name.startswith("#") or {"private", "protected", "set"} & set(modifiers):', new="    if name in _NOT_MEMBERS:"),
    dict(id="js-gate-checks-nested-functions", why="the JS gate demands doc comments on functions declared inside functions",
         file=JSD, old="        if depth_at[start] == 0:", new="        if True:"),
    dict(id="js-gate-checks-every-overload", why="the JS gate demands a doc comment on every TypeScript overload",
         file=JSD, old="        if what in seen:\n            return\n", new=""),
    dict(id="js-gate-checks-vendored-code", why="the JS gate checks vendored code the project did not write",
         file=JSD, old='            if pattern.endswith("/") and name.startswith(pattern):\n                return False', new='            if False:\n                return False'),
    dict(id="js-gate-checks-declaration-files", why="the JS gate checks generated .d.ts and minified files",
         file=JSD, old='        if path.suffix not in SUFFIXES or name.endswith((".d.ts", ".d.mts", ".d.cts", ".min.js")):', new="        if path.suffix not in SUFFIXES:"),
    dict(id="js-gate-not-installed", why="a TypeScript project gets rules that name a gate script it was not given",
         file=INSTALL, old='    LintConfig("TypeScript and JavaScript", (*LANGUAGES["TypeScript"], *LANGUAGES["JavaScript"]),\n               "check_js_docs.py", "scripts/check_js_docs.py"),\n', new=""),
    dict(id="js-counted-as-other-language", why="a JavaScript project gets only the general rules",
         file=INSTALL, old='    "JavaScript": (".js", ".mjs", ".cjs", ".jsx"),\n', new=""),
    dict(id="js-voice-score-skips-jsdoc", why="the voice score ignores doc comments in JavaScript and TypeScript",
         file="skills/annotate-code/scripts/comment_load.py", old='                     for suffix in (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")})', new="                     for suffix in ()})"),
    # ---- Markdown gate: a table row is exempt only if it is one (issue 2) --------------
    dict(id="md-split-table-row-passes", why="a table row split across lines passes at any length",
         file=MDW, old="             for k, (cells, expected) in rows.items() if cells != expected]", new="             for k, (cells, expected) in rows.items() if False]"),
    dict(id="md-escaped-pipe-splits-cell", why="an escaped pipe inside a cell is counted as the end of the cell",
         file=MDW, old='_UNESCAPED_PIPE = re.compile(r"(?<!\\\\)\\|")', new='_UNESCAPED_PIPE = re.compile(r"\\|")'),
    dict(id="md-table-runs-past-blank-line", why="prose after a table's blank line is read as rows of the table",
         file=MDW, old="        while (k < len(lines) and lines[k].strip() and k not in code", new="        while (k < len(lines) and k not in code"),
    dict(id="md-fix-joins-table-row", why="--fix joins text that is a table row to the lines around it",
         file=MDW, old="        if (not prose or any(k in rows for k in range(start, end))\n", new="        if (not prose\n"),
    dict(id="md-code-read-as-table", why="a table inside fenced code is checked as a table",
         file=MDW, old="            code.update(range(start, end))", new="            pass"),
    dict(id="md-table-row-reported-twice", why="a long line that is a table row is also reported as prose to rewrap",
         file=MDW, old="            if k not in rows and _wrappable(lines[k], width):", new="            if _wrappable(lines[k], width):"),
    # ---- bug-pattern gate ------------------------------------------------------------
    dict(id="bug-gate-missing-tool-passes", why="the bug gate reports a pass when a linter is not installed",
         file=BUGS, old='        print("bug patterns: not passed, because a tool is missing or failed", file=sys.stderr)\n        return 2', new='        print("bug patterns: not passed, because a tool is missing or failed", file=sys.stderr)\n        return 0'),
    dict(id="bug-gate-findings-pass", why="the bug gate reports a pass when a linter found something",
         file=BUGS, old="            elif status:\n                failed.append(name)", new="            elif False:\n                failed.append(name)"),
    dict(id="bug-gate-failed-run-passes", why="the bug gate reports a pass when detekt ended with an error",
         file=BUGS, old="    return {0: 0, 2: 1}.get(status, 2), output", new="    return {0: 0, 2: 1}.get(status, 0), output"),
    dict(id="bug-gate-reads-project-settings", why="ruff runs with the project's settings, so its style rules decide the bug gate",
         file=BUGS, old='                                 "--config", str(config), "--"], files, root)', new='                                 "--"], files, root)'),
    dict(id="bug-gate-style-rules", why="the bug gate fails on style: a long line, a name's case", needs="ruff",
         file=BUGS, old='select = ["F", "E9", "PLE", "B"]', new='select = ["F", "E", "N", "PLE", "B"]'),
    dict(id="bug-gate-clippy-warns-only", why="clippy's bug groups are warnings, which do not fail the bug gate",
         file=BUGS, old='"-D", "clippy::correctness", "-D", "clippy::suspicious"], root)', new='"-W", "clippy::correctness", "-W", "clippy::suspicious"], root)'),
    dict(id="bug-gate-headers-to-clang-tidy", why="headers are handed to clang-tidy as if they were source files",
         file=BUGS, old='CPP_SOURCES = (".cpp", ".cc", ".cxx")', new='CPP_SOURCES = (".cpp", ".cc", ".cxx", ".hpp")'),
    dict(id="bug-gate-ignores-compile-commands", why="clang-tidy is not told where the project's compile commands are",
         file=BUGS, old="    if database is not None:", new="    if False:"),
    dict(id="bug-gate-checks-owned-files", why="the bug gate lints files the installer owns",
         file=BUGS, old="        if name in owned or not (root / path).is_file():", new="        if not (root / path).is_file():"),
    dict(id="bug-gate-clippy-without-crate", why="clippy is run where there is no Cargo.toml",
         file=BUGS, old=' or (check is check_rust and not (root / "Cargo.toml").is_file())', new=""),
    dict(id="bug-gate-one-long-command", why="every file goes on one command line, which a large project overflows",
         file=BUGS, old="CHUNK = 200", new="CHUNK = 100000"),
    dict(id="bug-gate-installed-unasked", why="the bug gate is installed in a project that did not opt in",
         file=INSTALL, old='    bug_lints = bool(manifest.get("with_bug_lints")) if bug_lints is None else bug_lints', new="    bug_lints = bug_lints is not False"),
    dict(id="bug-gate-not-remembered", why="the next install removes the bug gate unless the option is repeated",
         file=INSTALL, old='        **({"with_bug_lints": True} if bug_lints else {}),\n', new=""),
    dict(id="bug-gate-not-announced", why="a project that has not opted in is never told the bug gate exists",
         file=INSTALL, old='    if linted and not manifest.get("with_bug_lints"):', new="    if False:"),
    dict(id="bug-gate-text-in-every-guide", why="every project's guide demands a gate script it may not have",
         file=INSTALL, old="                keep = option.group(1).strip() in options", new="                keep = True"),
    dict(id="bug-gate-missing-tool-unsaid", why="the installer does not say which linter the bug gate needs and cannot find",
         file=INSTALL, old="        if used and shutil.which(program) is None and not any((place / program).is_file() for place in places):", new="        if False:"),
    # ---- issues 3 and 4 ------------------------------------------------------------------
    dict(id="bug-gate-python-version-lost", why="ruff checks against its default Python, not the project's, and reports names newer Pythons resolve",
         file=BUGS, old="    target = python_target(root)", new='    target = ""'),
    dict(id="bug-gate-biome-new-key-on-old-version", why="a Biome older than 2.5 is given a settings key it does not know",
         file=BUGS, old=">= BIOME_PRESET_SINCE", new=">= (0, 0)"),
    dict(id="bug-gate-biome-deprecated-key", why="a current Biome is given the deprecated key and prints a notice with every finding",
         file=BUGS, old="BIOME_PRESET_SINCE = (2, 5)", new="BIOME_PRESET_SINCE = (99, 0)"),
    dict(id="bug-gate-tool-only-on-path", why="a linter in the project's virtual environment or the home folder is reported missing",
         file=BUGS, old="    found = shutil.which(program) or local", new="    found = shutil.which(program)"),
    dict(id="js-gate-param-type-cut-at-first-brace", why="a @param type with braces of its own hides the parameter's name",
         file=JSD, old="            end = _closing(doc, at)", new='            end = doc.find("}", at)'),
    dict(id="bug-gate-not-in-agents-rule", why="the AGENTS.md Gate rule does not name the bug gate a project opted into",
         file=INSTALL, old='    changes.append(plan_agents_md(source, project, sections, ("bug-lints",) if bug_lints else ()))', new="    changes.append(plan_agents_md(source, project, sections))"),
    dict(id="missing-tool-is-only-a-note", why="a missing linter is printed as a note, not as a WARNING",
         file=INSTALL, old='            notes.append(Change(BUG_GATE, "WARNING",', new='            notes.append(Change(BUG_GATE, "note",'),
    # ---- writing for a person: the advisory score and the README section ------------------
    dict(id="prose-score-fails-the-run", why="the advisory score fails a run that has findings",
         file=PROSE, old='              "Advice only: see docs/WRITING.md section 10.")\n', new='              "Advice only: see docs/WRITING.md section 10.")\n        return 1\n'),
    dict(id="prose-score-long-sentence-uncounted", why="the score does not name a sentence over the length limit",
         file=PROSE, old="            if length > MAX_WORDS:", new="            if False:"),
    dict(id="prose-score-code-names-uncounted", why="the score does not name a sentence that carries many code names",
         file=PROSE, old="            if names > MAX_CODE_NAMES:", new="            if False:"),
    dict(id="prose-score-counts-records", why="the score counts a records list, which holds code names for good reason",
         file=PROSE, old="            if not skipping and _SKIPPED_SECTION.match(heading.group(2)):", new="            if False:"),
    dict(id="prose-score-skips-rest-of-file", why="after a records section the score reads nothing more of the file",
         file=PROSE, old="            if skipping and level <= skip_level:", new="            if False:"),
    dict(id="prose-score-counts-tables-and-quotes", why="the score counts table rows and quotations as prose",
         file=PROSE, old='stripped.startswith(("|", ">", "<"))', new='stripped.startswith(("<",))'),
    dict(id="prose-score-counts-mentioned-filler", why="the score reports a filler phrase that the text only talks about",
         file=PROSE, old='            used = _MENTIONED.sub(" ", bare)', new="            used = bare"),
    dict(id="prose-score-reads-installed-guides", why="the score reads the guides the installer owns",
         file=PROSE, old="        if name in owned or not (root / path).is_file():", new="        if not (root / path).is_file():"),
    dict(id="paths-single-file-rejected", why="portable-path check rejects a standalone file argument instead of checking it",
         file=PATHS, old="    if target.is_file():", new="    if False:"),
    dict(id="md-single-file-rejected", why="Markdown width gate rejects a standalone file argument instead of checking it",
         file=MDW, old="    if target.is_file():", new="    if False:"),
    dict(id="md-fix-rewraps-any-named-file", why="--fix joins the lines of a named file that is not Markdown, such as source code",
         file=MDW, old='        if target.suffix != ".md":', new="        if False:"),
    dict(id="prose-score-single-file-rejected", why="prose load check rejects a standalone file argument instead of checking it",
         file=PROSE, old="    if target.is_file():", new="    if False:"),
    dict(id="readme-section-missing", why="a project's README gets no pointer to the installed guides, checks and ignore files",
         file=INSTALL, old="    changes.append(plan_readme(project, changes))\n", new=""),
    dict(id="readme-created-unasked", why="the installer writes a README into a project that has none",
         file=INSTALL, old="    if not path.is_file():\n        return Change(\"README.md\", \"WARNING\",", new="    if False:\n        return Change(\"README.md\", \"WARNING\","),
    dict(id="readme-section-duplicated", why="each run adds another section to the README instead of replacing its own",
         file=INSTALL, old="    if not begins and not ends:\n        while lines", new="    if True:\n        while lines"),
    dict(id="readme-text-after-section-lost", why="the project's text below the installer's section is deleted",
         file=INSTALL, old='    return "\\n".join([*lines[:begins[0]], *block, *lines[ends[0] + 1:]]) + "\\n"', new='    return "\\n".join([*lines[:begins[0]], *block]) + "\\n"'),
    dict(id="readme-damaged-markers-overwritten", why="a README with damaged markers is rewritten on a guess",
         file=INSTALL, old="    if len(begins) != 1 or len(ends) != 1 or ends[0] < begins[0]:\n        return None", new="    if False:\n        return None"),
    dict(id="readme-lists-advice-as-a-check", why="the README lists the advisory score among the checks that must pass",
         file=INSTALL, old='ADVISORY_SCRIPTS = ("scripts/check_prose_load.py",)', new="ADVISORY_SCRIPTS = ()"),
    dict(id="writing-guide-not-installed", why="projects are told to read docs/WRITING.md and are not given it",
         file=INSTALL, old='CORE_GUIDES = ("COMMENTING.md", "SOFTWARE-ENGINEERING.md", "WRITING.md")', new='CORE_GUIDES = ("COMMENTING.md", "SOFTWARE-ENGINEERING.md")'),
    # ---- a conflict shows its source and a diff ---------------------------------------------
    dict(id="conflict-report-not-printed", why="a conflict is listed with no source path and no diff",
         file=INSTALL, old='        if c.status == "conflict":\n            for line in conflict_report(source, project, c, args.full_diff):', new='        if False:\n            for line in conflict_report(source, project, c, args.full_diff):'),
    dict(id="conflict-source-not-named", why="a conflict's report does not name the dexiotites file the installer's version comes from",
         file=INSTALL, old="                        sources=(src.relative_to(source).as_posix(),))", new="                        sources=())"),
    dict(id="conflict-diff-against-the-raw-guide", why="a compiled guide is diffed without saying the installer's version is not the source file",
         file=INSTALL, old="    if change.sources and made:", new="    if False:"),
    dict(id="conflict-diff-never-cut", why="a conflict with an unrelated file prints both files in full",
         file=INSTALL, old="    if not full and len(diff) > MAX_DIFF_LINES:", new="    if False:"),
    dict(id="conflict-full-diff-ignored", why="--full-diff still cuts the diff",
         file=INSTALL, old="conflict_report(source, project, c, args.full_diff)", new="conflict_report(source, project, c)"),
    dict(id="conflict-diff-of-binary-crashes", why="a conflict with a file that is not text ends the installer with a traceback",
         file=INSTALL, old='    except UnicodeDecodeError:\n        return [*lines, "no diff: one of the two files is not text"]', new='    except ZeroDivisionError:\n        return [*lines, "no diff: one of the two files is not text"]'),
    # ---- every installed file says who owns it ----------------------------------------------
    dict(id="installed-file-without-header", why="a file the installer owns is installed with no notice that it is managed",
         file=INSTALL, old="        new = stamp(rel, compiled.get(rel, None) or src.read_bytes())", new="        new = compiled.get(rel, None) or src.read_bytes()"),
    dict(id="header-above-interpreter-line", why="the header pushes a script's interpreter line off the first line, so it no longer runs",
         file=INSTALL, old='        skip = text.index("\\n") + 1 if text.startswith("#!") else 0', new="        skip = 0"),
    dict(id="header-above-frontmatter", why="the header sits above a skill's frontmatter, so a harness no longer finds its name",
         file=INSTALL, old="        skip = closing.end() if closing else 0", new="        skip = 0"),
    dict(id="header-for-unknown-kind-is-empty", why="a new kind of installed file ships with a header that does not say how to extend it",
         file=INSTALL, old='    raise InstallError(f"{rel}: the installer has no managed-file header for this kind of file")', new='    return ""'),
    dict(id="header-breaks-file-names", why="the header breaks an ignore file's name across two lines",
         file=INSTALL, old="    lines = textwrap.wrap(notice, width=76, break_on_hyphens=False)", new="    lines = textwrap.wrap(notice, width=76)"),
    dict(id="manifest-without-notice", why="the manifest does not say that the installer writes it",
         file=INSTALL, old="        MANAGED: MANIFEST_NOTICE,\n", new=""),
    dict(id="stamped-copy-unknown-without-manifest", why="an installed copy is a conflict once the manifest is lost, because of its own header",
         file=INSTALL, old="\n                  or was_ever_shipped(source, unstamp(cur))):", new="):"),
    dict(id="import-line-duplicated", why="a bare import line from an earlier install stays, beside the new region",
         file=INSTALL, old="            elif line.strip() not in unwanted and line.strip() not in wanted:", new="            elif line.strip() not in unwanted:"),
    dict(id="import-region-eats-project-text", why="everything below the import region in the project's rules file is deleted",
         file=INSTALL, old="                inside = line.strip() != IMPORTS_END", new="                inside = True"),
    dict(id="agents-marker-silent-on-extending", why="the AGENTS.md marker does not say where the project's own rules go",
         file=INSTALL, old='"edits inside this block are overwritten, so write this project\'s own rules outside "\n         "these markers; to report', new='"edits inside this block are overwritten; "\n         "to report'),
    # ---- guidance for the project's languages only ------------------------------------
    dict(id="installed-scripts-make-project-python", why="every project counts as Python, because the installer's own scripts are Python",
         file=INSTALL, old='    owned = {cfg.dest for cfg in LINT_CONFIGS} | {BUG_GATE} | set(manifest.get("files", {}))', new="    owned = set()"),
    dict(id="guide-keeps-other-languages-blocks", why="a project's guide holds the rule blocks of languages it does not use",
         file=INSTALL, old='        if block in ("only", "with", "repo-only") and not keep:',
         new='        if block in ("with", "repo-only") and not keep:'),
    dict(id="guide-keeps-other-languages-rows", why="a project's guide lists the linters of languages it does not use",
         file=INSTALL, old="                if named and not any(n in languages for n in named):", new="                if False:"),
    dict(id="guide-without-general-rules", why="a project with no listed language gets a guide with no language rules at all",
         file=INSTALL, old="    return chosen or [OTHER], added, excluded", new="    return chosen, added, excluded"),
    dict(id="no-lang-forgotten", why="a language left out with --no-lang comes back on the next run",
         file=INSTALL, old='                if (n in drop or n in manifest.get("languages_excluded", [])) and n not in add]',
         new="                if n in drop and n not in add]"),
    dict(id="new-language-not-noticed", why="the gate says nothing when a language appears that the guide has no rules for",
         file=PATHS, old="        if new:\n            # A note, not a finding", new="        if False:\n            # A note, not a finding"),
    dict(id="left-out-language-nagged", why="the gate keeps reporting a language the project chose to leave out",
         file=PATHS, old='    settled = {*have, *manifest.get("languages_excluded", [])}', new="    settled = {*have}"),
    dict(id="gate-language-table-drifts", why="the gate script and the installer disagree about which suffixes are Rust",
         file=PATHS, old='    "Rust": (".rs",),', new='    "Rust": (".rs", ".rlib"),'),
    dict(id="references-installed-by-default", why="every project is given the reading meant for the human maintainer",
         file=INSTALL, old="                keep = references\n", new="                keep = True\n"),
    dict(id="references-leave-no-link", why="an installed guide cites its sources by number but no longer says where they are",
         file=INSTALL, old="                if not references and not noted:", new="                if False:"),
    dict(id="with-references-forgotten", why="--with-references is lost on the next run",
         file=INSTALL, old='    with_references = with_references or bool(manifest.get("with_references"))\n', new=""),
    # ---- reporting upstream -----------------------------------------------------------
    dict(id="report-pointer-missing-from-block", why="the AGENTS.md block no longer says where to report a fault",
         file=INSTALL, old='         "dex-new-issue skill) -->")', new='         "user) -->")'),
    dict(id="report-pointer-missing-from-script", why="an installed script no longer says where to report a fault in it",
         file=PATHS, old="a fault in it, use the dex-new-issue skill.", new="a fault in it, tell the user."),
    dict(id="report-command-names-wrong-repo", why="the skill sends reports to a repository that does not exist",
         file="skills/dex-new-issue/SKILL.md", old="gh issue create -R daemacles/dexiotites ", new="gh issue create -R daemacles/dexiotites.git "),
    dict(id="report-cloud-command-missing", why="the skill gives no command that works where `gh issue create` is refused",
         file="skills/dex-new-issue/SKILL.md", old="gh api repos/daemacles/dexiotites/issues ", new="gh issue create "),
    dict(id="report-guide-forgets-the-skill", why="the guide's standing rule no longer names the skill that has the steps",
         file="instructions/SOFTWARE-ENGINEERING.md", old="`dex-new-issue` skill has the steps", new="maintainer has the steps"),
    # ---- the Markdown width gate ------------------------------------------------------
    dict(id="mdwidth-wraps-tables", why="the Markdown gate reports, and its fix would break, a table row",
         file=MDW, old=r"(#{1,6}\s|\||<|", new=r"(#{1,6}\s|<|"),
    dict(id="mdwidth-wraps-code", why="the Markdown fixer rewraps the inside of a fenced code block",
         file=MDW, old="        fence = _FENCE.match(line)\n        if fence:", new="        fence = None\n        if fence:"),
    dict(id="mdwidth-breaks-inline-code", why="the Markdown fixer breaks a line inside inline code",
         file=MDW, old='        if ch == "`":\n            in_code = not in_code\n', new='        if ch == "`":\n            in_code = False\n'),
    dict(id="mdwidth-loses-list-indent", why="the Markdown fixer starts a list item's later lines at the margin",
         file=MDW, old='    return first, kept + " " * (len(first) - len(kept))', new="    return first, kept"),
    dict(id="mdwidth-creates-list", why="the Markdown fixer starts a line with a word that Markdown reads as a list marker",
         file=MDW, old="        if pieces and _RISKY_START.match(word):", new="        if False:"),
    dict(id="mdwidth-drops-forced-break", why="the Markdown fixer joins lines across a forced line break",
         file=MDW, old='        if not regular or forced:', new='        if not regular:'),
    dict(id="mdwidth-checks-installed-files", why="the Markdown gate fails a project on files the installer owns",
         file=MDW, old="        if name in owned or not (root / path).is_file()", new="        if not (root / path).is_file()"),
    dict(id="mdwidth-not-installed", why="the Markdown gate script is not installed in projects",
         file=INSTALL, old='    LintConfig("Every project", (), "check_markdown_width.py", "scripts/check_markdown_width.py"),\n', new=""),
    dict(id="mdwidth-gate-missing-from-section", why="the AGENTS.md section no longer gives the Markdown gate command",
         file="instructions/AGENTS-engineering-section.md", old=" and `python3 scripts/check_markdown_width.py .`,", new=","),
    dict(id="mdwidth-splits-unfittable-link", why="the Markdown fixer splits the label of a link that is too long for any line",
         file=MDW, old="        if start >= 0 and not depth and end - start > room:", new="        if False:"),
    dict(id="mdwidth-passes-silently", why="the Markdown gate passes a line over the limit without naming it",
         file=MDW, old="    if passed:\n        print(", new="    if False:\n        print("),
    dict(id="paths-checks-installed-files", why="the portable-paths gate fails a project on files the installer owns",
         file=PATHS, old="name == IGNORE_FILE or name in owned or", new="name == IGNORE_FILE or"),
    dict(id="lua-checks-installed-files", why="the Lua doc gate fails a project on files the installer owns",
         file="instructions/lint/check_lua_docs.py", old="        if path.as_posix() in owned or any(", new="        if any("),
    dict(id="owned-files-rule-drifts", why="one check script reads the installer's manifest differently from the others",
         file=PATHS, old='    files = manifest.get("files") if isinstance(manifest, dict) else None',
         new='    files = manifest.get("skills") if isinstance(manifest, dict) else None'),
    dict(id="mdwidth-unused-variable", why="a shipped script has a ruff finding that projects linting it would see",
         file=MDW, needs="ruff", old="        _first, rest = _lead(line)", new="        first, rest = _lead(line)"),
    dict(id="paths-empty-run-looks-clean", why="the portable-paths gate reports a pass when it read no files",
         file=PATHS, old="    if not checked:\n", new="    if False:\n"),
    dict(id="paths-count-includes-binary", why="the portable-paths gate counts files it could not read as checked",
         file=PATHS, old="            continue\n        checked += 1\n", new="            checked += 1\n            continue\n        checked += 1\n"),
    # ---- the Lua doc checker ----------------------------------------------------------
    dict(id="lua-checker-misses-locals", why="Lua checker passes local functions, the gap it exists to close",
         file=LUA_DOCS, old=r'r"^[ \t]*(?:local[ \t]+)?function[ \t]+(', new=r'r"^[ \t]*function[ \t]+('),
    dict(id="lua-checker-misses-assigned", why="Lua checker passes `M.name = function`",
         file=LUA_DOCS, old="[*_DECLARED.finditer(code), *_ASSIGNED.finditer(code)]", new="[*_DECLARED.finditer(code)]"),
    dict(id="lua-checker-reads-strings-as-code", why="Lua checker reports a declaration that is inside a string",
         file=LUA_DOCS, old="            blank(i + 1, end - 1)\n", new=""),
    dict(id="lua-checker-reads-comments-as-code", why="Lua checker reports a declaration that is inside a comment",
         file=LUA_DOCS, old="            blank(i, end)\n            i = end\n        elif ch in", new="            i = end\n        elif ch in"),
    dict(id="lua-checker-no-header-rule", why="Lua checker passes a file with no header comment",
         file=LUA_DOCS, old='if not head.startswith("---@meta") and (', new='if False and ('),
    dict(id="lua-checker-no-param-rule", why="Lua checker passes a parameter with no ---@param line",
         file=LUA_DOCS, old="and param not in documented:", new="and False:"),
    dict(id="lua-checker-ignores-luarc", why="Lua checker scans folders the language server is told to skip",
         file=LUA_DOCS, old="    skip, owned = ignored_dirs(root), installed_files(root)\n",
         new="    skip, owned = [], installed_files(root)\n"),
    dict(id="lua-checker-scans-ignored-files", why="Lua checker scans files git ignores, such as build output",
         file=LUA_DOCS, old='"ls-files", "--cached", "--others", "--exclude-standard"]', new='"ls-files", "--cached", "--others"]'),
    dict(id="lua-gate-loses-checker", why="the guide's Lua gate drops the checker command; the README keeps it",
         file=GUIDE, old=" and `python3 scripts/check_lua_docs.py .` |", new=" |"),
    dict(id="lua-fixture-loses-locals", why="the bad Lua sample no longer has the undocumented locals the checker exists for",
         file="tests/fixtures/lint/lua/bad/geo.lua", old="local function clamp(x)", new="--- Limits.\n---@param x number Value.\nlocal function clamp(x)"),
    # ---- one file edited, another left out of step ------------------------------------
    dict(id="renumber-guide", why="guide section 8 becomes something else; citations now point wrong",
         file=GUIDE, old="## 8. Enforcement with doc linters (Tier 1)", new="## 8. Glossary"),
    dict(id="rename-section-heading", why="AGENTS.md section heading the installer searches for is renamed",
         file=SECTION, old="## Code Comments (Purpose-First Documentation)", new="## Commenting rules"),
    dict(id="section-points-to-missing-path", why="AGENTS.md section names a skill folder that is not installed",
         file=SECTION, old="`.agents/skills/annotate-code/`", new="`.agents/skills/annotate/`"),
    dict(id="guide-gate-differs", why="guide's Python gate command changed, README and config not",
         file=GUIDE, old="| `ruff check --select D .` |", new="| `ruff check --select D,DOC .` |"),
    dict(id="readme-gate-differs", why="README's Rust gate command changed, guide not",
         file="README.md", old="| `cargo clippy --all-targets -- -D missing_docs` and", new="| `cargo clippy -- -D missing_docs` and"),
    dict(id="lint-config-renamed", why="a lint config is renamed; installer, README and guide still use the old name",
         file="instructions/lint/luarc-docs.json", rename="instructions/lint/luarc.json"),
    dict(id="stop-rule-dropped-from-block", why="the always-loaded block no longer tells an agent to stop retrying",
         file="instructions/AGENTS-engineering-section.md",
         old="after two failures with the same environmental cause, stop,", new="when a check keeps failing,"),
    dict(id="stop-rule-loses-its-guard", why="the guide's stop rule no longer protects the project's own checks",
         file=ENG_GUIDE, old="- **Never hand off the project's own checks this way.**", new="- **Project checks.**"),
    dict(id="reader-note-never-planned", why="a project with no Reader section is no longer told",
         file=INSTALL, old="    changes.extend(plan_reader_note(project))\n", new=""),
    dict(id="reader-heading-matches-any-mention", why="any heading containing the word counts as a reader description",
         file=INSTALL, old='r"(?im)^#{1,6}[ \\t]+readers?\\b")', new='r"(?im)^#{1,6}.*readers?\\b")'),
    dict(id="prose-load-total-not-counted", why="a sentence may hold any number of names and numbers",
         file=PROSE, old="            if load > MAX_LOAD:", new="            if False:"),
    dict(id="prose-acronym-never-reported", why="an acronym with no long form is not reported",
         file=PROSE, old="                if not _expanded(acronym, plain):", new="                if False:"),
    dict(id="prose-acronym-reported-every-time", why="an acronym is reported at every use, not once",
         file=PROSE, old="            seen_acronyms |= acronyms\n", new=""),
    dict(id="prose-shorthand-not-counted", why="arrows and slash chains in prose are not reported",
         file=PROSE, old="            if short:", new="            if False:"),
    dict(id="prose-comment-end-is-an-arrow", why="the end of an HTML comment is reported as an arrow",
         file=PROSE, old='r"(?<![-<])->|=>', new='r"->|=>'),
    dict(id="prose-long-cells-not-counted", why="a table of sentences is not reported",
         file=PROSE, old="        if long_cells:", new="        if False:"),
    dict(id="prose-pointers-not-counted", why="a phrase that points off the page is not reported",
         file=PROSE, old='POINTERS = ("as discussed",', new='POINTERS = ("as was discussed",'),
    dict(id="prose-bold-label-hides-emphasis", why="a phrase in emphasis after a bold label is counted as used",
         file=PROSE, old='            sentence = sentence.replace("**", "")\n', new=""),
    dict(id="prose-summary-merges-p1-and-p10", why="the summary line counts P10 findings as P1",
         file=PROSE, old="[1].split()[0] for finding in found]", new="[1][:2] for finding in found]"),
    dict(id="writing-rules-not-installed", why="the rules for writing to a person are left out of AGENTS.md",
         file=INSTALL, old="    sections = (CORE_SECTION, WRITING_SECTION, ", new="    sections = (CORE_SECTION, "),
    dict(id="summary-shows-the-wrong-flag", why="the feature summary shows the flag for the state a feature is already in",
         file=INSTALL, old="off_flag if on else on_flag", new="on_flag if on else off_flag"),
    dict(id="no-jim-ignored", why="--no-jim leaves the personal instructions installed",
         file=INSTALL, old='bool(manifest.get("with_jim"))) and not no_jim', new='bool(manifest.get("with_jim")))'),
    dict(id="no-agentic-ignored", why="--no-agentic leaves the agentic guides installed",
         file=INSTALL, old='bool(manifest.get("with_agentic"))) and not no_agentic',
         new='bool(manifest.get("with_agentic")))'),
    dict(id="no-references-ignored", why="--no-references leaves the human reader's sections installed",
         file=INSTALL, old='bool(manifest.get("with_references"))) and not no_references',
         new='bool(manifest.get("with_references")))'),
    dict(id="skill-embeds-a-script-again", why="a script's text is copied back into its SKILL.md",
         file="skills/dex-dataviz/SKILL.md", old="## The helper\n",
         new="## The helper\n\n<!-- embedded-file: scripts/dexviz.py -->\n"),
    dict(id="checker-new-language-undocumented", why="checker gains a file type the docs do not list",
         file=CHECKER, old='LUA = {".lua"}', new='LUA = {".lua", ".luau"}'),
    dict(id="readme-skill-row-removed", why="a skill disappears from the README tables",
         file="README.md", old="| `distill-spec` | Distills", new="| distill-spec | Distills"),
    dict(id="doc-names-missing-file", why="a doc refers to a test file that does not exist",
         file="AGENTS.md", old="`tests/test_repo_hygiene.py`", new="`tests/test_hygiene.py`"),
    dict(id="readme-link-broken", why="a README heading is renamed and links to it break",
         file="README.md", old="### Doc linters (Tier 1)", new="### Doc linters"),
    dict(id="skill-frontmatter-broken", why="a skill loses its name field",
         file="skills/distill-spec/SKILL.md", old='name: "distill-spec"\n', new=""),
    dict(id="rust-lints-weakened", why="shipped Rust config no longer flags undocumented items",
         file="instructions/lint/rust-cargo-lints.toml", old='undocumented_unsafe_blocks = "deny"',
         new='undocumented_unsafe_blocks = "warn"', needs="cargo"),
    dict(id="rust-gate-imports-style-policy", why="Rust gate goes back to failing on clippy style warnings",
         file=GUIDE, old="`cargo clippy --all-targets -- -D missing_docs`",
         new="`cargo clippy --all-targets -- -D warnings`", needs="cargo"),
    dict(id="ruff-convention-changed", why="shipped ruff config enforces a different docstring style than the guide",
         file="instructions/lint/ruff-docstrings.toml", old='convention = "google"',
         new='convention = "numpy"', needs="ruff"),
    dict(id="skill-names-missing-script", why="a skill tells the agent to run a script that is not in its folder",
         file="skills/annotate-code/SKILL.md", old="(`scripts/comment_load.py`, next to the checker)",
         new="(`scripts/comment_count.py`, next to the checker)"),
    dict(id="voice-section-renumbered", why="the guide's Voice section stops being section 10, which the skill and counter cite",
         file=GUIDE, old="## 10. Voice: write for a reader with a small working memory", new="## 11. Voice"),
    # ---- known gaps: need a reader, not a test ----------------------------------------
    dict(id="rule-reworded-in-guide-only", gap=True,
         why="a rule's meaning changes in the guide while the AGENTS.md summary keeps the old wording "
             "(MAINTENANCE.md section 2 asks for this cross-check by hand)",
         file=GUIDE, old="## 3. Prohibited comments", new="## 3. Prohibited comments\n\nChange history is now allowed.\n"),
    dict(id="skill-step-edited-in-repo-only", gap=True,
         why="a skill is edited here but not in the Claude account (caught later by sync-skills-repo's "
             "classifier, not by these tests)",
         file="skills/distill-spec/SKILL.md", old="## Why this skill exists", new="## Why this skill exists now"),
]


# Mutation id -> the test that catches it, as `module.Class.test`. Used for test selection
# only: a wrong or missing entry costs time, never a wrong verdict. The audit prints the
# entries to add or correct.
CAUGHT_BY: dict[str, str] = {
    "scan-dot-folders":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "trust-any-file":
        "test_install.TestEngineeringGuides.test_projects_own_guide_of_the_same_name_is_a_conflict",
    "ignore-local-edits":
        "test_install.TestLuaChecker.test_edited_copy_blocks_the_update_and_other_scripts_are_untouched",
    "write-despite-conflicts":
        "test_install.TestAgentsAndClaudeFiles.test_customized_legacy_section_blocks_the_whole_run_until_forced",
    "force-does-nothing":
        "test_install.TestAgentsAndClaudeFiles.test_customized_legacy_section_blocks_the_whole_run_until_forced",
    "check-writes": "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "drop-project-heading":
        "test_install.TestAgentsAndClaudeFiles.test_numbered_legacy_section_is_adopted_and_keeps_its_heading",
    "adopt-any-section":
        "test_install.TestAgentsAndClaudeFiles.test_customized_legacy_section_blocks_the_whole_run_until_forced",
    "write-through-claude-symlink": "test_install.TestAgentsAndClaudeFiles.test_claude_md_variants",
    "lose-exec-bit": "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "manifest-churn":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "clobber-cargo-lints":
        "test_install.TestLinterConfigs.test_cargo_with_its_own_lints_or_a_workspace_is_left_alone",
    "clobber-ruff-config":
        "test_install.TestExtensionTables.test_one_lint_config_entry_supports_a_new_language",
    "link-committed-with-backslashes":
        "test_install.TestLinkSeparators.test_links_are_native_on_disk_and_portable_in_the_commit",
    "link-written-with-slashes":
        "test_install.TestLinkSeparators.test_links_are_native_on_disk_and_portable_in_the_commit",
    "unusable-link-kept":
        "test_install.TestLinkSeparators.test_links_are_native_on_disk_and_portable_in_the_commit",
    "stale-backslash-link-kept":
        "test_install.TestLinkSeparators.test_links_are_native_on_disk_and_portable_in_the_commit",
    "harness-link-ignores-depth":
        "test_install.TestExtensionTables.test_one_harness_entry_supports_a_new_harness",
    "lint-table-names-missing-template":
        "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "keep-dropped-files":
        "test_install.TestCommit.test_install_then_update_are_committed_with_the_agreed_messages",
    "install-into-self": "test_install.TestFreshInstall.test_refuses_to_install_into_the_source",
    "guide-installed-elsewhere":
        "test_install.TestCommit.test_commit_refused_by_git_is_reported_and_files_stay_installed",
    "forget-excluded-skills":
        "test_install.TestSkills.test_left_out_skill_is_removed_remembered_and_restorable",
    "personal-skills-for-everyone": "test_install.TestFreshInstall.test_layout_manifest_and_working_checker",
    "unreviewed-skill-is-portable":
        "test_install.TestSkills.test_new_skill_in_the_source_reaches_installed_projects",
    "no-claude-only-note": "test_install.TestSkills.test_every_skill_but_the_personal_ones_by_default",
    "stale-skill-link-kept":
        "test_install.TestSkills.test_left_out_skill_is_removed_remembered_and_restorable",
    "core-skill-droppable": "test_install.TestSkills.test_core_skill_cannot_be_left_out",
    "skill-without-rule": "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "personal-skill-made-public":
        "test_repo_hygiene.TestRepoHygiene.test_readme_personal_table_matches_the_installer",
    "commit-sweeps-in-user-work":
        "test_install.TestCommit.test_users_own_uncommitted_work_stays_out_of_the_commit",
    "commit-through-the-real-index":
        "test_install.TestCommit.test_commit_refused_by_git_is_reported_and_files_stay_installed",
    "dont-add-ignored":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "always-says-installed":
        "test_install.TestCommit.test_install_then_update_are_committed_with_the_agreed_messages",
    "check-misses-uncommitted-install":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "commit-loses-exec-bit":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "personal-defaults-for-everyone":
        "test_install.TestProjectAndPersonalInstructions.test_project_rules_go_in_agents_md_and_no_separate_file_is_made",
    "lua-checker-makes-project-python":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "lua-checker-installed-elsewhere":
        "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "lua-checker-needs-no-luarc":
        "test_install.TestLinterConfigs.test_existing_linter_configs_are_never_touched",
    "engineering-section-not-installed":
        "test_install.TestEngineeringGuides.test_install_from_before_the_guides_gains_them_on_update",
    "agentic-guides-for-everyone":
        "test_install.TestEngineeringGuides.test_universal_guide_section_and_gate_in_every_project",
    "agentic-section-without-guides":
        "test_install.TestEngineeringGuides.test_with_agentic_adds_both_guides_and_is_remembered",
    "forget-with-agentic":
        "test_install.TestEngineeringGuides.test_with_agentic_adds_both_guides_and_is_remembered",
    "gate-script-only-with-a-language":
        "test_install.TestEngineeringGuides.test_gate_reports_a_home_directory_path_in_the_project",
    "gate-script-installed-elsewhere":
        "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "engineering-gate-renamed-in-guide":
        "test_repo_hygiene.TestRepoHygiene.test_engineering_gate_command_agrees_everywhere",
    "engineering-section-cites-missing-section":
        "test_repo_hygiene.TestRepoHygiene.test_engineering_guide_sections_keep_their_meaning",
    "rule-file-loses-trigger":
        "test_repo_hygiene.TestRepoHygiene.test_rule_files_declare_a_trigger_antigravity_accepts",
    "rule-file-trigger-camelcase":
        "test_repo_hygiene.TestRepoHygiene.test_rule_files_declare_a_trigger_antigravity_accepts",
    "agents-section-grows":
        "test_repo_hygiene.TestRepoHygiene.test_agents_sections_stay_short_and_say_when_to_read_the_guide",
    "agents-section-loses-trigger":
        "test_repo_hygiene.TestRepoHygiene.test_agents_sections_stay_short_and_say_when_to_read_the_guide",
    "engineering-guide-renumbered":
        "test_repo_hygiene.TestRepoHygiene.test_engineering_guide_sections_keep_their_meaning",
    "agentic-section-cites-missing-section":
        "test_repo_hygiene.TestRepoHygiene.test_engineering_guide_sections_keep_their_meaning",
    "guide-fails-its-own-gate":
        "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "guide-points-into-dexiotites":
        "test_repo_hygiene.TestRepoHygiene.test_installed_guides_do_not_point_into_this_repo",
    "paths-checker-misses-macos":
        "test_check_portable_paths.TestPattern.test_every_finding_on_a_line_is_reported_with_its_line_number",
    "paths-checker-flags-placeholders":
        "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "paths-checker-flags-urls":
        "test_check_portable_paths.TestPattern.test_paths_that_only_contain_the_word_are_not_findings",
    "paths-checker-no-allow-mark":
        "test_check_portable_paths.TestPattern.test_allow_mark_accepts_its_own_line_only",
    "paths-checker-no-ignore-file":
        "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "paths-checker-reads-ignored-files":
        "test_check_portable_paths.TestFileSelection.test_git_decides_which_files_are_read",
    "mdwidth-wraps-tables": "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "mdwidth-wraps-code": "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "mdwidth-breaks-inline-code":
        "test_repo_hygiene.TestRepoHygiene.test_repo_passes_its_own_engineering_gate",
    "mdwidth-loses-list-indent":
        "test_check_markdown_width.TestFindings.test_indented_text_under_a_list_item_is_prose",
    "mdwidth-creates-list":
        "test_check_markdown_width.TestFix.test_a_break_never_creates_a_list_a_heading_or_a_quotation",
    "mdwidth-drops-forced-break":
        "test_check_markdown_width.TestFilesAndCommandLine.test_fix_reports_what_it_could_not_repair",
    "mdwidth-checks-installed-files":
        "test_check_markdown_width.TestFilesAndCommandLine.test_installed_files_ignored_files_and_links_are_left_out",
    "mdwidth-not-installed":
        "test_install.TestEngineeringGuides.test_universal_guide_section_and_gate_in_every_project",
    "mdwidth-gate-missing-from-section":
        "test_repo_hygiene.TestRepoHygiene.test_engineering_gate_command_agrees_everywhere",
    "lua-checker-misses-locals":
        "test_check_lua_docs.TestRules.test_annotations_alone_are_not_a_description",
    "lua-checker-misses-assigned":
        "test_check_lua_docs.TestRules.test_every_way_of_naming_a_function_needs_a_doc_comment",
    "lua-checker-reads-strings-as-code":
        "test_check_lua_docs.TestScanner.test_declarations_inside_strings_are_not_code",
    "lua-checker-reads-comments-as-code":
        "test_check_lua_docs.TestScanner.test_declarations_inside_comments_are_not_code",
    "lua-checker-no-header-rule": "test_check_lua_docs.TestFileSelection.test_exit_codes_and_output",
    "lua-checker-no-param-rule": "test_check_lua_docs.TestRules.test_each_parameter_needs_a_param_line",
    "lua-checker-ignores-luarc":
        "test_check_lua_docs.TestFileSelection.test_folders_the_language_server_ignores_are_skipped",
    "lua-checker-scans-ignored-files":
        "test_check_lua_docs.TestFileSelection.test_files_git_ignores_are_skipped",
    "lua-gate-loses-checker":
        "test_install.TestLuaChecker.test_installed_checker_runs_with_the_guides_command",
    "lua-fixture-loses-locals": "test_lint_configs.TestDocLinterConfigs.test_lua_checker",
    "renumber-guide": "test_repo_hygiene.TestRepoHygiene.test_guide_section_numbers_keep_their_meaning",
    "rename-section-heading": "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "section-points-to-missing-path":
        "test_install.TestFreshInstall.test_layout_manifest_and_working_checker",
    "guide-gate-differs": "test_repo_hygiene.TestRepoHygiene.test_finish_gate_commands_agree_everywhere",
    "readme-gate-differs": "test_repo_hygiene.TestRepoHygiene.test_finish_gate_commands_agree_everywhere",
    "lint-config-renamed": "test_repo_hygiene.TestRepoHygiene.test_installer_can_find_what_it_installs",
    "stop-rule-dropped-from-block":
        "test_install.TestStopRuleForUnrunnableChecks.test_every_install_carries_the_stop_rule_in_the_block_and_in_the_guide",
    "stop-rule-loses-its-guard":
        "test_install.TestStopRuleForUnrunnableChecks.test_every_install_carries_the_stop_rule_in_the_block_and_in_the_guide",
    "reader-note-never-planned":
        "test_install.TestReaderSection.test_a_project_without_a_reader_section_gets_a_note_and_the_rule_to_look_for_one",
    "reader-heading-matches-any-mention":
        "test_install.TestReaderSection.test_a_heading_that_only_contains_the_word_does_not_count",
    "prose-load-total-not-counted":
        "test_check_prose_load.TestCompressedProse.test_things_to_hold_in_a_sentence",
    "prose-acronym-never-reported":
        "test_check_prose_load.TestCompressedProse.test_an_acronym_is_reported_once_where_it_is_first_used_without_its_long_form",
    "prose-acronym-reported-every-time":
        "test_check_prose_load.TestCompressedProse.test_an_acronym_is_reported_once_where_it_is_first_used_without_its_long_form",
    "prose-shorthand-not-counted":
        "test_check_prose_load.TestCompressedProse.test_shorthand",
    "prose-comment-end-is-an-arrow":
        "test_check_prose_load.TestCompressedProse.test_shorthand",
    "prose-long-cells-not-counted":
        "test_check_prose_load.TestCompressedProse.test_a_table_with_long_cells_is_reported_once",
    "prose-pointers-not-counted":
        "test_check_prose_load.TestCompressedProse.test_phrases_that_point_off_the_page",
    "prose-bold-label-hides-emphasis":
        "test_check_prose_load.TestCompressedProse.test_phrases_that_point_off_the_page",
    "prose-summary-merges-p1-and-p10":
        "test_check_prose_load.TestCompressedProse.test_the_summary_line_tells_p1_from_p10",
    "writing-rules-not-installed":
        "test_install.TestWritingRules.test_every_install_carries_the_writing_rules_after_the_engineering_rules",
    "summary-shows-the-wrong-flag":
        "test_install.TestFeatureSummary.test_a_default_install_shows_each_feature_with_the_flag_that_changes_it",
    "no-jim-ignored":
        "test_install.TestFeatureSummary.test_each_off_flag_removes_what_its_on_flag_installed_and_forgets_the_choice",
    "no-agentic-ignored":
        "test_install.TestFeatureSummary.test_each_off_flag_removes_what_its_on_flag_installed_and_forgets_the_choice",
    "no-references-ignored":
        "test_install.TestFeatureSummary.test_each_off_flag_removes_what_its_on_flag_installed_and_forgets_the_choice",
    "skill-embeds-a-script-again":
        "test_repo_hygiene.TestRepoHygiene.test_scripts_are_files_and_never_text_inside_a_skill",
    "checker-new-language-undocumented":
        "test_repo_hygiene.TestRepoHygiene.test_checker_languages_are_documented_everywhere",
    "readme-skill-row-removed":
        "test_repo_hygiene.TestRepoHygiene.test_readme_skills_tables_match_skills_directory",
    "doc-names-missing-file": "test_repo_hygiene.TestRepoHygiene.test_repo_paths_named_in_docs_exist",
    "readme-link-broken": "test_repo_hygiene.TestRepoHygiene.test_readme_internal_links_resolve",
    "skill-frontmatter-broken": "test_repo_hygiene.TestRepoHygiene.test_every_skill_has_valid_frontmatter",
    "rust-lints-weakened": "test_lint_configs.TestDocLinterConfigs.test_rust_clippy_and_rustdoc",
    "rust-gate-imports-style-policy":
        "test_repo_hygiene.TestRepoHygiene.test_finish_gate_commands_agree_everywhere",
    "ruff-convention-changed": "test_lint_configs.TestDocLinterConfigs.test_python_ruff",
    "skill-names-missing-script":
        "test_repo_hygiene.TestRepoHygiene.test_scripts_are_files_and_never_text_inside_a_skill",
    "voice-section-renumbered":
        "test_repo_hygiene.TestRepoHygiene.test_guide_section_numbers_keep_their_meaning",
    "legacy-rules-lose-their-pointer":
        "test_install.TestProjectAndPersonalInstructions.test_legacy_file_with_rules_keeps_its_pointer_and_is_never_changed",
    "legacy-file-with-text-deleted":
        "test_install.TestProjectAndPersonalInstructions.test_legacy_file_with_rules_keeps_its_pointer_and_is_never_changed",
    "project-heading-written-into-existing-file":
        "test_install.TestAgentsAndClaudeFiles.test_numbered_legacy_section_is_adopted_and_keeps_its_heading",
    "project-heading-inside-block":
        "test_install.TestFreshInstall.test_layout_manifest_and_working_checker",
    "mdwidth-splits-unfittable-link":
        "test_check_markdown_width.TestFilesAndCommandLine.test_lines_that_pass_over_the_limit_are_named",
    "mdwidth-passes-silently":
        "test_check_markdown_width.TestFilesAndCommandLine.test_lines_that_pass_over_the_limit_are_named",
    "paths-checks-installed-files":
        "test_repo_hygiene.TestRepoHygiene.test_check_scripts_share_one_rule_for_installer_owned_files",
    "lua-checks-installed-files":
        "test_repo_hygiene.TestRepoHygiene.test_check_scripts_share_one_rule_for_installer_owned_files",
    "owned-files-rule-drifts":
        "test_repo_hygiene.TestRepoHygiene.test_check_scripts_share_one_rule_for_installer_owned_files",
    "mdwidth-unused-variable":
        "test_repo_hygiene.TestRepoHygiene.test_shipped_scripts_pass_ruff_as_a_project_would_run_it",
    "paths-empty-run-looks-clean":
        "test_check_portable_paths.TestFileSelection.test_clean_files_report_checked_count_and_skip_binary",
    "paths-count-includes-binary":
        "test_check_portable_paths.TestFileSelection.test_clean_files_report_checked_count_and_skip_binary",
    "report-pointer-missing-from-block":
        "test_repo_hygiene.TestRepoHygiene.test_projects_are_told_how_to_report_upstream",
    "report-pointer-missing-from-script":
        "test_repo_hygiene.TestRepoHygiene.test_projects_are_told_how_to_report_upstream",
    "report-command-names-wrong-repo":
        "test_repo_hygiene.TestRepoHygiene.test_projects_are_told_how_to_report_upstream",
    "report-cloud-command-missing":
        "test_repo_hygiene.TestRepoHygiene.test_projects_are_told_how_to_report_upstream",
    "report-guide-forgets-the-skill":
        "test_repo_hygiene.TestRepoHygiene.test_projects_are_told_how_to_report_upstream",
    "installed-scripts-make-project-python":
        "test_install.TestCommit.test_dont_add_leaves_everything_uncommitted_until_a_later_run",
    "guide-keeps-other-languages-blocks":
        "test_repo_hygiene.TestRepoHygiene.test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate",
    "guide-keeps-other-languages-rows":
        "test_repo_hygiene.TestRepoHygiene.test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate",
    "no-lang-forgotten":
        "test_install.TestLanguages.test_lang_and_no_lang_are_remembered",
    "new-language-not-noticed":
        "test_install.TestLanguages.test_a_language_that_appears_later_is_noticed_and_added",
    "left-out-language-nagged":
        "test_install.TestLanguages.test_lang_and_no_lang_are_remembered",
    "gate-language-table-drifts":
        "test_repo_hygiene.TestRepoHygiene.test_gate_script_knows_the_same_languages_as_the_installer",
    "guide-without-general-rules":
        "test_install.TestLanguages.test_other_languages_get_the_general_rules",
    "references-installed-by-default":
        "test_repo_hygiene.TestRepoHygiene.test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate",
    "references-leave-no-link":
        "test_repo_hygiene.TestRepoHygiene.test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate",
    "with-references-forgotten":
        "test_install.TestLanguages.test_with_references_keeps_the_reading_for_the_maintainer_and_is_remembered",
    "cpp-raw-string-ends-early":
        "test_comment_diff_check.TestCppStrip.test_raw_strings_end_only_at_their_delimiter",
    "cpp-spliced-comment-ends-early":
        "test_comment_diff_check.TestCppStrip.test_line_splices",
    "cpp-directive-line-end-lost":
        "test_comment_diff_check.TestCppStrip.test_preprocessor_directives_keep_their_line_ends",
    "cpp-digit-separator-opens-literal":
        "test_comment_diff_check.TestCppStrip.test_prefixed_literals_and_digit_separators",
    "cpp-header-name-read-as-comment":
        "test_comment_diff_check.TestCppStrip.test_preprocessor_directives_keep_their_line_ends",
    "cpp-not-dispatched":
        "test_comment_diff_check.TestCppStrip.test_block_comments_do_not_nest_and_unterminated_literals_stop_at_the_line_end",
    "cpp-gate-passes-without-doxygen":
        "test_lint_configs.TestCppGate.test_a_gate_that_could_not_run_does_not_pass",
    "cpp-gate-misses-undocumented-file":
        "test_lint_configs.TestCppGate.test_findings_are_doxygens_warnings_and_files_without_a_file_comment",
    "cpp-gate-ignores-doxygen-failure":
        "test_lint_configs.TestCppGate.test_a_gate_that_could_not_run_does_not_pass",
    "cpp-gate-checks-vendored-code":
        "test_lint_configs.TestCppGate.test_clean_project_passes_and_doxygen_gets_only_the_projects_files",
    "cpp-doxygen-note-missing":
        "test_install.TestLanguages.test_cpp_project_gets_its_rules_its_gate_and_a_note_when_doxygen_is_missing",
    "cpp-voice-score-skips-line-comments":
        "test_comment_load.TestSentenceRules.test_each_supported_language_is_read",
    "js-template-text-read-as-code":
        "test_comment_diff_check.TestJsStrip.test_template_literals_keep_text_and_lex_their_expressions",
    "js-line-end-lost": "test_comment_diff_check.TestJsStrip.test_line_breaks_that_can_end_a_statement_are_kept",
    "js-param-wrapping-rejected":
        "test_comment_diff_check.TestJsStrip.test_comments_and_parameter_wrapping_are_not_code",
    "js-not-dispatched": "test_repo_hygiene.TestRepoHygiene.test_checker_languages_are_documented_everywhere",
    "js-gate-accepts-missing-doc": "test_lint_configs.TestJsGate.test_gate",
    "js-gate-accepts-missing-header": "test_check_js_docs.TestWhatNeedsADocComment.test_file_header",
    "js-gate-skips-methods": "test_lint_configs.TestJsGate.test_gate",
    "js-gate-not-installed": "test_install.TestLanguages.test_typescript_and_javascript_share_one_gate_script",
    "js-counted-as-other-language":
        "test_install.TestLanguages.test_typescript_and_javascript_share_one_gate_script",
    "js-voice-score-skips-jsdoc": "test_comment_load.TestSentenceRules.test_each_supported_language_is_read",
    "js-regex-read-as-division":
        "test_comment_diff_check.TestJsStrip.test_regular_expressions_are_not_comments_and_division_is_not_a_regex",
    "js-division-read-as-regex":
        "test_comment_diff_check.TestJsStrip.test_regular_expressions_are_not_comments_and_division_is_not_a_regex",
    "js-gate-header-documents-first-declaration":
        "test_check_js_docs.TestWhatNeedsADocComment.test_classes_and_their_methods",
    "js-gate-accepts-missing-param":
        "test_check_js_docs.TestWhatNeedsADocComment.test_each_plain_parameter_needs_a_param_line",
    "js-gate-reads-strings-as-code": "test_check_js_docs.TestTextThatIsNotCode.test_code_after_such_text_is_still_read",
    "js-gate-reads-regex-as-code": "test_check_js_docs.TestTextThatIsNotCode.test_code_after_such_text_is_still_read",
    "js-gate-reads-templates-as-code":
        "test_check_js_docs.TestTextThatIsNotCode.test_declarations_inside_literals_and_comments_are_ignored",
    "js-gate-checks-private-methods": "test_check_js_docs.TestWhatNeedsADocComment.test_classes_and_their_methods",
    "js-gate-checks-nested-functions":
        "test_check_js_docs.TestWhatNeedsADocComment.test_nested_functions_are_not_checked",
    "js-gate-checks-every-overload":
        "test_check_js_docs.TestWhatNeedsADocComment.test_only_the_first_overload_is_checked",
    "js-gate-checks-vendored-code": "test_check_js_docs.TestFilesAndCommandLine.test_which_files_are_read",
    "js-gate-checks-declaration-files": "test_check_js_docs.TestFilesAndCommandLine.test_which_files_are_read",
    "md-split-table-row-passes":
        "test_check_markdown_width.TestTableRows.test_a_row_split_across_lines_is_a_finding",
    "md-escaped-pipe-splits-cell":
        "test_check_markdown_width.TestTableRows.test_rows_with_as_many_cells_as_the_header_pass_at_any_length",
    "md-table-runs-past-blank-line":
        "test_check_markdown_width.TestTableRows.test_where_a_table_ends",
    "md-fix-joins-table-row":
        "test_check_markdown_width.TestTableRows.test_text_that_runs_on_from_a_table_is_a_one_cell_row",
    "md-code-read-as-table":
        "test_check_markdown_width.TestTableRows.test_what_is_not_a_table",
    "md-table-row-reported-twice":
        "test_check_markdown_width.TestTableRows.test_text_that_runs_on_from_a_table_is_a_one_cell_row",
    "bug-gate-python-version-lost":
        "test_check_bug_patterns.TestWithStandInTools.test_ruff_checks_against_the_projects_python_version",
    "bug-gate-biome-new-key-on-old-version":
        "test_check_bug_patterns.TestWithStandInTools.test_biome_settings_use_the_key_its_version_knows",
    "bug-gate-biome-deprecated-key":
        "test_check_bug_patterns.TestWithStandInTools.test_biome_settings_use_the_key_its_version_knows",
    "bug-gate-tool-only-on-path":
        "test_check_bug_patterns.TestWithStandInTools.test_a_tool_outside_the_path_is_found_in_the_project_and_the_home_folder",
    "js-gate-param-type-cut-at-first-brace":
        "test_check_js_docs.TestWhatNeedsADocComment.test_each_plain_parameter_needs_a_param_line",
    "bug-gate-not-in-agents-rule":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
    "missing-tool-is-only-a-note":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
    "prose-score-fails-the-run":
        "test_check_prose_load.TestFilesAndCommandLine.test_findings_never_fail_the_run",
    "prose-score-long-sentence-uncounted":
        "test_check_prose_load.TestRules.test_sentence_length",
    "prose-score-code-names-uncounted":
        "test_check_prose_load.TestRules.test_code_names",
    "prose-score-counts-records":
        "test_check_prose_load.TestTextLeftOut.test_records_and_references_sections",
    "prose-score-skips-rest-of-file":
        "test_check_prose_load.TestTextLeftOut.test_records_and_references_sections",
    "prose-score-counts-tables-and-quotes":
        "test_check_prose_load.TestTextLeftOut.test_text_that_is_not_prose",
    "prose-score-counts-mentioned-filler":
        "test_check_prose_load.TestRules.test_filler",
    "prose-score-reads-installed-guides":
        "test_check_prose_load.TestFilesAndCommandLine.test_which_files_are_read",
    "paths-single-file-rejected":
        "test_check_portable_paths.TestFileSelection.test_single_file_path",
    "md-single-file-rejected":
        "test_check_markdown_width.TestFilesAndCommandLine.test_single_file_path_and_fix",
    "md-fix-rewraps-any-named-file":
        "test_check_markdown_width.TestFilesAndCommandLine.test_a_named_file_that_is_not_markdown_is_refused_and_left_as_it_is",
    "prose-score-single-file-rejected":
        "test_check_prose_load.TestFilesAndCommandLine.test_single_file_path",
    "readme-section-missing":
        "test_install.TestLanguages.test_readme_gets_a_section_that_points_to_what_was_installed",
    "readme-created-unasked":
        "test_install.TestLanguages.test_a_missing_or_damaged_readme_is_warned_about_and_left_alone",
    "readme-section-duplicated":
        "test_install.TestLanguages.test_readme_gets_a_section_that_points_to_what_was_installed",
    "readme-text-after-section-lost":
        "test_install.TestLanguages.test_readme_gets_a_section_that_points_to_what_was_installed",
    "readme-damaged-markers-overwritten":
        "test_install.TestLanguages.test_a_missing_or_damaged_readme_is_warned_about_and_left_alone",
    "readme-lists-advice-as-a-check":
        "test_install.TestLanguages.test_readme_gets_a_section_that_points_to_what_was_installed",
    "writing-guide-not-installed":
        "test_install.TestLanguages.test_writing_guide_is_installed_and_the_rules_say_when_to_read_it",
    "conflict-report-not-printed":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_is_followed_by_its_source_and_a_diff",
    "conflict-source-not-named":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_is_followed_by_its_source_and_a_diff",
    "conflict-diff-against-the-raw-guide":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_with_a_compiled_guide_is_diffed_against_the_compiled_text",
    "conflict-diff-never-cut":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_with_a_compiled_guide_is_diffed_against_the_compiled_text",
    "conflict-full-diff-ignored":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_with_a_compiled_guide_is_diffed_against_the_compiled_text",
    "conflict-diff-of-binary-crashes":
        "test_install.TestUpdatesAndConflicts.test_a_conflict_with_nothing_to_compare_names_the_source_only",
    "installed-file-without-header":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_with_every_option_on",
    "header-above-interpreter-line":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_a_header_goes_where_the_file_type_allows",
    "header-above-frontmatter":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_a_header_goes_where_the_file_type_allows",
    "header-for-unknown-kind-is-empty":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_stamp_and_unstamp",
    "header-breaks-file-names":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_a_header_goes_where_the_file_type_allows",
    "manifest-without-notice":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_with_every_option_on",
    "stamped-copy-unknown-without-manifest":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_a_stamped_file_is_still_known_when_the_manifest_is_lost",
    "import-line-duplicated":
        "test_install.TestAgentsAndClaudeFiles.test_claude_md_variants",
    "import-region-eats-project-text":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_with_every_option_on",
    "agents-marker-silent-on-extending":
        "test_install.TestEveryInstalledFileSaysWhoOwnsIt.test_with_every_option_on",
    "legacy-import-left-behind":
        "test_install.TestProjectAndPersonalInstructions.test_bare_legacy_import_from_an_earlier_install_is_removed",
    "bug-gate-missing-tool-passes":
        "test_check_bug_patterns.TestWithStandInTools.test_a_missing_tool_is_not_a_pass",
    "bug-gate-findings-pass":
        "test_check_bug_patterns.TestWithStandInTools.test_findings_fail_and_name_the_tool",
    "bug-gate-failed-run-passes":
        "test_check_bug_patterns.TestWithStandInTools.test_detekt_and_ruff_statuses_tell_findings_from_a_failed_run",
    "bug-gate-reads-project-settings":
        "test_check_bug_patterns.TestWithStandInTools.test_each_language_gets_its_tool_and_its_own_settings",
    "bug-gate-style-rules":
        "test_check_bug_patterns.TestWithRealTools.test_ruff",
    "bug-gate-clippy-warns-only":
        "test_check_bug_patterns.TestWithStandInTools.test_each_language_gets_its_tool_and_its_own_settings",
    "bug-gate-headers-to-clang-tidy":
        "test_check_bug_patterns.TestWithStandInTools.test_each_language_gets_its_tool_and_its_own_settings",
    "bug-gate-ignores-compile-commands":
        "test_check_bug_patterns.TestWithStandInTools.test_clang_tidy_uses_the_projects_compile_flags",
    "bug-gate-checks-owned-files":
        "test_check_bug_patterns.TestWithStandInTools.test_which_files_are_handed_over",
    "bug-gate-clippy-without-crate":
        "test_check_bug_patterns.TestWithStandInTools.test_a_tool_runs_only_where_its_language_is",
    "bug-gate-one-long-command":
        "test_check_bug_patterns.TestWithStandInTools.test_many_files_go_to_a_tool_in_several_runs",
    "bug-gate-installed-unasked":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
    "bug-gate-not-remembered":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
    "bug-gate-not-announced":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
    "bug-gate-text-in-every-guide":
        "test_repo_hygiene.TestRepoHygiene.test_guide_parts_for_an_installer_option",
    "bug-gate-missing-tool-unsaid":
        "test_install.TestLanguages.test_bug_gate_is_opt_in_announced_remembered_and_removable",
}


def _run_tests(repo: Path, target: str) -> str | None:
    """Run one test module, or one test, in a scratch copy and stop at its first failure.

    Args:
        repo: Root of the scratch copy.
        target: What to run, as unittest names it below `tests.`: a module (`test_install`) or a
            single test (`test_install.TestCommit.test_x`).

    Returns:
        The first failing test as `module.Class.test`, `<target> (crashed)` if the run failed
        without naming a test, or None if it passed.
    """
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    res = subprocess.run([sys.executable, "-m", "unittest", "-f", f"tests.{target}"],
                         cwd=repo, env=env, capture_output=True, text=True)
    if res.returncode == 0:
        return None
    failing = _FAILED_TEST.search(res.stderr)
    return failing.group(1) if failing else f"{target} (crashed)"


def run_suite(repo: Path, first: str | None = None) -> str | None:
    """Run the test modules on a scratch copy, optionally trying one test before the rest.

    Args:
        repo: Root of the scratch copy.
        first: A single test to run before the modules, as `module.Class.test`. When it fails,
            nothing else is run, unless the run named no failing test. This is the test
            selection described in the module docstring.

    Returns:
        The first failing test's name, or None if `first` and every module pass.
    """
    if first:
        failed = _run_tests(repo, first)
        # A run that names no failing test may only mean that `first` no longer exists. That
        # is not evidence, so the modules decide.
        if failed and not failed.endswith("(crashed)"):
            return failed
    for module in MODULES:
        failed = _run_tests(repo, module)
        if failed:
            return failed
    return None


def make_copy(parent: Path, name: str) -> Path:
    """Create one scratch copy of this repository, committed so that git commands work in it.

    Args:
        parent: An existing temporary directory.
        name: Folder name for the copy inside `parent`.

    Returns:
        Root of the copy.
    """
    repo = parent / name
    shutil.copytree(REPO_ROOT, repo, symlinks=True,
                    ignore=shutil.ignore_patterns(".git", "__pycache__", ".ruff_cache"))
    git = ["git", "-c", "user.name=audit", "-c", "user.email=audit@example.com", "-C", str(repo)]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "baseline"], check=True)
    return repo


def audit_one(repo: Path, m: dict) -> tuple[str | None, float]:
    """Plant one mutation in a scratch copy, run the tests, and undo the mutation.

    Args:
        repo: Root of a scratch copy that no other worker is using.
        m: The entry from `MUTATIONS` to apply.

    Returns:
        The name of the test that failed (None if the suite passed), and the seconds taken.

    Raises:
        ValueError: if the mutation is stale; see `apply_mutation`.
    """
    start = time.monotonic()
    saved = apply_mutation(repo, m)
    try:
        caught_by = run_suite(repo, CAUGHT_BY.get(m["id"]))
    finally:
        restore(saved)
    return caught_by, time.monotonic() - start


def mutated_files(m: dict) -> list[str]:
    """Return the files a text mutation is planted in."""
    return [m["file"]]


def apply_mutation(repo: Path, m: dict) -> dict[Path, bytes | None]:
    """Plant one mutation in the scratch copy.

    Args:
        repo: Root of the scratch copy.
        m: The entry from `MUTATIONS` to apply.

    Returns:
        The original bytes of each path touched, for `restore`. None marks a path that did
        not exist before.

    Raises:
        ValueError: if the text to replace does not occur exactly once (the mutation is stale).
    """
    path = repo / m["file"]
    saved: dict[Path, bytes | None] = {path: path.read_bytes()}
    if "rename" in m:
        target = repo / m["rename"]
        saved[target] = None
        path.rename(target)
        return saved
    # A script that a skill embeds is mutated in both places, so that the test of the
    # script's behaviour decides, not the test that the two copies are identical.
    for rel in mutated_files(m):
        target = repo / rel
        saved.setdefault(target, target.read_bytes())
        text = target.read_text(encoding="utf-8")
        if text.count(m["old"]) != 1:
            raise ValueError(f"{m['id']}: expected exactly one match in {rel}, found {text.count(m['old'])}")
        target.write_text(text.replace(m["old"], m["new"]), encoding="utf-8")
    return saved


def restore(saved: dict[Path, bytes | None]) -> None:
    """Undo a planted mutation, keeping each restored file's permission bits.

    Args:
        saved: What `apply_mutation` returned.
    """
    for path, data in saved.items():
        if data is None:
            path.unlink(missing_ok=True)
        elif not path.exists():
            path.write_bytes(data)
        else:
            mode = path.stat().st_mode
            path.write_bytes(data)
            path.chmod(mode)


def main() -> int:
    """Run the audit and print one line per mutation; see the module docstring."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-k", metavar="TEXT", help="only mutations whose id or description contains TEXT")
    ap.add_argument("-j", metavar="N", type=int, default=os.cpu_count() or 1,
                    help="mutations to run at once, each in its own scratch copy (default: one per CPU)")
    ap.add_argument("--timings", action="store_true", help="print the seconds each mutation took")
    args = ap.parse_args()
    chosen = [m for m in MUTATIONS if not args.k or args.k in m["id"] or args.k in m["why"]]
    runnable = [m for m in chosen if not m.get("needs") or shutil.which(m["needs"])]
    stale = [f"{m['id']}: {rel}" for m in runnable if "old" in m
             for rel in mutated_files(m)
             if (REPO_ROOT / rel).read_text(encoding="utf-8").count(m["old"]) != 1]
    if stale:
        print("These mutations are stale: the text they replace is not in the file exactly once.\n"
              "Update each one to match the code as it is now.\n  " + "\n  ".join(stale))
        return 2
    jobs = max(1, min(args.j, len(runnable) or 1))
    started = time.monotonic()

    with tempfile.TemporaryDirectory(prefix="dex-mutation-") as tmp:
        copies: queue.Queue[Path] = queue.Queue()
        for n in range(jobs):
            copies.put(make_copy(Path(tmp), f"repo{n}"))

        def on_free_copy(work: Callable[[Path], T]) -> T:
            """Run `work` on a scratch copy no other thread holds, then hand the copy back."""
            repo = copies.get()
            try:
                return work(repo)
            finally:
                copies.put(repo)

        with ThreadPoolExecutor(max_workers=jobs) as pool:
            # The unmodified copy must pass, or a failure below would prove nothing.
            for failed in pool.map(lambda module: on_free_copy(lambda repo: _run_tests(repo, module)), MODULES):
                if failed:
                    print(f"The unmodified copy fails ({failed}); fix the suite before auditing it.")
                    return 2
            results = dict(zip((m["id"] for m in runnable),
                               pool.map(lambda m: on_free_copy(lambda repo: audit_one(repo, m)), runnable)))

    survived = 0
    relearn: list[str] = []
    for m in chosen:
        if m["id"] not in results:
            print(f"SKIPPED   {m['id']}: needs {m['needs']}")
            continue
        caught_by, seconds = results[m["id"]]
        if m.get("gap"):
            verdict = "KNOWN GAP" if caught_by is None else "CAUGHT*  "
        elif caught_by is None:
            verdict, survived = "SURVIVED ", survived + 1
        else:
            verdict = "CAUGHT   "
            if CAUGHT_BY.get(m["id"]) != caught_by and "(crashed)" not in caught_by:
                relearn.append(f'    "{m["id"]}": "{caught_by}",')
        took = f" [{seconds:.1f}s]" if args.timings else ""
        print(f"{verdict} {m['id']}: {m['why']}{took}" + (f"\n            by {caught_by}" if caught_by else ""))
    if relearn:
        print("\nThese were caught only by the full suite. To make them fast, set these entries in CAUGHT_BY:")
        print("\n".join(relearn))
    print(f"\n{len(results)} mutation(s) in {time.monotonic() - started:.0f}s with {jobs} at a time.")
    print(f"{survived} mutation(s) survived." if survived else "Every non-gap mutation was caught.")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
