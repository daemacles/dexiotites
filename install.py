#!/usr/bin/env python3
"""Install or update the dexiotites standards in one or more projects.

One command does a first install and every later update:

    python3 /path/to/dexiotites/install.py [PROJECT ...]     (default: current directory)

Run without a clone, the script fetches one and reruns itself from it:

    curl -fsSL https://raw.githubusercontent.com/daemacles/dexiotites/main/install.py | python3 -

What it puts in a project. All of it is plain files, so a fresh clone needs nothing else:

    docs/COMMENTING.md                 the commenting standard
    docs/SOFTWARE-ENGINEERING.md       the engineering-practice guide; with `--with-agentic`,
                                       also docs/AGENTIC-ENGINEERING.md and
                                       docs/AGENT-HARNESSES.md
    .agents/skills/<skill>/            every skill in dexiotites' skills/ folder, except the
                                       maintainer's personal ones (those need `--with-jim`)
                                       and any left out with `--no-skill`
    .claude/skills/<skill>             symlink to the folder above, for Claude Code
    AGENTS.md                          the always-loaded rules, in a marked block: one
                                       section per guide. The project's own rules go in the
                                       same file, outside the block, which the installer
                                       never changes
    .agents/rules/                     with `--with-jim`, the maintainer's personal defaults
    CLAUDE.md                          an import line for AGENTS.md, if missing
    doc-linter config                  per language found: Cargo.toml `[lints]` block (Rust),
                                       ruff.toml (Python), .luarc.json and
                                       scripts/check_lua_docs.py (Lua),
                                       scripts/check_cpp_docs.py (C++; it runs Doxygen),
                                       scripts/check_js_docs.py (TypeScript, JavaScript),
                                       config/detekt/detekt-comments.yml (Kotlin)
    scripts/check_bug_patterns.py      with `--with-bug-lints`, a gate that runs each language's
                                       linter (ruff, clippy, clang-tidy, detekt, Biome) for
                                       bug patterns only, with settings it holds itself
    scripts/check_prose_load.py        advice on documents a person reads: counts the
                                       sentence rules of docs/WRITING.md; never fails
    README.md                          a marked section that points to the installed guides,
                                       checks and ignore files; a missing README.md is
                                       warned about and not created
    scripts/check_portable_paths.py    the engineering guide's finish gate, in every project:
    scripts/check_markdown_width.py    no home-directory paths, and Markdown wrapped at 80
    .dexiotites.json                   manifest: source commit, options, hash of each copied file

A project set up by an earlier version keeps its rules in PROJECT_INSTRUCTIONS.md. Not every
harness loads that file. While it holds text, the installer keeps the rule file and the import
line that point agents at it, and prints a note asking for the text to be moved into
AGENTS.md. Once the file is empty or gone, the installer removes the file, the rule file and
the import line.

The guides are compiled for each project. The commenting guide holds the rules for the
languages the project has files in, and general rules for any other language. Every guide's
sections for the human reader (sources, further reading) stay in the dexiotites repository,
with a link in their place; `--with-references` installs them too. `--lang NAME` adds a
language before its first file exists, and `--no-lang NAME` leaves one out; both are
remembered.

It then commits those paths, and only those. The message is
`dexiotites installed to remote @ <hash>`, or `updated` for a later run. The hash is the first
six characters of the dexiotites commit installed. Pass `--dont-add` to leave them uncommitted.

Safety rules:
    - Nothing is written unless every change is safe. A copied file is safe to replace when it
      is unchanged since the last install (manifest hash) or is byte-identical to some version
      dexiotites has shipped (looked up in this clone's git history). Anything else is a
      conflict: the script lists the conflicts, writes nothing and exits 1. Under each it
      prints the dexiotites file its own version comes from and a diff from the project's
      file to that version. `--force` replaces conflicting files.
    - Existing linter configs that the script did not create are never edited; it prints what
      to merge by hand.
    - Running it twice changes nothing the second time.
    - The commit holds the installer's changes and nothing else. Where the installer edits a
      file the project owns (AGENTS.md, CLAUDE.md, Cargo.toml), it commits its edit applied to
      the file's last committed version, so uncommitted work in that file stays uncommitted.
      Other staged or modified files are never included.

Exit codes: 0 done or already current; 1 conflicts, or `--check` found pending changes or an
uncommitted install; 2 usage or environment error, which includes a commit git refused.
Requires Python 3.9 or newer and git.

Extending: each supported doc linter and each agent harness is one entry in the `LINT_CONFIGS`
and `HARNESSES` tables below. The README section "Extending to a new language or harness" lists
the other files a new language or harness touches.
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

SOURCE_URL = "https://github.com/daemacles/dexiotites"
MANIFEST = ".dexiotites.json"
# The skill the commenting standard itself depends on: the `AGENTS.md` section points to it,
# so it cannot be left out.
CORE_SKILL = "annotate-code"
PROJECT_FILE = "PROJECT_INSTRUCTIONS.md"
# Rule files copied from `instructions/rules/` into the project's `.agents/rules/`. Antigravity
# loads a file there only if it starts with frontmatter that names a valid `trigger`; it drops
# any other file without a message. The second is installed only with `--with-jim`.
PROJECT_RULE = "project-instructions.md"
# Follows the marked block in an AGENTS.md that the installer creates, to show where the
# project's own rules go. The installer never reads or changes it afterwards.
PROJECT_RULES_STUB = """
## Project Rules

<!-- This project's own rules for agents go here, outside the dexiotites block.
The installer never changes anything outside that block. -->
"""
JIM_RULE = "jim-defaults.md"
TEMPLATE = Path("instructions") / "AGENTS-commenting-section.md"
# The guides copied into a project's `docs/` folder, and the `AGENTS.md` section that goes
# with each set. The first set is installed everywhere, the second only with `--with-agentic`.
# The commenting section is not listed: it is `TEMPLATE`, and always comes first in the block.
CORE_GUIDES = ("COMMENTING.md", "SOFTWARE-ENGINEERING.md", "WRITING.md")
CORE_SECTION = Path("instructions") / "AGENTS-engineering-section.md"
# How to write to a person. Installed in every project, after the engineering section.
WRITING_SECTION = Path("instructions") / "AGENTS-writing-section.md"
AGENTIC_GUIDES = ("AGENTIC-ENGINEERING.md", "AGENT-HARNESSES.md")
AGENTIC_SECTION = Path("instructions") / "AGENTS-agentic-section.md"

BEGIN = ("<!-- dexiotites:begin (managed by dexiotites install.py: rerun it to update; "
         "edits inside this block are overwritten, so write this project's own rules outside "
         "these markers; to report a fault in it or in an installed file, use the "
         "dex-new-issue skill) -->")
END = "<!-- dexiotites:end -->"
BEGIN_RE = re.compile(r"^<!-- dexiotites:begin\b.*-->\s*$")
# The section heading, with any numbering the project gave it ("## 6. Code Comments ...").
HEADING_RE = re.compile(r"^(#{1,6})\s+(?:\d+(?:\.\d+)*\.?\s+)?Code Comments\b")

TOML_BEGIN = ("# dexiotites:begin doc lints (managed by dexiotites install.py: rerun it to update; "
              "add lints of your own outside these markers)")
TOML_END = "# dexiotites:end"
LINTS_TABLE_RE = re.compile(r"^\[(?:workspace\.)?lints\b", re.MULTILINE)

# Top-level folders never scanned when detecting a project's languages. Dot-folders are
# skipped too, so the installed checker script does not make every project "Python".
SKIP_DIRS = {"target", "build", "node_modules", "dist", "venv", "__pycache__"}


# The languages the commenting guide has rules for, with the file suffixes that mean a project
# uses each. `instructions/lint/check_portable_paths.py` holds a copy, which a test compares.
LANGUAGES: dict[str, tuple[str, ...]] = {
    "Kotlin": (".kt", ".kts"),
    "Rust": (".rs",),
    "Python": (".py",),
    "Lua": (".lua",),
    "C++": (".cpp", ".cc", ".cxx", ".hpp", ".hh", ".hxx", ".ipp", ".h"),
    "TypeScript": (".ts", ".mts", ".cts", ".tsx"),
    "JavaScript": (".js", ".mjs", ".cjs", ".jsx"),
}
# The name the guide's general rules go by, for source in a language not listed above.
OTHER = "Other"
# Suffixes of source files in languages that have no rules of their own.
OTHER_SUFFIXES = (
    ".c", ".go", ".java", ".cs", ".swift", ".m", ".mm", ".rb",
    ".php", ".pl", ".sh", ".bash", ".zsh", ".fish", ".ps1", ".r", ".jl", ".scala", ".dart",
    ".ex", ".exs", ".erl", ".hs", ".ml", ".fs", ".zig", ".nim", ".sql", ".vue", ".svelte",
)
# The markers in a guide that the installer compiles: see `compile_guide`.
ONLY_RE = re.compile(r"^<!-- dexiotites:only ([^>]*?) -->\s*$")
END_ONLY = "<!-- dexiotites:end-only -->"
BY_LANGUAGE = "<!-- dexiotites:by-language -->"
END_BY_LANGUAGE = "<!-- dexiotites:end-by-language -->"
WITH_RE = re.compile(r"^<!-- dexiotites:with ([^>]*?) -->\s*$")
END_WITH = "<!-- dexiotites:end-with -->"
# The parts a guide can hold for an option of this script: marker name -> manifest key.
GUIDE_OPTIONS = {"bug-lints": "with_bug_lints"}
REPO_ONLY = "<!-- dexiotites:repo-only -->"
END_REPO_ONLY = "<!-- dexiotites:end-repo-only -->"
# What an installed guide holds in place of the sections for the human reader.
SOURCES_NOTE = """## Sources

The sources this guide cites by number, and further reading for the human
reader, are in its master copy:
{url}
"""


@dataclass(frozen=True)
class LintConfig:
    """A doc-linter config that is installed into a project as a file of its own.

    Adding an entry to `LINT_CONFIGS` is the installer's whole share of supporting a new
    language. A language may have several entries, one per file to copy. A linter that is
    configured inside a file the project owns cannot be an entry: it needs its own planner that
    edits a marked block, as `plan_cargo_lints` does for Rust.

    Attributes:
        language: Name used in messages.
        suffixes: File suffixes (with the dot) whose presence means the project uses the language.
            Empty for a check that applies to every project, whatever its languages.
        template: The config's file name under `instructions/lint/`.
        dest: Project-relative path the config is installed at. A file at this path never
            counts when the project's languages are detected, so an installed script does
            not make the project one that uses the script's language.
        rivals: File names that, anywhere in the project, mean the project already configures
            this linter itself. The installer then installs nothing and asks for a manual merge.
        rival_markers: `(file name, text)` pairs; a file of that name containing the text is
            also an existing config (a `pyproject.toml` holding a `[tool.ruff` table).
        manual_step: A step the installer cannot do, such as a build-file edit. Printed as a
            note on every run. Empty if there is none.
        tool: A program the gate needs that the installer cannot provide. When it is not on
            the PATH, the installer prints a note on every run. Empty if there is none.
        tool_url: Where to get `tool`; printed with that note.
    """

    language: str
    suffixes: tuple[str, ...]
    template: str
    dest: str
    rivals: tuple[str, ...] = ()
    rival_markers: tuple[tuple[str, str], ...] = ()
    manual_step: str = ""
    tool: str = ""
    tool_url: str = ""


LINT_CONFIGS = (
    LintConfig("Python", (".py",), "ruff-docstrings.toml", "ruff.toml",
               rivals=("ruff.toml", ".ruff.toml"), rival_markers=(("pyproject.toml", "[tool.ruff"),)),
    LintConfig("Lua", (".lua",), "luarc-docs.json", ".luarc.json",
               rivals=(".luarc.json", ".luarc.jsonc")),
    # The checker for the functions lua-language-server passes. It has no rivals: a project
    # with its own `.luarc.json` still gets it.
    LintConfig("Lua", (".lua",), "check_lua_docs.py", "scripts/check_lua_docs.py"),
    # C++ has no config file: the script holds Doxygen's settings and runs it.
    LintConfig("C++", LANGUAGES["C++"], "check_cpp_docs.py", "scripts/check_cpp_docs.py",
               tool="doxygen", tool_url="https://www.doxygen.nl/download.html"),
    # No linter this installer sets up requires doc comments in these two languages, so
    # one script of ours checks both.
    LintConfig("TypeScript and JavaScript", (*LANGUAGES["TypeScript"], *LANGUAGES["JavaScript"]),
               "check_js_docs.py", "scripts/check_js_docs.py"),
    # The finish gate of the engineering guide: two scripts. They are no doc linters, but they
    # are installed, updated and switched off with `--no-lint` the same way.
    LintConfig("Every project", (), "check_portable_paths.py", "scripts/check_portable_paths.py"),
    LintConfig("Every project", (), "check_markdown_width.py", "scripts/check_markdown_width.py"),
    # Advice on documents a person reads (docs/WRITING.md section 10); never a gate.
    LintConfig("Every project", (), "check_prose_load.py", "scripts/check_prose_load.py"),
    LintConfig("Kotlin", (".kt",), "detekt-comments.yml", "config/detekt/detekt-comments.yml",
               manual_step="the detekt Gradle plugin block is a manual edit; see 'Kotlin build "
                           "file' in the dexiotites README"),
)


# The bug-pattern gate: one script, installed with `--with-bug-lints`. It holds each
# linter's settings itself, so nothing is merged into a config the project owns.
BUG_GATE = "scripts/check_bug_patterns.py"
# Program -> (the languages it checks, how to get it). Lua has no entry: its doc gate
# already runs the language server with its default diagnostics on.
BUG_TOOLS = {
    "ruff": (("Python",), "see https://docs.astral.sh/ruff/installation/"),
    "cargo": (("Rust",), "install Rust with clippy from https://rustup.rs/"),
    "clang-tidy": (("C++",), "see https://clang.llvm.org/extra/clang-tidy/"),
    "detekt": (("Kotlin",), "install the detekt command-line program from "
                            "https://detekt.dev/docs/gettingstarted/cli"),
    "biome": (("TypeScript", "JavaScript"),
              "run `npm install --save-dev --save-exact @biomejs/biome` in the project, or without npm put "
              "the standalone program from https://github.com/biomejs/biome/releases on the PATH as `biome` "
              "(the PyPI package named biome is something else)"),
}
# Where a linter is looked for after the PATH, as `check_bug_patterns.py` does: folders of
# the project, then folders of the user's home.
TOOL_DIRS_PROJECT = ("node_modules/.bin", ".venv/bin", "venv/bin")
TOOL_DIRS_HOME = (".local/bin", ".cargo/bin")
BUG_LINTS_INFO = ("INFO: a bug-pattern gate is available for {languages}: rerun with --with-bug-lints. "
                  "Recommended unless this project already runs a linter for bug patterns.")


@dataclass(frozen=True)
class SkillRule:
    """How one skill from dexiotites' `skills/` folder is installed into projects.

    Every skill is installed unless a rule says otherwise. Adding a skill folder to the repo
    therefore needs an entry in `SKILL_RULES` too, and a hygiene test fails until it has one.

    Attributes:
        personal: The skill is written for the maintainer's own setup. It is installed only
            with `--with-jim`.
        needs: The Claude-only tools the skill relies on, as a phrase that completes "uses".
            Printed as a note whenever the skill is installed or updated, because another
            agent may load the skill and then fail at the step that needs them. Empty for a
            skill that works in any agent.
    """

    personal: bool = False
    needs: str = ""


SKILL_RULES = {
    CORE_SKILL: SkillRule(),
    "distill-spec": SkillRule(needs="a subagent tool and Claude's past-chats search when they "
                                    "are present, and asks you to do those steps when they are not"),
    "write-retrospective": SkillRule(),
    "dex-baseline-findings": SkillRule(),
    "dex-distill-learnings": SkillRule(),
    "dex-new-issue": SkillRule(),
    "fix-escaped-defect": SkillRule(),
    "dex-code-review": SkillRule(),
    "dex-cold-read": SkillRule(needs="a subagent tool when one is present, and asks you to run the "
                                     "reader's prompt in a new session when it is not"),
    "dex-dataviz": SkillRule(),
    "prompt-lint": SkillRule(personal=True, needs="the Google Drive connector to read the prompting "
                                                  "guide, and its embedded checklist without it"),
    "prompt-guide-update": SkillRule(personal=True, needs="the Google Drive and Google Docs connectors, "
                                                          "Claude's past-chats search and the "
                                                          "google-workspace skill"),
    "sync-skills-repo": SkillRule(personal=True, needs="the Claude app's synced skills folder "
                                                       "~/.claude/skills/synced/"),
}
# For a skill folder with no entry yet. The note keeps it from being taken as portable.
UNREVIEWED_SKILL = SkillRule(needs="tools that have not been reviewed: it has no entry in "
                                   "dexiotites' SKILL_RULES, so it may rely on Claude-only tools")


@dataclass(frozen=True)
class Harness:
    """What one agent harness needs in order to find the installed rules and skills.

    The installer puts the real content in `AGENTS.md` and `.agents/skills/<name>/`. A harness
    that reads both by itself needs no entry; Antigravity is one. Add an entry to `HARNESSES`
    for a harness that looks somewhere else.

    Attributes:
        name: Name used in messages.
        rules_file: Project-relative file the harness always loads in place of AGENTS.md, or
            empty if it loads AGENTS.md itself.
        import_format: How one import line is written in `rules_file`, with `{path}` standing
            for the imported file. The installer writes one such line for AGENTS.md, one per
            optional rule file, and one for a legacy project instructions file that holds text. Empty if the
            harness has no import syntax: `rules_file` is then created as a symlink to AGENTS.md
            and the other files are not loaded by this harness.
        skills_dir: Project-relative folder the harness discovers skills in, or empty if it
            reads `.agents/skills/` itself. Each installed skill is symlinked into it.
    """

    name: str
    rules_file: str = ""
    import_format: str = ""
    skills_dir: str = ""


# The region in a harness's rules file that holds the installer's import lines.
IMPORTS_BEGIN = ("<!-- dexiotites:begin imports (managed by dexiotites install.py: rerun it to update; "
                 "write lines of your own outside these markers) -->")
IMPORTS_END = "<!-- dexiotites:end imports -->"
IMPORTS_BEGIN_RE = re.compile(r"^<!-- dexiotites:begin imports\b.*-->\s*$")

HARNESSES = (
    Harness("Claude Code", rules_file="CLAUDE.md", import_format="@{path}", skills_dir=".claude/skills"),
)


@dataclass
class Change:
    """One planned effect on a project, or a note for the user.

    Attributes:
        path: Project-relative path the change applies to.
        status: `create`, `update`, `remove`, `unchanged`, `conflict`, `note` or `WARNING`.
            The last two change nothing in the project. A `WARNING` is printed on every run
            while its cause lasts: a program a gate needs is missing.
        detail: Human-readable reason, printed after the path.
        content: New file bytes for `create`/`update` of a regular file.
        executable: Whether the written file gets the executable bit.
        link: Symlink target for `create`/`update` of a symlink (then `content` is None), in
            the form git commits: relative, with `/` on every platform. See `_link_target`.
        managed: Whether the file is recorded in the manifest (copied verbatim from dexiotites).
        staged: Bytes to commit when they must differ from `content`: the installer's edit
            applied to the file's last committed version instead of its working copy.
        track: False when the installer cannot work out what to commit for this path.
        sources: The files in the dexiotites checkout that `content` is made from, as paths
            from its root. Printed with a conflict, so its reader can open what would be
            installed.
    """

    path: str
    status: str
    detail: str = ""
    content: bytes | None = None
    executable: bool = False
    link: str | None = None
    managed: bool = False
    sources: tuple[str, ...] = ()
    staged: bytes | None = None
    track: bool = True


class InstallError(Exception):
    """A usage or environment problem that stops the run with exit code 2."""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    """Run a git command and capture its output; never raises on a non-zero exit.

    Args:
        cwd: Folder git runs in.
        *args: The git subcommand and its arguments.
    """
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)


def _head_text(project: Path, rel: str) -> str | None:
    """Return a file's text as last committed in the project.

    Args:
        project: Root of the target project.
        rel: Project-relative path of the file.

    Returns:
        The committed text; an empty string if the path is not committed (or the project has
        no commits or is not a git repository); None if the committed entry is not a regular
        file (a symlink or submodule).
    """
    listed = _git(project, "ls-tree", "HEAD", "--", rel).stdout.split()
    if not listed:
        return ""
    if not listed[0].startswith("100"):
        return None
    return _git(project, "show", f"HEAD:{rel}").stdout


def _set_staged(project: Path, change: Change, edit: Callable[[str], str | None]) -> Change:
    """Work out what to commit for a file the project owns and the installer edits in place.

    Args:
        project: Root of the target project.
        change: The planned change to the working copy; updated in place and returned.
        edit: The installer's edit as a function of the file's text. It is applied here to the
            committed version. Returning None, or raising InstallError, means the edit cannot
            be applied to that version; the path is then left for the user to commit.
    """
    head = _head_text(project, change.path)
    try:
        text = None if head is None else edit(head)
    except InstallError:
        text = None
    if text is None:
        change.track = False
    else:
        change.staged = text.encode("utf-8")
    return change


def was_ever_shipped(source: Path, data: bytes) -> bool:
    """Report whether some contents match a file version in the source's git history.

    This is how an unmanifested file from an older, hand-made install is told apart from a
    file the project wrote or edited itself.

    Args:
        source: Root of the dexiotites checkout.
        data: Current contents of the project's file.

    Returns:
        True if the source's git object store holds a blob with these contents. False when it
        does not, or when the source is not a git checkout (no history to consult).
    """
    blob = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    return _git(source, "cat-file", "-e", blob).returncode == 0


# --------------------------------------------------------------------------- managed-file header

# The manifest is JSON, so its notice is a key. It is the one file with nothing to extend.
MANIFEST_NOTICE = ("The dexiotites installer writes this file and replaces it on every run. It records "
                   "what was installed, from which commit and with which options, and the installed "
                   "check scripts read its list of files. Do not edit it. To change what is installed, "
                   "rerun install.py with other options.")
# Stands in every file the installer owns as a whole. A marked region does the same job in a
# file the installer shares with the project (AGENTS.md, README.md, Cargo.toml, CLAUDE.md).
MANAGED = "dexiotites:managed"
_HASH_COMMENT = (".py", ".toml", ".yml", ".yaml")
_STAMP_HASH = re.compile(rf"^# {MANAGED}\..*\n(?:#   .*\n)*", re.MULTILINE)
_STAMP_HTML = re.compile(rf"^<!-- {MANAGED}\..*?-->\n\n?", re.MULTILINE | re.DOTALL)


def how_to_extend(rel: str, text: str) -> str:
    """Say what a project does in place of editing a file the installer owns.

    Args:
        rel: The file's path in the project.
        text: The file's text, read for the name of a check script's ignore file.

    Returns:
        One or two sentences for the file's header.

    Raises:
        InstallError: if the path is of no kind the installer has an answer for. A new kind
            of installed file needs its answer written here before it can ship.
    """
    if rel.startswith("docs/"):
        return ("To add a rule for this project, or make one stricter, write it in AGENTS.md, "
                "outside the dexiotites markers.")
    if rel.startswith(".agents/skills/"):
        return ("To change this skill for this project alone, copy its folder under another name "
                "and edit the copy; the installer's --no-skill option leaves this one out.")
    if rel.startswith(".agents/rules/"):
        return "To add rules of your own, write another file in this folder."
    if re.fullmatch(r"scripts/check_\w+\.py", rel):
        ignore = re.search(r'^IGNORE_FILE = "([^"]+)"', text, re.MULTILINE)
        where = f"its ignore file, {ignore.group(1)}" if ignore else "the way its text below describes"
        return f"To leave files out of this check, name them in {where}."
    if any(rel == cfg.dest for cfg in LINT_CONFIGS):
        return ("To keep settings of your own for this tool, rerun the installer with --no-lint, "
                "which leaves this file to the project, and keep these settings in it.")
    raise InstallError(f"{rel}: the installer has no managed-file header for this kind of file")


def stamp(rel: str, data: bytes) -> bytes:
    """Put the managed-file header into a file the installer is about to install.

    The header says three things: the installer owns the file, an edit to it stops the next
    update, and what to do in place of editing it. Its first words are `MANAGED`.

    Args:
        rel: The file's path in the project. Its suffix decides the header's form.
        data: The file's bytes as dexiotites holds them, or as compiled for the project.

    Returns:
        The bytes to install. `#` comment lines go at the top of a Python, TOML or YAML file,
        below an interpreter line. An HTML comment goes at the top of a Markdown file, below
        any frontmatter, since frontmatter must come first. A JSON file cannot hold a comment
        and gets a first key named `MANAGED`, after `$schema` if it has one.

    Raises:
        InstallError: if the file is of a type that can hold none of these, or of a kind
            `how_to_extend` does not know.
    """
    text = data.decode("utf-8")
    notice = (f"{MANAGED}. The dexiotites installer owns this file and replaces it on update. An "
              f"edit made here is reported as a conflict and stops the update. {how_to_extend(rel, text)} "
              "To change this file for every project, report it with the dex-new-issue skill.")
    suffix = Path(rel).suffix
    if suffix == ".json":
        settings = json.loads(text)
        head = {key: settings[key] for key in ("$schema",) if key in settings}
        body = {key: value for key, value in settings.items() if key not in ("$schema", MANAGED)}
        stamped = {**head, MANAGED: notice.split(". ", 1)[1], **body}
        return (json.dumps(stamped, indent=2) + "\n").encode("utf-8")
    lines = textwrap.wrap(notice, width=76, break_on_hyphens=False)
    if suffix in _HASH_COMMENT:
        block = "".join(f"# {line}\n" if n == 0 else f"#   {line}\n" for n, line in enumerate(lines))
        skip = text.index("\n") + 1 if text.startswith("#!") else 0
    elif suffix == ".md":
        block = "<!-- " + "\n".join(lines) + " -->\n\n"
        closing = re.match(r"---\n.*?\n---\n+", text, re.DOTALL)
        skip = closing.end() if closing else 0
    else:
        raise InstallError(f"{rel}: the installer cannot put a managed-file header in a {suffix or 'plain'} file")
    return (text[:skip] + block + text[skip:]).encode("utf-8")


def unstamp(data: bytes) -> bytes:
    """Take the managed-file header out of a text file's bytes, if it has one.

    Args:
        data: A file's bytes.

    Returns:
        The bytes without the `#` or HTML comment that `stamp` writes; unchanged when there is
        none, or when the bytes are not text. A JSON file is returned as it is.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return data
    return _STAMP_HTML.sub("", _STAMP_HASH.sub("", text, count=1), count=1).encode("utf-8")


def source_commit(source: Path) -> str:
    """Return the commit the source checkout is at, marked if it has local changes.

    Returns:
        The full commit hash, with `+dirty` appended when shipped files have uncommitted
        changes, or `unknown` when the source is not a git checkout.
    """
    head = _git(source, "rev-parse", "HEAD")
    if head.returncode != 0:
        return "unknown"
    dirty = _git(source, "status", "--porcelain", "--", "instructions", "skills", "install.py")
    return head.stdout.strip() + ("+dirty" if dirty.stdout.strip() else "")


def project_files(project: Path) -> list[str]:
    """List the project's own files as relative paths, for language detection.

    In a git repository the list is git's view: tracked files plus untracked files that are not
    ignored. Elsewhere the tree is walked. Dot-folders and build folders are left out.
    """
    listed = _git(project, "ls-files", "--cached", "--others", "--exclude-standard")
    if listed.returncode == 0:
        paths = listed.stdout.splitlines()
    else:
        paths = [str(p.relative_to(project)) for p in project.rglob("*") if p.is_file()]
    keep = []
    for rel in paths:
        parts = Path(rel).parts
        if any(part.startswith(".") or part in SKIP_DIRS for part in parts[:-1]):
            continue
        keep.append(rel)
    return keep


def load_manifest(project: Path) -> dict:
    """Read the project's manifest, or return an empty one if none exists.

    Raises:
        InstallError: if the manifest exists but is not valid JSON.
    """
    path = project / MANIFEST
    if not path.is_file():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise InstallError(f"{path} is not valid JSON ({exc}); fix or delete it") from exc


# --------------------------------------------------------------------------- languages


def detect_languages(files: list[str], owned: set[str]) -> list[str]:
    """Work out which languages a project is written in, from its file suffixes.

    Args:
        files: The project's own files, from `project_files`.
        owned: Paths the installer put there or is about to. They say nothing about the
            project: an installed Python script does not make it a Python project.

    Returns:
        Names from `LANGUAGES`, in that table's order, followed by `OTHER` when the project
        has source in a language without rules of its own. Empty for a project with no
        source files; `choose_languages` then falls back to `OTHER`.
    """
    suffixes = {Path(f).suffix.lower() for f in files if f not in owned}
    found = [name for name, wanted in LANGUAGES.items() if suffixes.intersection(wanted)]
    if suffixes.intersection(OTHER_SUFFIXES):
        found.append(OTHER)
    return found


def choose_languages(detected: list[str], manifest: dict, add: list[str],
                     drop: list[str]) -> tuple[list[str], list[str], list[str]]:
    """Apply `--lang` and `--no-lang`, and the same choices remembered from earlier runs.

    Args:
        detected: The result of `detect_languages`.
        manifest: The project's current manifest.
        add: Language names from `--lang`: guidance to install though no file was found.
        drop: Language names from `--no-lang`: guidance to leave out though files exist.

    Returns:
        The languages to install guidance for, in the guide's order; the names added by
        choice; and the names left out by choice. The last two go in the manifest. When
        nothing is left, the first is `[OTHER]`, so that no guide is without language rules.

    Raises:
        InstallError: if a name is not a language the guide knows.
    """
    known = {name.lower(): name for name in (*LANGUAGES, OTHER)}

    def canonical(names: list[str]) -> list[str]:
        unknown = [n for n in names if n.lower() not in known]
        if unknown:
            raise InstallError(f"unknown language: {', '.join(unknown)}. Known: {', '.join(known.values())}")
        return [known[n.lower()] for n in names]

    add, drop = canonical(add), canonical(drop)
    added = [n for n in known.values()
             if (n in add or n in manifest.get("languages_added", [])) and n not in drop]
    excluded = [n for n in known.values()
                if (n in drop or n in manifest.get("languages_excluded", [])) and n not in add]
    chosen = [n for n in known.values() if (n in detected or n in added) and n not in excluded]
    return chosen or [OTHER], added, excluded


def compile_guide(text: str, languages: list[str], where: str = "guide", references: bool = False,
                  options: tuple[str, ...] = ()) -> str:
    """Return a guide with only the parts for the given languages, and no markers.

    A guide's master holds rules for every language. Two kinds of marker, each on a line of
    its own, say which lines belong to which:

    - `<!-- dexiotites:only Kotlin, Rust -->` to `<!-- dexiotites:end-only -->`: the lines
      between are kept if any named language is in `languages`.
    - `<!-- dexiotites:by-language -->` to `<!-- dexiotites:end-by-language -->`: inside, a
      table row with a cell that is exactly a language's name, and a list item that starts
      `- Name:`, are kept only for that language. `- Other languages:` stands for `OTHER`.
      Every other line is kept.
    - `<!-- dexiotites:repo-only -->` to `<!-- dexiotites:end-repo-only -->`: reading for
      the human maintainer, which an agent does not need. The lines between are left out
      unless `references` is set, and `SOURCES_NOTE` takes their place once.
    - `<!-- dexiotites:with bug-lints -->` to `<!-- dexiotites:end-with -->`: the lines
      between are kept if the named option, a key of `GUIDE_OPTIONS`, is in `options`.

    Args:
        text: The master guide.
        languages: Names from `LANGUAGES`, or `OTHER`.
        where: The guide's file name, for error messages and for the link to the master.
        references: True to keep the sections for the human reader.
        options: The installer options that are on, as keys of `GUIDE_OPTIONS`.

    Returns:
        The compiled guide. Section numbers and headings outside `only` blocks are unchanged,
        so a citation of a section by number holds in every project.

    Raises:
        InstallError: if a marker names an unknown language or option, or markers are nested
            or unclosed.
    """
    known = (*LANGUAGES, OTHER)
    labels = {**{name: name for name in LANGUAGES}, "Other languages": OTHER}
    out: list[str] = []
    block: str | None = None            # the marker we are inside, or None
    keep = True                         # whether the current `only` block is kept
    item_kept = True                    # whether the current list item of a region is kept
    noted = False                       # whether `SOURCES_NOTE` has been written
    for number, line in enumerate(text.split("\n"), 1):
        only = ONLY_RE.match(line)
        option = WITH_RE.match(line)
        stripped = line.strip()
        if only or option or stripped in (BY_LANGUAGE, END_ONLY, END_BY_LANGUAGE, REPO_ONLY, END_REPO_ONLY,
                                          END_WITH):
            opening = bool(only or option) or stripped in (BY_LANGUAGE, REPO_ONLY)
            closes = {END_ONLY: "only", END_BY_LANGUAGE: "by-language", END_REPO_ONLY: "repo-only",
                      END_WITH: "with"}.get(stripped)
            if opening == (block is not None) or (closes and closes != block):
                raise InstallError(f"{where}:{number}: marker is nested, unclosed or unopened")
            if only:
                names = [n.strip() for n in only.group(1).split(",")]
                unknown = [n for n in names if n not in known]
                if unknown:
                    raise InstallError(f"{where}:{number}: unknown language {', '.join(unknown)}")
                keep = any(n in languages for n in names)
            if option:
                if option.group(1).strip() not in GUIDE_OPTIONS:
                    raise InstallError(f"{where}:{number}: unknown option {option.group(1).strip()}")
                keep = option.group(1).strip() in options
            if stripped == REPO_ONLY:
                keep = references
                if not references and not noted:
                    out.extend(SOURCES_NOTE.format(url=f"{SOURCE_URL}/blob/main/instructions/{where}").split("\n"))
                    noted = True
            kind = ("only" if only else "with" if option else "repo-only" if stripped == REPO_ONLY
                    else "by-language")
            block = kind if opening else None
            item_kept = True
            continue
        if block in ("only", "with", "repo-only") and not keep:
            continue
        if block == "by-language":
            if line.startswith("|"):
                named = [c.strip() for c in line.strip().strip("|").split("|") if c.strip() in LANGUAGES]
                if named and not any(n in languages for n in named):
                    continue
            elif line.startswith("- "):
                label = line[2:].split(":", 1)[0]
                item_kept = labels.get(label, None) in (None, *languages)
            elif line.strip() and not line.startswith(" "):
                item_kept = True
            if not item_kept:
                continue
        out.append(line)
    if block is not None:
        raise InstallError(f"{where}: a marker is never closed")
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).rstrip("\n") + "\n"


# --------------------------------------------------------------------------- copied files


def bug_tool_notes(project: Path, languages: list[str]) -> list[Change]:
    """Name the linters the bug-pattern gate needs for this project and cannot find.

    Args:
        project: Root of the target project. A program in one of its `TOOL_DIRS_PROJECT`
            folders, or in a `TOOL_DIRS_HOME` folder, counts as installed.
        languages: The project's languages, from `choose_languages`.

    Returns:
        One `WARNING` per missing program, with where to get it. The installer installs none of
        them: each is the project's or the machine's to install.
    """
    notes: list[Change] = []
    places = [*(project / d for d in TOOL_DIRS_PROJECT), *(Path.home() / d for d in TOOL_DIRS_HOME)]
    for program, (names, how) in BUG_TOOLS.items():
        used = [name for name in names if name in languages]
        if used and shutil.which(program) is None and not any((place / program).is_file() for place in places):
            notes.append(Change(BUG_GATE, "WARNING",
                                f"{' and '.join(used)}: `{program}` is not installed, so the bug-pattern gate "
                                f"cannot pass on this machine; {how}. Looked on the PATH, in the project's "
                                f"{', '.join(TOOL_DIRS_PROJECT)}, and in ~/{' and ~/'.join(TOOL_DIRS_HOME)}"))
    return notes


def lint_files(source: Path, project: Path, files: list[str],
               recorded: dict) -> tuple[dict[str, Path], list[Change]]:
    """Choose which standalone linter configs to copy, by the languages the project uses.

    The candidates are the `LINT_CONFIGS` entries. One is copied when its language is present,
    or it names no language, and the project has no config of that kind. An existing config counts as absent when this
    script installed it, which the manifest records.

    Args:
        source: Root of the dexiotites checkout.
        project: Root of the target project.
        files: The project's own files, from `project_files`.
        recorded: The manifest's `files` mapping (path -> hash) from the previous install.

    Returns:
        A mapping of project-relative destination to source file, and notes for configs that
        need a manual merge or a manual build-file edit.
    """
    # Files at an entry's destination are the installer's own, or stand in its way. Either
    # way they say nothing about which languages the project is written in.
    dests = {cfg.dest for cfg in LINT_CONFIGS}
    suffixes = {Path(f).suffix for f in files if f not in dests}
    out: dict[str, Path] = {}
    notes: list[Change] = []
    for cfg in LINT_CONFIGS:
        if cfg.suffixes and not suffixes.intersection(cfg.suffixes):
            continue
        theirs = [f for f in files if Path(f).name in cfg.rivals
                  and not (f == cfg.dest and f in recorded)]
        theirs += [f for f in files for name, text in cfg.rival_markers
                   if Path(f).name == name and text in _read_text(project / f)]
        if theirs:
            notes.append(Change(cfg.dest, "note",
                                f"{cfg.language}: existing linter config ({', '.join(theirs)}) left as "
                                f"is; merge instructions/lint/{cfg.template} into it by hand"))
            continue
        out[cfg.dest] = source / "instructions" / "lint" / cfg.template
        if cfg.manual_step:
            notes.append(Change(cfg.dest, "note", f"{cfg.language}: {cfg.manual_step}"))
        if cfg.tool and shutil.which(cfg.tool) is None:
            notes.append(Change(cfg.dest, "WARNING", f"{cfg.language}: `{cfg.tool}` is not on the PATH, so this "
                                                  f"gate cannot run on this machine; install it from {cfg.tool_url}"))
    return out, notes


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def plan_copies(source: Path, project: Path, manifest: dict, skills: list[str],
                lint: bool, files: list[str], rules: list[str],
                guides: tuple[str, ...] = CORE_GUIDES,
                languages: list[str] | None = None, references: bool = False,
                bug_lints: bool = False) -> list[Change]:
    """Plan every verbatim file copy, and removal of copies dexiotites no longer ships.

    Args:
        source: Root of the dexiotites checkout.
        project: Root of the target project.
        manifest: The project's current manifest (empty on a first install).
        skills: Skill folder names to install.
        lint: Whether to install standalone linter configs.
        files: The project's own files, from `project_files`.
        rules: Names of the rule files to install, from `instructions/rules/`.
        guides: Names of the guides to install into `docs/`, from `instructions/`.
        languages: The languages to keep in a compiled guide, from `choose_languages`. None
            keeps every language.
        references: True to keep each guide's sections for the human reader.
        bug_lints: True to install the bug-pattern gate script and the guide text for it.

    Returns:
        One `Change` per shipped file (status `create`, `update`, `unchanged` or `conflict`),
        per obsolete file (`remove`, or `note` if it was edited), plus lint notes.
    """
    recorded: dict = manifest.get("files", {})
    shipped: dict[str, Path] = {f"docs/{guide}": source / "instructions" / guide for guide in guides}
    for rule in rules:
        shipped[f".agents/rules/{rule}"] = source / "instructions" / "rules" / rule
    for skill in skills:
        root = source / "skills" / skill
        for path in sorted(root.rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                shipped[f".agents/skills/{skill}/{path.relative_to(root).as_posix()}"] = path
    notes: list[Change] = []
    if lint:
        configs, notes = lint_files(source, project, files, recorded)
        shipped.update(configs)
    if bug_lints:
        shipped[BUG_GATE] = source / "instructions" / "lint" / Path(BUG_GATE).name
        notes.extend(bug_tool_notes(project, languages or []))

    # A guide is not copied as it is: only the parts for this project's languages are
    # installed, and its sections for the human reader are left in the dexiotites repository.
    keep = [*LANGUAGES, OTHER] if languages is None else languages
    compiled = {f"docs/{guide}": compile_guide((source / "instructions" / guide).read_text(encoding="utf-8"),
                                               keep, guide, references,
                                               ("bug-lints",) if bug_lints else ()).encode("utf-8")
                for guide in guides}

    changes: list[Change] = []
    for rel, src in shipped.items():
        new = stamp(rel, compiled.get(rel, None) or src.read_bytes())
        exe = os.access(src, os.X_OK)
        dst = project / rel
        change = Change(rel, "create", content=new, executable=exe, managed=True,
                        sources=(src.relative_to(source).as_posix(),))
        if dst.is_symlink() or dst.is_dir():
            change.status, change.detail = "conflict", "is a symlink or folder, expected a file"
        elif dst.exists():
            cur = dst.read_bytes()
            if cur == new and os.access(dst, os.X_OK) == exe:
                change.status = "unchanged"
            elif rel in recorded and _sha256(cur) != recorded[rel]:
                change.status, change.detail = "conflict", "edited in this project since it was installed"
            elif (rel in recorded or cur == new or was_ever_shipped(source, cur)
                  or was_ever_shipped(source, unstamp(cur))):
                change.status = "update"
            else:
                change.status, change.detail = "conflict", "exists and is not a version dexiotites shipped"
        changes.append(change)

    for rel in sorted(set(recorded) - set(shipped)):
        dst = project / rel
        if not dst.is_file():
            continue
        if _sha256(dst.read_bytes()) == recorded[rel]:
            changes.append(Change(rel, "remove", "no longer installed by dexiotites"))
        else:
            changes.append(Change(rel, "note", "no longer installed, but edited here: left in place"))
    for skill in skills:
        entry = next((c for c in changes if c.path == f".agents/skills/{skill}/SKILL.md"), None)
        needs = SKILL_RULES.get(skill, UNREVIEWED_SKILL).needs
        if needs and entry is not None and entry.status in ("create", "update"):
            notes.append(Change(f".agents/skills/{skill}/", "note",
                                f"may not work outside Claude: it uses {needs}"))
    return changes + notes


# --------------------------------------------------------------------------- AGENTS.md block


def _body(section: str) -> str:
    """Return a section's text without its heading line, whitespace-normalized for comparison."""
    lines = [line.rstrip() for line in section.strip().splitlines()]
    if lines and HEADING_RE.match(lines[0]):
        lines = lines[1:]
    return "\n".join(lines).strip()


def shipped_bodies(source: Path) -> set[str]:
    """Return the body of every version of the AGENTS.md section dexiotites has shipped.

    Falls back to the current version alone when the source has no git history.
    """
    bodies = {_body((source / TEMPLATE).read_text(encoding="utf-8"))}
    log = _git(source, "log", "--format=%H", "--", TEMPLATE.as_posix())
    for commit in log.stdout.split():
        shown = _git(source, "show", f"{commit}:{TEMPLATE.as_posix()}")
        if shown.returncode == 0:
            bodies.add(_body(shown.stdout))
    return bodies


def agents_md_text(source: Path, old: str, where: str = "AGENTS.md",
                   sections: tuple[Path, ...] = (CORE_SECTION,),
                   options: tuple[str, ...] = ()) -> tuple[str, str, bool]:
    """Return the text of an AGENTS.md with the marked rules block in place and up to date.

    Three starting states are handled:
    - A marked block: its body is replaced.
    - An unmarked "Code Comments" section from a hand-made install: replaced if its body is a
      version dexiotites shipped, otherwise a conflict.
    - Neither: the block is appended.

    The project's own heading line is kept, so numbering such as "## 6. Code Comments" survives.
    The block holds the commenting section first, then each of `sections` in order, with a
    blank line between them.

    Args:
        source: Root of the dexiotites checkout.
        old: Current text of the file; empty if it does not exist.
        where: Name of the file, for error messages.
        sections: Source-relative paths of the sections that follow the commenting section.
        options: The installer options that are on, as keys of `GUIDE_OPTIONS`. A section's
            lines between `with` markers are kept only for an option that is on.

    Returns:
        The new text, a note describing what was done (may be empty), and whether replacing
        the existing section is a conflict.

    Raises:
        InstallError: if `old` has a begin marker without an end marker, or two blocks.
    """
    template = (source / TEMPLATE).read_text(encoding="utf-8").strip().splitlines()
    lines = old.splitlines()

    begins = [i for i, line in enumerate(lines) if BEGIN_RE.match(line)]
    ends = [i for i, line in enumerate(lines) if line.strip() == END]
    if len(begins) > 1 or len(ends) > 1 or (begins and (not ends or ends[0] < begins[0])):
        raise InstallError(f"{where}: malformed dexiotites markers; expected one begin/end pair")

    detail, conflict = "", False
    if begins:
        start, stop = begins[0], ends[0] + 1
        inner = lines[start + 1:ends[0]]
    else:
        heads = [i for i, line in enumerate(lines) if HEADING_RE.match(line)]
        if heads:
            start = heads[0]
            level = len(HEADING_RE.match(lines[start]).group(1))
            stop = next((i for i in range(start + 1, len(lines))
                         if re.match(r"^#{1,%d}\s" % level, lines[i])), len(lines))
            inner = lines[start:stop]
            detail = "existing Code Comments section put under dexiotites markers"
            if _body("\n".join(inner)) not in shipped_bodies(source):
                conflict = True
                detail = "has a Code Comments section that differs from every shipped version"
        else:
            start = stop = len(lines)
            inner = []
    heading = inner[0] if inner and HEADING_RE.match(inner[0]) else template[0]
    block = [BEGIN, heading, *template[1:]]
    for section in sections:
        text = compile_guide((source / section).read_text(encoding="utf-8"), [], section.name, options=options)
        block += ["", *text.strip().splitlines()]
    block.append(END)

    before, after = lines[:start], lines[stop:]
    while before and not before[-1].strip():
        before.pop()
    while after and not after[0].strip():
        after.pop(0)
    parts = [*before, *([""] if before else []), *block, *([""] if after else []), *after]
    return "\n".join(parts) + "\n", detail, conflict


def plan_agents_md(source: Path, project: Path,
                   sections: tuple[Path, ...] = (CORE_SECTION,), options: tuple[str, ...] = ()) -> Change:
    """Plan the marked rules block in the project's AGENTS.md; see `agents_md_text`.

    Args:
        source: Root of the dexiotites checkout.
        project: Root of the target project.
        sections: Source-relative paths of the sections that follow the commenting section.
        options: The installer options that are on, as keys of `GUIDE_OPTIONS`.

    Raises:
        InstallError: if the working copy's markers are malformed.
    """
    path = project / "AGENTS.md"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    new, detail, conflict = agents_md_text(source, old, str(path), sections, options)
    if not old.strip():
        new += PROJECT_RULES_STUB           # only in a file the installer starts; never added later
    status = "unchanged" if new == old else "conflict" if conflict else "update" if old else "create"
    change = Change("AGENTS.md", status, detail if new != old else "", content=new.encode("utf-8"),
                    sources=(TEMPLATE.as_posix(), *(s.as_posix() for s in sections)))

    def committed_edit(head: str) -> str | None:
        text, _, head_conflict = agents_md_text(source, head, sections=sections, options=options)
        if not head.strip() and PROJECT_RULES_STUB in new:
            text += PROJECT_RULES_STUB      # also when an earlier `--dont-add` run wrote it
        return None if head_conflict else text

    return _set_staged(project, change, committed_edit)


# --------------------------------------------------------------------------- README.md

README_BEGIN = ("<!-- dexiotites:readme-begin (managed by the dexiotites installer: rerun it to update; "
                "edit outside these markers) -->")
README_END = "<!-- dexiotites:readme-end -->"
README_BEGIN_RE = re.compile(r"^<!-- dexiotites:readme-begin\b.*-->\s*$")
# What each guide is for, in the words the README section gives a person.
GUIDE_PURPOSES = {
    "COMMENTING.md": "how code comments are written",
    "SOFTWARE-ENGINEERING.md": "engineering practice and its checks",
    "WRITING.md": "how documents for a person are written",
    "AGENTIC-ENGINEERING.md": "work by agents from written specs",
    "AGENT-HARNESSES.md": "tooling that runs agents",
}
ADVISORY_SCRIPTS = ("scripts/check_prose_load.py",)


def readme_block(changes: list[Change]) -> list[str]:
    """Write the section of a project's README that points to what the installer installed.

    Args:
        changes: The planned changes for every other file. The guides and check scripts
            among them, other than those being removed, are the ones the section names.

    Returns:
        The section's lines, from the opening marker to the closing one. No line is longer
        than 80 columns unless it is a table row, so the Markdown gate passes it. The ignore
        file of each script is read from the `IGNORE_FILE` line of the script's own text.
    """
    kept = {c.path: c for c in changes if c.status in ("create", "update", "unchanged") and c.content}
    guides = [p for p in kept if p.startswith("docs/") and Path(p).name in GUIDE_PURPOSES]
    scripts = sorted(p for p in kept if re.fullmatch(r"scripts/check_\w+\.py", p))
    ignores = []
    for path in scripts:
        named = re.search(r'^IGNORE_FILE = "([^"]+)"', kept[path].content.decode("utf-8"), re.MULTILINE)
        if named:
            ignores.append(f"| `{path}` | `{named.group(1)}` |")
    lines = [
        README_BEGIN,
        "## Development standards (dexiotites)",
        "",
        "This project's working rules for AI coding agents come from",
        f"[dexiotites]({SOURCE_URL}).",
        "The dexiotites installer owns this section and the files named in it, and",
        "replaces them on update. Edit outside the markers.",
        "",
        "The rules every agent session loads are in `AGENTS.md`, between its",
        "dexiotites markers.",
        "",
        "Guides:",
        "",
        *(f"- `{path}`: {GUIDE_PURPOSES[Path(path).name]}." for path in sorted(guides)),
        "",
        "Checks to run before finishing a change:",
        "",
        *(f"- `python3 {path} .`" for path in scripts if path not in ADVISORY_SCRIPTS),
        "- the doc linter of each language, named in section 8 of `docs/COMMENTING.md`.",
        "",
        "Advice, not a check:",
        "",
        *(f"- `python3 {path} .`" for path in scripts if path in ADVISORY_SCRIPTS),
        "",
        "A file a check must leave out goes in that check's ignore file, one pattern",
        "on each line:",
        "",
        "| Script | Ignore file |",
        "|---|---|",
        *ignores,
        "",
        "To update, rerun `install.py` from a dexiotites checkout. To report a fault",
        "in an installed file, or to request a feature, use the `dex-new-issue` skill.",
        README_END,
    ]
    return lines


def readme_text(old: str, block: list[str]) -> str | None:
    """Put the installer's section into a README's text.

    Args:
        old: Current text of the README.
        block: The section's lines, from `readme_block`.

    Returns:
        The new text: the section replaces the lines between its markers, or is added at
        the end when the README has no markers. None when the markers are not exactly one
        opening line followed by one closing line, since the lines to replace are then unknown.
    """
    lines = old.splitlines()
    begins = [i for i, line in enumerate(lines) if README_BEGIN_RE.match(line)]
    ends = [i for i, line in enumerate(lines) if line.strip() == README_END]
    if not begins and not ends:
        while lines and not lines[-1].strip():
            lines.pop()
        return "\n".join([*lines, "", *block]) + "\n"
    if len(begins) != 1 or len(ends) != 1 or ends[0] < begins[0]:
        return None
    return "\n".join([*lines[:begins[0]], *block, *lines[ends[0] + 1:]]) + "\n"


def plan_readme(project: Path, changes: list[Change]) -> Change:
    """Plan the installer's section in the project's README.md, or a warning that there is none.

    Args:
        project: Root of the target project.
        changes: The planned changes for every other file; see `readme_block`.

    Returns:
        An update of `README.md`, or a `WARNING`. The installer does not create a README: what
        a project says about itself is the project's to write. It also leaves alone a README
        whose markers are damaged.
    """
    path = project / "README.md"
    if not path.is_file():
        return Change("README.md", "WARNING",
                      "this project has no README.md, so a person opening it finds no pointer to its "
                      "rules, checks and ignore files; write one and rerun the installer, which adds "
                      "a marked section to it")
    old = path.read_text(encoding="utf-8")
    block = readme_block(changes)
    new = readme_text(old, block)
    if new is None:
        return Change("README.md", "WARNING",
                      "its dexiotites markers are damaged, so the section was left as it is; restore "
                      "one opening and one closing marker line, or delete both, and rerun")
    change = Change("README.md", "unchanged" if new == old else "update",
                    "" if new == old else "the marked section that points to the installed files",
                    content=new.encode("utf-8"), managed=False)
    return _set_staged(project, change, lambda head: readme_text(head, block))


# --------------------------------------------------------------------------- the reader

# A heading that opens a project's description of who reads its documents: "## Reader",
# "## Readers" or "### Reader of this project's documents", at any heading level.
READER_HEADING_RE = re.compile(r"(?im)^#{1,6}[ \t]+readers?\b")


def has_reader_section(project: Path) -> bool:
    """Say whether the project describes its reader in text of its own.

    Looks in `AGENTS.md` outside the dexiotites block, and in the legacy instructions file.
    The block is left out because it mentions the heading by name when it tells an agent to
    look for one.

    Args:
        project: Root of the target project.

    Returns:
        True if either file has a heading that starts with "Reader" or "Readers".
    """
    texts = []
    agents = project / "AGENTS.md"
    if agents.is_file():
        outside, inside = [], False
        for line in agents.read_text(encoding="utf-8", errors="replace").splitlines():
            if BEGIN_RE.match(line):
                inside = True
            elif line.strip() == END:
                inside = False
            elif not inside:
                outside.append(line)
        texts.append("\n".join(outside))
    legacy = project / PROJECT_FILE
    if legacy.is_file():
        texts.append(legacy.read_text(encoding="utf-8", errors="replace"))
    return any(READER_HEADING_RE.search(text) for text in texts)


def plan_reader_note(project: Path) -> list[Change]:
    """Plan a note for a project that has not said who reads its documents.

    Returns:
        One `note`, or nothing when `has_reader_section` finds a description. The installer
        writes no such section itself: who reads a project's documents is the project's to say.
    """
    if has_reader_section(project):
        return []
    return [Change("AGENTS.md", "note",
                   "has no \"## Reader\" section, so agents write for a capable person who does not "
                   "know this project; to name the real reader, add that heading outside the "
                   "dexiotites block with who reads the documents, what they know well and what "
                   "they do not (docs/WRITING.md section 1)")]


# --------------------------------------------------------------------------- other files


def _link_target(target: str, folder: str | Path) -> str:
    """Return the text of a symlink to `target`, in the form git commits on every platform.

    Args:
        target: Project-relative path the link leads to.
        folder: Project-relative folder the link is in.

    Returns:
        The relative path with `/` separators. Git stores a link's text as it is given, and a
        link holding backslashes resolves only on Windows.
    """
    return os.path.relpath(target, folder).replace(os.sep, "/")


def _on_disk(link: str) -> str:
    """Return a committed link text as this platform's file system needs it.

    Windows does not follow a relative link whose text holds `/`. Git converts the separators
    when it checks a link out there, and so must the installer when it creates one.
    """
    return link.replace("/", os.sep)


def plan_rules_file(project: Path, harness: Harness, imports: list[str],
                    dropped: list[str] | None = None) -> list[Change]:
    """Plan the file that makes a harness load AGENTS.md, if it does not load it by itself.

    With an import syntax, one line per path in `imports` is kept at the top of the harness's
    rules file, between `IMPORTS_BEGIN` and `IMPORTS_END`. Everything outside those markers is
    the project's. A line outside them that is exactly an import the installer owns, of a
    path in `imports` or `dropped`, is taken out: earlier versions wrote those lines bare, and
    this moves them into the region without a duplicate. Without an import syntax,
    the rules file is created as a symlink to AGENTS.md. A rules file that is already a
    symlink is left alone: it normally points at AGENTS.md, and writing through it would edit
    its target. So is one that AGENTS.md is a symlink to, where the import would make the file
    import itself.
    """
    if not harness.rules_file:
        return []
    rel = harness.rules_file
    path = project / rel
    if path.is_symlink() or (path.exists() and (project / "AGENTS.md").resolve() == path.resolve()):
        return [Change(rel, "unchanged")]
    if not harness.import_format:
        if path.exists():
            return [Change(rel, "note", f"exists and is not a symlink to AGENTS.md: left as is; "
                           f"{harness.name} will not load the commenting rules from it")]
        return [Change(rel, "create", link=_link_target("AGENTS.md", Path(rel).parent))]

    wanted = [harness.import_format.format(path=path) for path in imports]

    unwanted = {harness.import_format.format(path=path) for path in dropped or []}

    def with_import(text: str) -> str:
        rest: list[str] = []
        inside = False
        for line in text.splitlines():
            if IMPORTS_BEGIN_RE.match(line):
                inside = True
            elif inside:
                inside = line.strip() != IMPORTS_END
            elif line.strip() not in unwanted and line.strip() not in wanted:
                rest.append(line)
        while rest and not rest[0].strip():
            rest.pop(0)
        block = [IMPORTS_BEGIN, *wanted, IMPORTS_END] if wanted else []
        return "\n".join([*block, *([""] if block and rest else []), *rest]) + "\n"

    old = path.read_text(encoding="utf-8") if path.exists() else ""
    new = with_import(old)
    status = "unchanged" if new == old else "update" if path.exists() else "create"
    detail = "updated import lines" if status == "update" else ""
    return [_set_staged(project, Change(rel, status, detail, content=new.encode("utf-8")), with_import)]


def plan_skill_links(project: Path, skills: list[str], harness: Harness) -> list[Change]:
    """Plan the symlinks that let a harness see each skill in its own skills folder.

    Nothing is planned for a skill the harness can already reach there. That happens when its
    skills folder is itself a symlink to `.agents/skills`. A real folder or file in the way is
    reported and left alone. A link the installer made for a skill that is no longer installed
    is removed; any other entry in the harness's skills folder is the project's own.
    """
    if not harness.skills_dir:
        return []
    changes = []
    canonical = project / ".agents" / "skills"
    shared = (project / harness.skills_dir).resolve() == canonical.resolve()
    for skill in skills:
        rel = f"{harness.skills_dir}/{skill}"
        if shared:
            changes.append(Change(rel, "unchanged"))
            continue
        link = project / rel
        target = _link_target(f".agents/skills/{skill}", harness.skills_dir)
        if link.is_symlink() and os.readlink(link) == _on_disk(target):
            changes.append(Change(rel, "unchanged", link=target))
        elif link.exists() and link.resolve() == (canonical / skill).resolve():
            changes.append(Change(rel, "unchanged"))
        elif link.is_symlink():
            changes.append(Change(rel, "update", "symlink repointed", link=target))
        elif link.exists():
            changes.append(Change(rel, "note", "exists and is not a symlink to "
                                  f".agents/skills/{skill}: left as is; {harness.name} may load a stale copy"))
        else:
            changes.append(Change(rel, "create", link=target))
    folder = project / harness.skills_dir
    if not shared and folder.is_dir() and not folder.is_symlink():
        for link in sorted(folder.iterdir()):
            made_here = _link_target(f".agents/skills/{link.name}", harness.skills_dir)
            # Either separator: earlier versions committed backslashes when run on Windows.
            texts = (made_here, made_here.replace("/", "\\"))
            if link.name not in skills and link.is_symlink() and os.readlink(link) in texts:
                changes.append(Change(f"{harness.skills_dir}/{link.name}", "remove",
                                      "skill no longer installed"))
    return changes


def choose_skills(source: Path, manifest: dict, add: list[str], drop: list[str],
                  with_jim: bool) -> tuple[list[str], list[str]]:
    """Work out which skills from the source's `skills/` folder a project gets.

    A project gets every skill except the personal ones, which need `with_jim`, and the ones
    it has left out. Left-out skills are remembered in the manifest, so a skill added to
    dexiotites later reaches every project on its next update.

    Args:
        source: Root of the dexiotites checkout.
        manifest: The project's current manifest (empty on a first install).
        add: Skills to take off the left-out list, from `--skill`. A name in both lists is
            taken off.
        drop: Skills to leave out from now on, from `--no-skill`.
        with_jim: Whether the maintainer's personal skills are installed.

    Returns:
        The skills to install, and the left-out list to record. Both are sorted.

    Raises:
        InstallError: if a named skill does not exist, `drop` names the core skill, or `add`
            names a personal skill without `with_jim`.
    """
    available = sorted(p.name for p in (source / "skills").iterdir() if (p / "SKILL.md").is_file())
    for name in [*add, *drop]:
        if name not in available:
            raise InstallError(f"no such skill: {name} (available: {', '.join(available)})")
    if CORE_SKILL in drop:
        raise InstallError(f"{CORE_SKILL} is part of the commenting standard and cannot be left out")
    for name in add:
        if SKILL_RULES.get(name, UNREVIEWED_SKILL).personal and not with_jim:
            raise InstallError(f"{name} is written for the maintainer's setup and is installed "
                               "only with --with-jim")
    excluded = sorted((set(manifest.get("skills_excluded", [])) | set(drop)) - set(add))
    skills = [s for s in available if s not in excluded
              and (with_jim or not SKILL_RULES.get(s, UNREVIEWED_SKILL).personal)]
    return skills, excluded


def cargo_lints_text(source: Path, old: str, lint: bool) -> tuple[str | None, str]:
    """Return the text of a Cargo.toml with the documentation lints block added or refreshed.

    The block sits at the end of the file between marker comments and is replaced in place
    when already there. With `lint` False, a block added earlier is removed.

    Returns:
        The new text and an empty note; or None and a note when the file is left alone
        because it has its own `[lints]` tables or is a workspace root (merging TOML tables
        safely needs a human). None with an empty note means there is nothing to do.
    """
    template = (source / "instructions" / "lint" / "rust-cargo-lints.toml").read_text(encoding="utf-8")
    block = f"{TOML_BEGIN}\n{template.strip()}\n{TOML_END}\n"
    pattern = re.compile(r"^# dexiotites:begin doc lints.*?^# dexiotites:end\n?", re.DOTALL | re.MULTILINE)
    if pattern.search(old):
        new = pattern.sub(lambda _: block if lint else "", old, count=1)
        return new.rstrip("\n") + "\n", ""
    if not lint:
        return None, ""
    if LINTS_TABLE_RE.search(old):
        return None, ("Rust: existing [lints] tables left as is; merge "
                      "instructions/lint/rust-cargo-lints.toml into them by hand")
    if re.search(r"^\[workspace\]", old, re.MULTILINE):
        return None, ("Rust: workspace root left as is; add the tables from "
                      "instructions/lint/rust-cargo-lints.toml as [workspace.lints.*] by hand "
                      "(see that file's header)")
    return old.rstrip("\n") + "\n\n" + block, ""


def plan_cargo_lints(source: Path, project: Path, lint: bool) -> list[Change]:
    """Plan the documentation lints block in the project's root Cargo.toml, if it has one."""
    path = project / "Cargo.toml"
    if not path.is_file():
        return []
    old = path.read_text(encoding="utf-8")
    new, note = cargo_lints_text(source, old, lint)
    if new is None:
        return [Change("Cargo.toml", "note", note)] if note else []
    change = Change("Cargo.toml", "unchanged" if new == old else "update",
                    "" if new == old else "documentation [lints] block", content=new.encode("utf-8"))
    return [_set_staged(project, change, lambda head: cargo_lints_text(source, head, lint)[0] if head else None)]


# --------------------------------------------------------------------------- driver


def has_legacy_project_file(project: Path) -> bool:
    """Say whether the project still keeps rules of its own in `PROJECT_INSTRUCTIONS.md`.

    Earlier versions of this installer created that file for the project's own rules. They now
    go in `AGENTS.md`, outside the marked block, because not every harness loads another file.

    Returns:
        True if the file exists and holds anything but whitespace, or is not a regular file.
    """
    path = project / PROJECT_FILE
    if path.is_symlink() or path.is_dir():
        return True
    return path.is_file() and bool(path.read_bytes().strip())


def plan_project_file(project: Path) -> list[Change]:
    """Plan the legacy instructions file: removed while empty, otherwise left with a note.

    The installer never edits or commits text the project wrote into the file.
    """
    path = project / PROJECT_FILE
    if has_legacy_project_file(project):
        return [Change(PROJECT_FILE, "note", "holds this project's rules, but not every harness loads "
                       "it: move them into AGENTS.md, outside the dexiotites block, then delete this file")]
    if path.exists():
        return [Change(PROJECT_FILE, "remove", "empty; the project's own rules now go in AGENTS.md, "
                       "outside the dexiotites block")]
    return []


def plan(source: Path, project: Path, skills: list[str] | None, lint: bool | None,
         force: bool = False, with_jim: bool = False,
         no_skills: list[str] | None = None, with_agentic: bool = False,
         with_lang: list[str] | None = None, no_lang: list[str] | None = None,
         with_references: bool = False, bug_lints: bool | None = None,
         no_jim: bool = False, no_agentic: bool = False,
         no_references: bool = False) -> tuple[list[Change], dict]:
    """Compute every change needed to bring one project up to date with the source.

    Args:
        source: Root of the dexiotites checkout.
        project: Root of the target project.
        skills: Left-out skills to install again, from `--skill`, or None.
        lint: False to remove linter configs this script installed, True to install them,
            None to reuse the manifest's choice (default True).
        force: Turn conflicts into updates, replacing the conflicting content.
        with_jim: Also install the maintainer's personal default instructions and personal
            skills. Once set, the manifest remembers it.
        no_skills: Skills to leave out from now on, from `--no-skill`, or None.
        with_agentic: Also install the two guides for agent-run projects and their
            `AGENTS.md` section. Once set, the manifest remembers it.
        with_lang: Languages to install guidance for though the project has no file in them,
            from `--lang`. The manifest remembers them.
        no_lang: Languages to leave out though the project has files in them, from
            `--no-lang`. The manifest remembers them.
        with_references: Keep each guide's sections for the human reader. Once set, the
            manifest remembers it.
        bug_lints: True to install the bug-pattern gate, False to remove it, None to reuse
            the manifest's choice (default False).
        no_jim: Remove the maintainer's personal instructions and skills again, and forget
            the choice. Wins over `with_jim`.
        no_agentic: Remove the two guides for agent-run projects and their section again.
            Wins over `with_agentic`.
        no_references: Leave out the guides' sections for the human reader again. Wins over
            `with_references`.

    Returns:
        The planned changes, and the manifest to write if any managed content changes.

    Raises:
        InstallError: if the project is the source itself, or a skill named in `skills` or
            `no_skills` cannot be installed or left out; `choose_skills` gives the reasons. Also
            if `with_lang` or `no_lang` names a language the guide does not know.
    """
    if project.resolve() == source.resolve():
        raise InstallError("refusing to install dexiotites into its own repository")
    manifest = load_manifest(project)
    lint = manifest.get("lint", True) if lint is None else lint
    with_jim = (with_jim or bool(manifest.get("with_jim"))) and not no_jim
    with_agentic = (with_agentic or bool(manifest.get("with_agentic"))) and not no_agentic
    guides = (*CORE_GUIDES, *(AGENTIC_GUIDES if with_agentic else ()))
    sections = (CORE_SECTION, WRITING_SECTION, *((AGENTIC_SECTION,) if with_agentic else ()))
    skills, excluded = choose_skills(source, manifest, skills or [], no_skills or [], with_jim)
    legacy = has_legacy_project_file(project)
    rules = [*([PROJECT_RULE] if legacy else []), *([JIM_RULE] if with_jim else [])]
    imports = ["AGENTS.md", *([PROJECT_FILE] if legacy else []),
               *([f".agents/rules/{JIM_RULE}"] if with_jim else [])]
    dropped_imports = [] if legacy else [PROJECT_FILE]

    files = project_files(project)
    owned = {cfg.dest for cfg in LINT_CONFIGS} | {BUG_GATE} | set(manifest.get("files", {}))
    languages, lang_added, lang_excluded = choose_languages(
        detect_languages(files, owned), manifest, with_lang or [], no_lang or [])
    with_references = (with_references or bool(manifest.get("with_references"))) and not no_references
    bug_lints = bool(manifest.get("with_bug_lints")) if bug_lints is None else bug_lints
    changes = plan_copies(source, project, manifest, skills, lint, files, rules, guides, languages,
                          with_references, bug_lints)
    changes.extend(plan_project_file(project))
    changes.append(plan_agents_md(source, project, sections, ("bug-lints",) if bug_lints else ()))
    changes.append(plan_readme(project, changes))
    changes.extend(plan_reader_note(project))
    for harness in HARNESSES:
        changes.extend(plan_rules_file(project, harness, imports, dropped_imports))
        changes.extend(plan_skill_links(project, skills, harness))
    changes.extend(plan_cargo_lints(source, project, lint))
    if force:
        for c in changes:
            if c.status == "conflict":
                c.status, c.detail = "update", f"FORCED, replacing a file that {c.detail}"

    hashes = {c.path: _sha256(c.content) for c in changes
              if c.managed and c.content is not None}
    new_manifest = {
        MANAGED: MANIFEST_NOTICE,
        "source": SOURCE_URL,
        "commit": source_commit(source),
        "skills": skills,
        **({"skills_excluded": excluded} if excluded else {}),
        "lint": lint,
        "languages": languages,
        **({"languages_added": lang_added} if lang_added else {}),
        **({"languages_excluded": lang_excluded} if lang_excluded else {}),
        **({"with_jim": True} if with_jim else {}),
        **({"with_agentic": True} if with_agentic else {}),
        **({"with_references": True} if with_references else {}),
        **({"with_bug_lints": True} if bug_lints else {}),
        "files": dict(sorted(hashes.items())),
    }
    old_view = {k: manifest.get(k) for k in ("skills", "skills_excluded", "lint", "files", "with_jim",
                                             "with_agentic", "with_references", "with_bug_lints", "languages",
                                             "languages_added",
                                             "languages_excluded")}
    content_changed = any(c.status in ("create", "update", "remove") for c in changes)
    if content_changed or old_view != {k: new_manifest.get(k) for k in old_view}:
        data = (json.dumps(new_manifest, indent=2) + "\n").encode("utf-8")
        status = "update" if (project / MANIFEST).exists() else "create"
        changes.append(Change(MANIFEST, status, content=data))
    else:
        changes.append(Change(MANIFEST, "unchanged", content=(project / MANIFEST).read_bytes()))
    return changes, new_manifest


def apply(project: Path, changes: list[Change]) -> None:
    """Write the planned creations, updates and removals into the project."""
    for c in changes:
        dst = project / c.path
        if c.status == "remove":
            dst.unlink()
            parent = dst.parent
            while parent != project and not any(parent.iterdir()):
                parent.rmdir()
                parent = parent.parent
        elif c.status in ("create", "update") and (c.content is not None or c.link):
            dst.parent.mkdir(parents=True, exist_ok=True)
            if c.link:
                if dst.is_symlink():
                    dst.unlink()
                dst.symlink_to(_on_disk(c.link))
            else:
                if dst.is_symlink():
                    dst = dst.resolve()               # write through, e.g. AGENTS.md -> other file
                dst.write_bytes(c.content)
                dst.chmod(0o755 if c.executable else 0o644)


def uncommitted(project: Path, changes: list[Change], write: bool) -> tuple[list[tuple], list[str]]:
    """Compare what the installer put in the project with the project's last commit.

    Args:
        project: Root of the target project; must be the root of a git repository.
        changes: The plan, after it has been applied.
        write: Store the blobs in the repository's object database, as a commit needs. False
            only computes their ids.

    Returns:
        The index entries that differ from HEAD, each `(path, mode, blob id)` or, for a path
        to delete, `(path, None, None)`; and the paths the installer changed but cannot commit
        (`Change.track` is False), which the user has to commit.
    """
    paths = [c.path for c in changes if c.status not in ("note", "WARNING")]
    tree = {}
    for line in _git(project, "ls-tree", "HEAD", "--", *paths).stdout.splitlines():
        meta, path = line.split("\t", 1)
        mode, _, blob = meta.split()
        tree[path] = (mode, blob)
    entries, skipped = [], []
    for c in changes:
        if c.status == "remove":
            if c.path in tree:
                entries.append((c.path, None, None))
            continue
        if c.status in ("note", "WARNING") or (c.content is None and c.link is None):
            continue
        if not c.track:
            skipped.append(c.path)
            continue
        if c.link is not None:
            mode, data = "120000", c.link.encode("utf-8")
        else:
            data = c.content if c.staged is None else c.staged
            kept = tree.get(c.path, ("100644",))[0]
            mode = ("100755" if c.executable else "100644") if c.managed or not kept.startswith("100") else kept
        hashed = subprocess.run(["git", "-C", str(project), "hash-object", *(["-w"] if write else []), "--stdin"],
                                input=data, capture_output=True)
        blob = hashed.stdout.decode().strip()
        if tree.get(c.path) != (mode, blob):
            entries.append((c.path, mode, blob))
    return entries, skipped


def commit_install(project: Path, changes: list[Change]) -> str:
    """Commit the installed paths, and nothing else, to the project's current branch.

    The commit is built in a temporary index that starts from HEAD, so files the user has
    staged or modified are not swept in. Afterwards the same entries are set in the real
    index, which leaves the installed paths clean and every other path as it was.

    Returns:
        A one-line report: the new commit and its message, or why nothing was committed.

    Raises:
        InstallError: if git refuses the commit (no identity configured, a hook failed).
    """
    entries, skipped = uncommitted(project, changes, write=True)
    left = f"; commit {', '.join(skipped)} yourself" if skipped else ""
    if not entries:
        return f"nothing to commit{left}"
    has_head = _git(project, "rev-parse", "--verify", "-q", "HEAD").returncode == 0
    verb = "updated" if _git(project, "ls-tree", "HEAD", "--", MANIFEST).stdout.strip() else "installed"
    installed = load_manifest(project).get("commit", "unknown")
    version = installed[:6] + ("+dirty" if installed.endswith("+dirty") else "")
    message = f"dexiotites {verb} to remote @ {version}"

    def stage(env: dict | None) -> None:
        for path, mode, blob in entries:
            args = ["--force-remove", path] if mode is None else ["--add", "--cacheinfo", f"{mode},{blob},{path}"]
            subprocess.run(["git", "-C", str(project), "update-index", *args], env=env, check=True,
                           capture_output=True)

    with tempfile.TemporaryDirectory(prefix="dexiotites-index-") as tmp:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}
        if has_head:
            subprocess.run(["git", "-C", str(project), "read-tree", "HEAD"], env=env, check=True)
        stage(env)
        done = subprocess.run(["git", "-C", str(project), "commit", "-q", "-m", message],
                              env=env, capture_output=True, text=True)
    if done.returncode != 0:
        reason = (done.stderr.strip() or done.stdout.strip()).splitlines()
        raise InstallError("the files are installed, but git refused to commit them: "
                           + (" ".join(reason[:3]) if reason else "no reason given"))
    stage(None)
    short = _git(project, "rev-parse", "--short", "HEAD").stdout.strip()
    return f'committed {short} "{message}"{left}'


# The most lines of one conflict's diff that are printed. A file that shares nothing with the
# installer's version would otherwise print both in full. RATIONALE-UNKNOWN: 60 is a guess at
# what a person reads in a terminal; no run measured it. `--full-diff` lifts the limit.
MAX_DIFF_LINES = 60


def conflict_report(source: Path, project: Path, change: Change, full: bool = False) -> list[str]:
    """Describe one conflict: where the installer's version comes from, and how the two differ.

    Args:
        source: Root of the dexiotites checkout.
        project: Root of the target project.
        change: A change whose status is `conflict`.
        full: True to give the whole diff however long it is.

    Returns:
        Lines to print under the conflict. First the path of each dexiotites file the
        installer's version is made from. Then a unified diff from the project's file to the
        text the installer would write, cut after `MAX_DIFF_LINES` lines unless `full`. There
        is no diff when the project's path is not a regular file, or either side is not text.
    """
    lines = [f"source: {source / rel}" for rel in change.sources]
    # A header alone does not make the installer's version a different text.
    made = (len(change.sources) != 1 or change.content is None
            or (source / change.sources[0]).read_bytes() != unstamp(change.content))
    if change.sources and made:
        lines.append("the installer makes its version from the source for this project, so the diff "
                     "below is against that version, not against the source file")
    path = project / change.path
    if path.is_symlink() or not path.is_file() or change.content is None:
        return lines
    try:
        mine = path.read_bytes().decode("utf-8").splitlines()
        theirs = change.content.decode("utf-8").splitlines()
    except UnicodeDecodeError:
        return [*lines, "no diff: one of the two files is not text"]
    diff = list(difflib.unified_diff(mine, theirs, f"{change.path} (in this project)",
                                     f"{change.path} (what the installer would write)", lineterm=""))
    if not full and len(diff) > MAX_DIFF_LINES:
        rest = len(diff) - MAX_DIFF_LINES
        diff = [*diff[:MAX_DIFF_LINES], f"... {rest} more line(s) of diff; rerun with --full-diff to see them"]
    return [*lines, *diff]


# The features a project can turn on and off, in the order the summary prints them: the
# manifest key, the state when the key is absent, what the feature installs, and the flags that
# turn it on and off.
FEATURES = (
    ("lint", True, "doc-linter configs and gate scripts", "--lint", "--no-lint"),
    ("with_bug_lints", False, "bug-pattern gate (scripts/check_bug_patterns.py)",
     "--with-bug-lints", "--no-bug-lints"),
    ("with_agentic", False, "guides for projects that agents build from specs",
     "--with-agentic", "--no-agentic"),
    ("with_references", False, "guide sections for the human reader (sources, further reading)",
     "--with-references", "--no-references"),
    ("with_jim", False, "the maintainer's personal instructions and skills",
     "--with-jim", "--no-jim"),
)


# Widest flag text that still sets the width of the summary's flag column. A longer one,
# such as several `--skill NAME` in a row, runs past the column instead of widening it.
_FLAG_COLUMN = 20


def feature_summary(manifest: dict) -> list[str]:
    """Describe which features a project has on and off, and the flag that changes each.

    Args:
        manifest: The manifest `plan` returned for the project: its state after this run.

    Returns:
        Lines to print, without indentation: a heading, one line for each entry of
        `FEATURES`, then the languages and the skills, each followed by a line for the
        ones left out by choice when there are any. The flag on a line is the one that
        changes that line's state; where the flag takes a name, the names that apply are
        filled in.
    """
    rows = []
    for key, default, label, on_flag, off_flag in FEATURES:
        on = bool(manifest.get(key, default))
        rows.append(("on" if on else "off", label, off_flag if on else on_flag))
    languages = manifest.get("languages", [])
    rows.append(("on", f"commenting rules for: {', '.join(languages)}", "--no-lang NAME"))
    added = manifest.get("languages_added", [])
    if added:
        rows.append(("", f"of these, added by choice: {', '.join(added)}",
                     " ".join(f"--no-lang {name}" for name in added)))
    excluded = manifest.get("languages_excluded", [])
    if excluded:
        rows.append(("off", f"commenting rules left out by choice: {', '.join(excluded)}",
                     " ".join(f"--lang {name}" for name in excluded)))
    else:
        rows.append(("off", "commenting rules for any other language (added when a file in it appears)",
                     "--lang NAME"))
    skills = manifest.get("skills", [])
    rows.append(("on", f"skills: {', '.join(skills)}", "--no-skill NAME"))
    left_out = manifest.get("skills_excluded", [])
    if left_out:
        rows.append(("off", f"skills left out: {', '.join(left_out)}",
                     " ".join(f"--skill {name}" for name in left_out)))
    width = max(len(flag) for _, _, flag in rows if len(flag) <= _FLAG_COLUMN)
    return ["features (state, flag that changes it, feature):",
            *(f"  {state:3}  {flag:{width}}  {label}" for state, label, flag in rows)]


def run(source: Path, project: Path, args: argparse.Namespace) -> int:
    """Plan and report the changes for one project, then apply and commit them.

    Nothing is applied when checking, or when a conflict blocks the run.

    Returns:
        0 if the project is or was brought up to date, 1 if conflicts blocked the run or
        `--check` found pending changes.
    """
    print(f"== {project}")
    if not project.is_dir():
        raise InstallError(f"not a directory: {project}")
    top = _git(project, "rev-parse", "--show-toplevel").stdout.strip()
    is_repo_root = bool(top) and Path(top).resolve() == project.resolve()
    if not is_repo_root:
        print("  warning: not the root of a git repository; annotate-code's checker needs git")
    lint = False if args.no_lint else (True if args.lint else None)
    changes, manifest = plan(source, project, args.skill, lint, args.force, args.with_jim,
                             args.no_skill, args.with_agentic, args.lang, args.no_lang,
                             args.with_references,
                             False if args.no_bug_lints else (True if args.with_bug_lints else None),
                             args.no_jim, args.no_agentic, args.no_references)
    linted = [name for names, _ in BUG_TOOLS.values() for name in names if name in manifest["languages"]]
    if linted and not manifest.get("with_bug_lints"):
        print("  " + BUG_LINTS_INFO.format(languages=", ".join(linted)))

    for line in feature_summary(manifest):
        print(f"  {line}")

    conflicts = [c for c in changes if c.status == "conflict"]
    pending = [c for c in changes if c.status in ("create", "update", "remove")]
    for c in changes:
        if c.status != "unchanged":
            print(f"  {c.status:9} {c.path}" + (f"  ({c.detail})" if c.detail else ""))
        if c.status == "conflict":
            for line in conflict_report(source, project, c, args.full_diff):
                print(f"            {line}")
    unchanged = sum(c.status == "unchanged" for c in changes)

    if conflicts:
        print(f"  NOTHING WRITTEN: {len(conflicts)} conflict(s). The files marked 'conflict' hold "
              "content that did not come from dexiotites.\n  --force replaces those files and "
              "that content is lost: ask the project's owner first.\n  To keep the content, copy "
              "it out before forcing. Instructions for this project alone belong in\n"
              "  AGENTS.md, outside the dexiotites block; rules for every project belong in "
              "dexiotites itself.")
        return 1
    if args.check:
        if pending or conflicts:
            print(f"  out of date: {len(pending) + len(conflicts)} change(s) pending")
            return 1
        loose = uncommitted(project, changes, write=False)[0] if is_repo_root else []
        if loose:
            print(f"  up to date, but {len(loose)} installed path(s) are not committed: "
                  + ", ".join(path for path, _, _ in loose))
            return 1
        print(f"  up to date ({unchanged} items, dexiotites {manifest['commit'][:7]})")
        return 0
    apply(project, changes)
    if pending:
        print(f"  done: {len(pending)} change(s), {unchanged} unchanged.")
    else:
        print(f"  already up to date ({unchanged} items)")
    if args.dont_add:
        print("  not committed (--dont-add): review with `git status`, then commit.")
    elif not is_repo_root:
        print("  not committed: this folder is not the root of a git repository.")
    else:
        print(f"  {commit_install(project, changes)}")
    return 0


def bootstrap(argv: list[str]) -> int:
    """Clone dexiotites to a temporary folder and rerun this script from the clone.

    Used when the script runs on its own, piped from curl, without the repository's files
    beside it. `DEXIOTITES_URL` and `DEXIOTITES_REF` override the clone URL and branch.
    """
    url = os.environ.get("DEXIOTITES_URL", SOURCE_URL)
    ref = os.environ.get("DEXIOTITES_REF")
    with tempfile.TemporaryDirectory(prefix="dexiotites-") as tmp:
        cmd = ["git", "clone", "--quiet", *(["--branch", ref] if ref else []), url, tmp]
        if subprocess.run(cmd).returncode != 0:
            print(f"error: could not clone {url}", file=sys.stderr)
            return 2
        return subprocess.run([sys.executable, str(Path(tmp) / "install.py"), *argv]).returncode


def main(argv: list[str] | None = None) -> int:
    """Parse arguments and install into each named project; see the module docstring."""
    argv = sys.argv[1:] if argv is None else argv
    script = Path(__file__).resolve() if "__file__" in globals() and Path(__file__).is_file() else None
    if script is None or not (script.parent / TEMPLATE).is_file():
        return bootstrap(argv)
    source = script.parent

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("projects", nargs="*", type=Path, default=[Path.cwd()], metavar="PROJECT",
                    help="project root(s) to install into (default: the current directory)")
    ap.add_argument("--check", action="store_true",
                    help="write nothing; exit 1 if a project is out of date or has conflicts")
    ap.add_argument("--force", action="store_true",
                    help="replace files that conflict (local edits in them are lost)")
    ap.add_argument("--no-skill", action="append", metavar="NAME",
                    help="leave out a skill, e.g. distill-spec, and remove it if installed; "
                         "repeatable, and remembered for later runs")
    ap.add_argument("--skill", action="append", metavar="NAME",
                    help="install again a skill left out with --no-skill; repeatable")
    ap.add_argument("--with-jim", action="store_true",
                    help="also install the maintainer's personal default instructions for "
                         "agents (terms of art, plan first, prompt coaching) and his personal "
                         "skills; remembered")
    ap.add_argument("--no-jim", action="store_true",
                    help="remove the maintainer's personal instructions and skills again")
    ap.add_argument("--with-agentic", action="store_true",
                    help="also install the guides for projects that agents build from written "
                         "specs, or that build agent tooling (AGENTIC-ENGINEERING.md, "
                         "AGENT-HARNESSES.md), and their AGENTS.md section; remembered")
    ap.add_argument("--no-agentic", action="store_true",
                    help="remove the guides for agent-run projects and their section again")
    ap.add_argument("--lang", action="append", metavar="NAME",
                    help="install the commenting rules for a language the project has no file "
                         "in yet, e.g. Rust; repeatable, and remembered")
    ap.add_argument("--no-lang", action="append", metavar="NAME",
                    help="leave out the commenting rules for a language though the project has "
                         "files in it; repeatable, and remembered")
    ap.add_argument("--with-references", action="store_true",
                    help="keep each guide's sections for the human reader (sources and further "
                         "reading), which are otherwise left in the dexiotites repository; remembered")
    ap.add_argument("--no-references", action="store_true",
                    help="leave out the guides' sections for the human reader again")
    ap.add_argument("--full-diff", action="store_true",
                    help=f"print the whole diff under a conflict, not only its first {MAX_DIFF_LINES} lines")
    ap.add_argument("--with-bug-lints", action="store_true",
                    help="also install scripts/check_bug_patterns.py, a gate that runs each language's "
                         "linter for bug patterns only, with settings of its own; remembered")
    ap.add_argument("--no-bug-lints", action="store_true", help="remove the bug-pattern gate again")
    ap.add_argument("--dont-add", action="store_true",
                    help="install or update the files but do not `git add` or commit them")
    ap.add_argument("--no-lint", action="store_true",
                    help="no doc-linter configs and no gate scripts (removes ones this script "
                         "installed); remembered")
    ap.add_argument("--lint", action="store_true", help="turn doc-linter configs and gate scripts back on")
    args = ap.parse_args(argv)

    worst = 0
    for project in args.projects:
        try:
            worst = max(worst, run(source, project.resolve(), args))
        except InstallError as exc:
            print(f"  error: {exc}", file=sys.stderr)
            worst = 2
    return worst


if __name__ == "__main__":
    sys.exit(main())
