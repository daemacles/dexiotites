# dexiotites

Reusable artifacts from the *LLM learnings* project: instructions and portable
skills to install into coding projects, plus mirrors of the personal Claude
workflow skills built along the way.

| Path | Contents |
|---|---|
| `install.py` | Installs or updates the standards in a project with one command. See [Install or update](#install-or-update-one-command). |
| `instructions/COMMENTING.md` | Commenting standard for AI coding agents: purpose-first comments, sourced rationale, comment-only retrofits. Ends with exemplar codebases and references. |
| `instructions/SOFTWARE-ENGINEERING.md` | Engineering practice for AI coding agents, for every project: checks decide when work is done, fix the cause, stay inside the task, keep the truth in files. See [Engineering guides](#engineering-guides). |
| `instructions/WRITING.md` | Rules for documents a person reads: READMEs, retrospectives, decision records, issue text and the messages a tool prints. See [Writing for a person](#writing-for-a-person). |
| `writing-for-humans.md` | A guide for people, not installed in projects: 14 practices for writing about complicated topics, with a one-screen checklist, the research behind each practice and how much of each source was read. `instructions/WRITING.md` holds the rules an agent follows; this file holds the reasons. |
| `instructions/AGENTIC-ENGINEERING.md`, `instructions/AGENT-HARNESSES.md` | Opt-in guides for projects that agents build from written specs, and for projects that build agent tooling. Installed with `--with-agentic`. |
| `instructions/rules/` | Rule files the installer copies into a project's `.agents/rules/`: the opt-in personal defaults, and a pointer rule kept for projects that still use `PROJECT_INSTRUCTIONS.md`. |
| `instructions/AGENTS-commenting-section.md`, `instructions/AGENTS-engineering-section.md` | Short sections the installer places in a project's `AGENTS.md` so every agent session loads the core rules of each guide. `instructions/AGENTS-agentic-section.md` joins them with `--with-agentic`. |
| `instructions/lint/` | Doc-linter configs that enforce the mechanical part of the commenting standard (Kotlin, Rust, Python, Lua, C++, TypeScript, JavaScript), and the engineering guide's gate scripts. See [Doc linters](#doc-linters-tier-1). |
| `skills/` | One folder per skill (see [Skills](#skills)). |
| `MAINTENANCE.md` | Authoring and review checklist for updating skills, instructions, and verifiers (especially with smaller models). |
| `docs/DECISIONS.md` | Why the repo is built as it is: decisions and their reasons, the evidence that changed a decision, and open threads. Not installed into projects. |
| `tests/` | Unit and repository-hygiene tests (run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`). |
| `docs/` | Reserved for specs and design notes. |

Adding a language or an agent harness: see [Extending to a new language or
harness](#extending-to-a-new-language-or-harness). Released under the [MIT
License](LICENSE).

**Prompting guide:** the living guide to working with LLMs is a Google Doc,
[Prompting Guide: Working with
Claude](https://docs.google.com/document/d/1RlEDKMVg3FysnslHnX-OeYwoRcQ_tGh_FbuuCB_UjD8/edit)
(also holds the paste-ready `<prompt_coaching>` standing instructions tab;
snapshot a copy into `instructions/` if you want local offline agents to read it
directly). The `prompt-lint` and `prompt-guide-update` skills read and update
it.

---

## Commenting standard

The standard has four parts, from most to least judgment:
1. `COMMENTING.md`: the full rules and examples, installed as
   `docs/COMMENTING.md`.
2. A short section in `AGENTS.md`: always loaded, so new code gets commented as
   it is written.
3. The `annotate-code` skill: retrofits comments into existing code, changing
   comments only.
4. A doc linter (Tier 1): mechanically checks that public declarations are
   documented and that documented parameters match the code. Supported
   languages: Kotlin, Rust, Python, Lua, C++, TypeScript, JavaScript.

How each agent finds them:
- **Antigravity** reads `AGENTS.md` and discovers skills in
  `.agents/skills/<name>/` (workspace) or `~/.gemini/config/skills/<name>/`
  (global, every workspace).
- **Claude Code** reads `CLAUDE.md`, not `AGENTS.md`. A `@AGENTS.md` line at the
  top of `CLAUDE.md` imports it. Claude Code skills live in `.claude/skills/`;
  symlinking to `.agents/skills/` lets one copy serve both agents.

### Install or update (one command)

`install.py` sets up everything below in a project, and the same command updates
it later. From a clone of this repo:

```bash
python3 /path/to/dexiotites/install.py                             # the project in the current directory
python3 /path/to/dexiotites/install.py ~/projects/a ~/projects/b   # or several at once
```

With no clone at hand, this fetches one into a temporary folder and runs it:

```bash
curl -fsSL https://raw.githubusercontent.com/daemacles/dexiotites/main/install.py | python3 -
```

Nothing else is needed. Everything is installed as plain files inside the
project and committed, so fresh clones, CI and cloud agent sessions get it with
no extra step. Requires Python 3.9+ and git.

**The commit.** The installer commits the paths in the table below to the
current branch, with the message `dexiotites installed to remote @ 83665a` (or
`updated`; the hash is the first six characters of the dexiotites commit
installed). The commit holds the installer's changes and nothing else:
- Files you have modified, staged or left untracked are not included and stay as
  they were.
- Where it edits a file of yours (`AGENTS.md`, `CLAUDE.md`, `Cargo.toml`), it
  commits its edit applied to the last committed version of that file.
  Uncommitted work of your own in the same file stays uncommitted.
- A `Cargo.toml` that has never been committed is edited but not committed; the
  installer says so.

Pass `--dont-add` to install without committing. A later plain run commits what
is in place.

| Installed in the project | Purpose |
|---|---|
| `docs/COMMENTING.md` | The commenting standard, compiled for this project: the general rules, plus the parts for the languages the project has files in. Source in any other language gets a short general part. The file is smaller and holds no rules the project cannot use. |
| `docs/SOFTWARE-ENGINEERING.md` | The engineering-practice guide; see [Engineering guides](#engineering-guides). With `--with-agentic`, also `docs/AGENTIC-ENGINEERING.md` and `docs/AGENT-HARNESSES.md`. |
| `scripts/check_portable_paths.py` | The engineering guide's finish gate, from `instructions/lint/check_portable_paths.py`, checking a directory or single file. Installed in every project. |
| `scripts/check_markdown_width.py` | The second finish gate, from `instructions/lint/check_markdown_width.py`: Markdown prose wrapped at 80 columns across a directory or single file, with `--fix`. Installed in every project. |
| `docs/WRITING.md` | The guide for documents a person reads; see [Writing for a person](#writing-for-a-person). |
| `scripts/check_prose_load.py` | From `instructions/lint/check_prose_load.py`: counts the sentence rules of `docs/WRITING.md` in `README.md` and `docs/*.md`, or a named file. Advice only; it never fails. |
| `README.md` | Not created. In an existing README the installer keeps one marked section that points to the installed guides, the checks and each check's ignore file. A project with no `README.md` gets a `WARNING` on every run. |
| `.agents/skills/<skill>/` | Every skill in [`skills/`](#skills), Antigravity reads them here: `annotate-code` (the retrofit skill and its checker), `distill-spec` and `write-retrospective`. The personal skills come only with `--with-jim`. A skill added to dexiotites later arrives on the next update. |
| `.claude/skills/<skill>` | A symlink to each folder above, for Claude Code. |
| `AGENTS.md` | The always-loaded core rules, between `<!-- dexiotites:begin … -->` and `<!-- dexiotites:end -->`: one section per installed guide. Your own heading line for the first (for example `## 6. Code Comments …`) is kept. **This project's own rules for agents go in the same file, outside those markers**; the installer never changes anything there. A new `AGENTS.md` gets a `## Project Rules` heading after the block to show the place. |
| `CLAUDE.md` | Gets an import line for `AGENTS.md`, so Claude Code loads it. The installer keeps its import lines at the top, between `dexiotites:begin imports` and `dexiotites:end imports` markers. A bare import line from an earlier version is moved into the markers. |
| `PROJECT_INSTRUCTIONS.md` (legacy) | No longer created. See [Projects that have a `PROJECT_INSTRUCTIONS.md`](#projects-that-have-a-project_instructionsmd). |
| Doc-linter config | For each language found; see [Doc linters](#doc-linters-tier-1). |
| `.dexiotites.json` | Manifest: the dexiotites commit installed, options, and a hash of each copied file. Commit it. |

**What a run prints.** Every run, `--check` included, starts with a table of
the project's features: whether each is on or off, and the flag that changes
it. Skills and languages left out by choice are listed with the flag that
brings each back.

```text
  features (state, flag that changes it, feature):
    on   --no-lint          doc-linter configs and gate scripts
    off  --with-bug-lints   bug-pattern gate (scripts/check_bug_patterns.py)
    off  --with-agentic     guides for projects that agents build from specs
    on   --no-lang NAME     commenting rules for: Python, Kotlin
    off  --lang Lua         commenting rules left out by choice: Lua
    on   --no-skill NAME    skills: annotate-code, dex-code-review, ...
    off  --skill distill-spec  skills left out: distill-spec
```

**Options**

| Option | Effect |
|---|---|
| `--check` | Writes nothing. Exit code 0 if the project is current and committed, 1 if it is out of date, has conflicts, or has installed files that are not committed. |
| `--dont-add` | Install or update the files, but do not `git add` or commit them. |
| `--no-skill NAME` | Leave out a skill, and remove it if it is installed (for example `--no-skill distill-spec`). Repeatable. Remembered for later runs. `annotate-code` cannot be left out: the `AGENTS.md` section points to it. |
| `--skill NAME` | Install again a skill left out with `--no-skill`. Repeatable. |
| `--with-references` | Also install each guide's sections for the human reader: its sources and further reading. By default they stay in this repository and the installed guide links to them. Remembered. |
| `--no-references` | Leave the guides' sections for the human reader out again. The choice is forgotten. |
| `--lang NAME` | Install the commenting rules for a language the project has no file in yet (for example `--lang Rust`). Repeatable. Remembered. |
| `--no-lang NAME` | Leave out the commenting rules for a language though the project has files in it. Repeatable. Remembered. |
| `--with-jim` | Also install the maintainer's personal defaults for working with an agent (`instructions/rules/jim-defaults.md`): teach terms of art, show a plan first, coach the prompt. Also installs the [personal skills](#personal-workflow--maintenance-skills). Remembered. Leave it off unless you are Jim or want the same. |
| `--no-jim` | Remove the maintainer's personal defaults and personal skills again. The choice is forgotten. |
| `--with-agentic` | Also install the two [opt-in engineering guides](#engineering-guides) and their `AGENTS.md` section. Remembered. Use it for a project that agents build from written specs, or that builds agent tooling. |
| `--no-agentic` | Remove the two opt-in engineering guides and their `AGENTS.md` section again. The choice is forgotten. |
| `--with-bug-lints` / `--no-bug-lints` | Also install `scripts/check_bug_patterns.py`, a gate that runs each language's linter for bug patterns only, or remove it again. Remembered. See [Bug-pattern gate](#bug-pattern-gate-opt-in). |
| `--no-lint` / `--lint` | Leave out (and remove) the doc-linter configs and the gate script, or turn them back on. Remembered. |
| `--force` | Replace conflicting files. Local edits in them are lost. |
| `--full-diff` | Print the whole diff under each conflict, not only its first 60 lines. |

**Conflicts.** The installer only replaces content it can prove came from
dexiotites: files unchanged since the last install, files identical to any
version this repo has shipped (so older hand-made installs upgrade cleanly), and
the marked block in `AGENTS.md`. If anything else is in the way (a copy edited
in the project, or an unrelated file with the same name), it lists the
conflicts, **writes nothing**, and exits with code 1. `--force` replaces the
conflicting files, and whatever was edited into them is lost, so first copy out
anything worth keeping. Agents: on exit code 1, stop and show the user the
conflict list; do not add `--force` on your own.

Under each conflict the installer prints two things, so the choice can be made
without opening either file:

- **The source:** the path of the dexiotites file its version comes from. A
  guide is compiled for the project and `AGENTS.md` is merged, so for those it
  also says that the diff is against the version it would write.
- **A diff** from the project's file to that version, cut after 60 lines.
  `--full-diff` prints all of it. A folder or symlink where a file belongs, and
  a file that is not text, get the source path and no diff.

Exit code 2 means the files were installed but git refused the commit (no
identity configured, or a commit hook failed). Fix the cause and rerun; nothing
is installed twice.

**Do not edit the installed copies in a project.** Rules for one project only go
in that project's `AGENTS.md`, outside the dexiotites block. Rules for every
project go in the masters in this repo; then rerun the installer in each
project. `--check` in a project tells you whether it is behind.

### Every installed file says who owns it

A person or an agent who opens an installed file must be able to tell, from the
file, that the installer will replace it, and what to do in place of editing it.
Each installed path has one of three things:

| The installer | Mark | Where |
|---|---|---|
| owns the whole file | A header that starts `dexiotites:managed` | Guides, check scripts, skill files, rule files, lint configs, the manifest |
| shares the file with the project | A region between `dexiotites:begin` and `dexiotites:end` markers | `AGENTS.md`, `README.md`, `Cargo.toml`, `CLAUDE.md` |
| makes a link | Nothing: a link cannot hold text | `.claude/skills/<skill>`, which points at a folder of stamped files |

**The header** says that the installer owns the file, that an edit is reported
as a conflict and stops the update, and what to do in place of an edit:

| Kind of file | In place of editing it |
|---|---|
| A guide in `docs/` | Write the project's rule in `AGENTS.md`, outside the markers |
| A check script | Name the files to leave out in its ignore file, which the header names |
| A skill | Copy its folder under another name and edit the copy, or leave it out with `--no-skill` |
| A lint config | `--no-lint` leaves the file to the project |
| A rule file | Add another file in the folder |
| The manifest | Rerun the installer with other options |

**Its form follows the file type:** `#` comment lines in Python, TOML and YAML,
below an interpreter line; an HTML comment in Markdown, below any frontmatter;
and a first key in JSON, which cannot hold a comment.

**The installer writes the header as it installs.** The files in this
repository do not carry it, so a skill's text here still matches its copy in
the Claude account. A kind of file the installer has no header for is an error,
and a test installs everything and fails if any path has neither mark.

**A region's opening marker** says that edits inside it are overwritten and
that the project's own text goes outside it.

### Guidance compiled for the project

The installer looks at the suffixes of the project's own files and compiles
`docs/COMMENTING.md` from the master: the rules every language shares, the part
for each language found, and a general part when the project has source in a
language without rules of its own. It prints the languages it chose, and the
manifest records them.

- **A language that appears later:** `scripts/check_portable_paths.py` prints a
  note naming it, and `install.py --check` reports the project as out of date.
  Rerun the installer to add its rules.
- **To override detection,** use `--lang` and `--no-lang`.
- **What is not counted:** files the installer owns, dot-folders, and build
  folders such as `target`, `build` and `node_modules`.
- **Reading for the maintainer is left out.** Each guide's sources and further
  reading stay in this repository; the installed copy ends with a link to its
  master. `--with-references` installs them too.
- **Section numbers are the same in every project,** so a citation such as
  "`docs/COMMENTING.md` §8" always holds.

### Reporting a fault or a suggestion

An agent working in a project reports a fault in an installed file, or
requests a feature, as an issue on this repository. The `dex-new-issue` skill
tells it what to include, what to leave out of a public report, and the
command: `gh issue create -R daemacles/dexiotites`. It shows you the report
first and files when you agree. That needs the GitHub command-line tool, `gh`,
signed in on the machine (`gh auth login`). The installed scripts and the
`AGENTS.md` block name the skill. The steps are in a skill, not in a guide,
because a skill's description stays in an agent's context for the whole
session, and a guide read long ago does not.

### Projects that have a `PROJECT_INSTRUCTIONS.md`

Earlier versions created `PROJECT_INSTRUCTIONS.md` for a project's own rules,
with a rule file and a `CLAUDE.md` import line pointing agents at it. In one
project that arrangement failed in three harnesses: one never loads the file,
one loads only the pointer and lost it when its context was compacted, and one
imported an empty copy from a stale checkout. Every harness loads `AGENTS.md`,
so the rules now go there.

- **The file holds text:** the installer changes nothing and prints a note. Move
  the text into `AGENTS.md`, below `<!-- dexiotites:end -->`, then delete the
  file and commit.
- **The file is empty or gone:** the next run removes the empty file,
  `.agents/rules/project-instructions.md` and the `@PROJECT_INSTRUCTIONS.md`
  line in `CLAUDE.md`.

**After a first install in a project that already has code,** expect the
doc-linter gate to fail on the existing files. That is the linter doing its job,
not a broken install: clear it file by file with the `annotate-code` skill
([Retrofitting existing code](#retrofitting-existing-code)).

**As a git submodule (optional, not recommended).** The installer also runs from
a submodule:
`git submodule add https://github.com/daemacles/dexiotites .dexiotites && python3 .dexiotites/install.py`,
and later
`git submodule update --remote .dexiotites && python3 .dexiotites/install.py`.
The installer does not commit the submodule itself (`.gitmodules` and the
`.dexiotites` entry); do that yourself. The installed files are still plain
copies, so clones that never fetch the submodule keep working. The submodule
adds this repo's own agent files, tests and personal skills to the project tree,
where Claude Code can pick them up and where project-wide searches and linters
see them, so prefer the plain command above.

For personal projects on your own machine, Antigravity can also load
`annotate-code` and `distill-spec` globally: copy or symlink each skill folder
into `~/.gemini/config/skills/`.

### Retrofitting existing code

1. Commit or stash any work in progress. The checker compares files against
   `HEAD` and refuses to start if target files are untracked or have uncommitted
   code changes.
2. Run the skill on a small scope first, one file or one package (see below).
3. Review the diff. Read the summary for anything marked `RATIONALE-UNKNOWN`
   (questions only you can answer) and for suspected bugs, which the skill
   reports but never fixes.
4. Build the project, then commit.

### Doc linters (Tier 1)

Each linter enforces only documentation rules, so adopting it doesn't bring in a
style policy. `docs/COMMENTING.md` §8 lists the finish-gate commands agents run.
In a **new project** the gate must be clean. In a project that **already has
code**, findings in existing files don't block work: agents fix findings in the
files they change (Kotlin projects can record today's findings in a baseline
instead).

The installer adds the config for each language it finds in the project. It
never edits a linter config it did not create; where one already exists it
prints what to merge by hand.

| Language | Installed automatically | Left to you | Finish gate |
|---|---|---|---|
| Rust | The tables from `instructions/lint/rust-cargo-lints.toml`, appended to the root `Cargo.toml` in a marked block. | A `Cargo.toml` that already has `[lints]` tables, or is a workspace root (see the config's header). | `cargo clippy --all-targets -- -D missing_docs` and `RUSTDOCFLAGS="-D warnings" cargo doc --no-deps` |
| Python | `instructions/lint/ruff-docstrings.toml` as `ruff.toml`. | Any existing ruff config: merge the tables by hand (in `pyproject.toml`, prefix them with `tool.ruff.`). | `ruff check --select D .` |
| Lua | `instructions/lint/luarc-docs.json` as `.luarc.json`, and `instructions/lint/check_lua_docs.py` as `scripts/check_lua_docs.py`. | An existing `.luarc.json`: merge the two `diagnostics.*` objects into it. The checker script is installed either way. | `lua-language-server --check=. --checklevel=Warning --configpath=.luarc.json` and `python3 scripts/check_lua_docs.py .` |
| Kotlin | `instructions/lint/detekt-comments.yml` as `config/detekt/detekt-comments.yml`. | The Gradle plugin block below. | `./gradlew detekt` |
| C++ | `instructions/lint/check_cpp_docs.py` as `scripts/check_cpp_docs.py`. It holds Doxygen's settings and runs Doxygen, so no Doxyfile is added. | Installing Doxygen 1.9 or newer (https://www.doxygen.nl/download.html); the installer prints a note when it is not on the PATH. Vendored code goes in `.cpp-docs-ignore`. | `python3 scripts/check_cpp_docs.py .` |
| TypeScript, JavaScript | `instructions/lint/check_js_docs.py` as `scripts/check_js_docs.py`, once for both languages. | Nothing. Vendored code goes in `.js-docs-ignore`. | `python3 scripts/check_js_docs.py .` |

Clippy checks presence and `# Errors`/`# Panics`/`# Safety`/`SAFETY:`; rustdoc
checks `[links]`. The Rust gate denies only the documentation lints, so clippy's
style warnings never block it. The Lua gate exits with code 1 when anything is
reported (tested with lua-language-server 3.19.2). It has two commands because
the language server checks only global functions and local functions assigned to
a field of the module table. It passes an undocumented `local function`, a local
returned in a table, and `function M.name()`. `check_lua_docs.py` checks every
named function for a description and one `---@param` line per parameter, and
every file for a header. It skips the folders listed in `workspace.ignoreDir` of
the project's `.luarc.json`, so both commands leave out the same files. It needs
Python 3.9 or newer.

**TypeScript and JavaScript gate.** No linter this installer sets up requires
doc comments in these languages: Biome, which the bug-pattern profile uses, has
no such rule. `check_js_docs.py` fills the gap until it has one. It requires a
header comment on every file, and a `/** ... */` comment with one `@param` line
per plain parameter on top-level functions and classes, functions assigned to
top-level variables, exported TypeScript types, and methods that are not
private. It does not look inside functions. In a file with JSX, text between
tags is read as code, so a quote or `//` there can hide the rest of that line.

**C++ gate.** Doxygen is the only widely used tool that reports a declaration
with no doc comment; the compiler's `-Wdocumentation` checks only comments that
exist. Doxygen has two habits that get in the way of a gate, and
`check_cpp_docs.py` deals with both. It checks nothing in a file that has no
`@file` comment, so the script reports such a file itself. It must write output
to report anything, so the script sends that output to a temporary folder. The
script passes Doxygen only the project's own C++ files, and exits with status 2
when Doxygen is missing, so a gate that could not run is never read as a pass.
Private members are not required to have doc comments. **This gate has not been
run against a real Doxygen in this repository's test environment**; its tests
use a stand-in program, and one test runs the real tool where it is installed.

**Kotlin build file (detekt 2.0).** The 2.0 line is required for Kotlin 2.2+ /
Gradle 9 / AGP 9; at the time of writing it is an alpha, so the version is
pinned. Add this by hand:

```kotlin
// In each module's build.gradle.kts that has Kotlin sources (the app module on Android):
plugins {
    id("dev.detekt") version "2.0.0-alpha.6"
}

detekt {
    buildUponDefaultConfig = true
    config.setFrom(rootProject.file("config/detekt/detekt-comments.yml"))
    // Existing projects: run `./gradlew detektBaseline` once, then uncomment.
    // baseline = file("detekt-baseline.xml")
}
```

### Bug-pattern gate (opt-in)

`--with-bug-lints` installs one script,
`instructions/lint/check_bug_patterns.py` as `scripts/check_bug_patterns.py`,
and adds its gate command to the installed engineering guide. Without the
option, the installer prints one `INFO` line on every run saying the gate is
available; turn it on unless the project already runs a linter for bug patterns.

A bug pattern is code that is almost certainly a mistake whatever the project's
style. The gate leaves formatting, naming and complexity alone: those are the
project's policy, and a general linter's defaults for them would compete with
it.

| Language | Tool | Rules | Run against the real tool here |
|---|---|---|---|
| Python | ruff | `F`, `E9`, `PLE`, `B` without `B008`, `B904`, `B905` | Yes |
| Rust | `cargo clippy` | The `correctness` and `suspicious` groups, denied | Yes |
| C++ | clang-tidy | `bugprone-*` and `clang-analyzer-*`, without `bugprone-easily-swappable-parameters` | Yes (LLVM 18) |
| TypeScript, JavaScript | Biome | The recommended rules of `correctness` and `suspicious`, without `noExplicitAny` | Yes (2.6.10) |
| Kotlin | detekt command-line program | The `potential-bugs` rule set | **No** |
| Lua | none | The doc gate already runs lua-language-server with its default diagnostics on, which report undefined globals and the like | |

- **The script holds each tool's settings** and passes them by path, so a
  project's own `ruff.toml`, `biome.json` or `.clang-tidy` is neither read nor
  changed. Nothing is merged, and there is no config for the installer to
  collide with. One value is taken from the project, because the rules depend
  on it: the Python version ruff checks against (`target-version`, else
  `requires-python`).
- **Where a tool is looked for:** the `PATH`; then the project's
  `node_modules/.bin`, `.venv/bin` and `venv/bin`; then `~/.local/bin` and
  `~/.cargo/bin`. The installer and the gate look in the same places.
- **The installer installs no tool, and never prompts.** On every run it prints
  a `WARNING` for each program the project's languages need and that it cannot
  find, with where to get it. Biome is the project's own dependency:
  `npm install --save-dev --save-exact @biomejs/biome`; without npm, the
  standalone program from <https://github.com/biomejs/biome/releases>, on the
  `PATH` as `biome`. The PyPI package named `biome` is something else.
- **Biome 2.0 to 2.4 and 2.5 or newer get different settings**, because 2.5
  renamed the key that selects the recommended rules.
- **A missing tool is exit status 2, not a pass.**
- **C++ needs the project's compile flags**: `compile_commands.json` in the
  project root or `build/`, or `compile_flags.txt` in the root. Without them
  clang-tidy runs with `-std=c++17` alone, and the script says so.
- **Kotlin is unverified.** detekt was not installed where the gate was
  written. Its command line follows detekt's documentation and has only met a
  stand-in program. A project that runs detekt through Gradle and has no
  command-line detekt gets exit status 2.
- **Lua has no separate tool** because a config of ours would drop the globals
  a project declares in its own `.luarc.json`, and every one of them would be
  reported as undefined.

### Engineering guides

The second standard is about how an agent works, not what it writes in comments.
It has the same two layers as the commenting standard: a short section in
`AGENTS.md` that every session loads, and a guide in `docs/` that the section
cites by section number.

| Guide | Installed | What it covers |
|---|---|---|
| `SOFTWARE-ENGINEERING.md` | In every project | Rules any project can follow: run the checks after the last edit and report them, never weaken a check to get a pass, change and format only the task's files, keep decisions in tracked files, close the gap before fixing an escaped defect, never self-certify human acceptance. |
| `AGENTIC-ENGINEERING.md` | With `--with-agentic` | Projects that agents build from written specs: traceable requirements, fresh-context audits, task slicing, held-out tests, judged criteria, and the project layout these need. |
| `AGENT-HARNESSES.md` | With `--with-agentic` | Projects that build or tune agent tooling: tool design, run telemetry, standing prompt rules, benchmark discipline. |

The two opt-in guides presume infrastructure most projects lack, so an agent in
an ordinary project could not follow them. That is why they are not installed by
default.

**Finish gate.** `python3 scripts/check_portable_paths.py .` fails when a
tracked text file holds a home-directory path such as `/home/<name>/…`.
Placeholders pass. A path that is correct as written takes the comment
`portable-paths: allow` on its line, or the file is listed in
`.portable-paths-ignore`. The gate may fail right after installing into an
existing project; that is expected, and each finding is a real path to replace.
It needs Python 3.9 or newer.

**What every gate script has in common.** A clean run prints how many files it
read, for example `portable paths: no findings (38 files)`. A run that read no
files prints `portable paths: no files to check`, so a check that read nothing
cannot be taken for one that passed. No gate script checks a file the installer
owns (the `files` table of `.dexiotites.json`): a project must not edit those
files, so it could not clear a finding in one.

**Markdown gate.** `python3 scripts/check_markdown_width.py .` fails when a line
of Markdown prose is longer than 80 columns and could be wrapped. It leaves
alone what wrapping would break: table rows, fenced code, headings, link
definitions, lines of HTML, frontmatter, and a line with no space to break at.
A table row is exempt only if it has as many cells as its table's header: a row
split across lines, or text that runs on from a table, is a finding at any
length, and `--fix` leaves it for repair by hand.
A link too long for any line counts as one piece and is never split. A prose
line that passes over the limit is named in the output, before and after
`--fix` alike. The gate does not check files listed in `.markdown-width-ignore`.
Add `--fix` to rewrap what it reports; `--width N`
sets another limit. A project with long lines adopts the rule in one commit of
its own, made with `--fix`.

**Thresholds are defaults.** The numbers in the three guides come from one
project. Each guide has a section, "Where the numbers come from", that lists
them and says to re-measure.

### Writing for a person

`docs/WRITING.md` is the third guide installed in every project. The commenting
guide's section on voice covers comments. This guide applies the same idea to
documents: a reader holds about four unfamiliar things at once, so a sentence
that carries five code names and two asides is not read.

- **What it covers:** knowing the reader, structure, sentences, words, numbers
  and evidence, references, summaries, rules, and the messages a tool prints.
- **How an agent reaches it:** a block of four rules in `AGENTS.md`, "Writing
  for the Person", is loaded in every session. It covers the agent's own
  reports, plans and questions as well as documents: result first, ground
  every reference, do not compress, and cold-read a document that matters. A
  guide read once is lost when a long session is summarized; these four rules
  are not.
- **The project's reader:** a project says who reads its documents in a few
  lines under a `## Reader` heading in its own `AGENTS.md`, outside the
  dexiotites block: who they are, what they know well and what they do not
  know. Agents write for that person. With no such section they write for a
  capable person who does not know the project, and the installer prints a
  note on each run.
- **Against compression:** a model's text is often short and hard to read. The
  guide says when to spend words: on a new idea, when a term returns after a
  gap, and before every table, list or code block. A table cell holds a word
  or a phrase; rows that need sentences become labelled paragraphs.
- **The cold-read check:** the `dex-cold-read` skill gives the document alone
  to a fresh agent, which lists what it cannot resolve. A writer cannot find
  those gaps by trying harder, so the check does not rely on the writer.
- **The advisory score:** `python3 scripts/check_prose_load.py .` counts ten
  rules a script can count and prints each file's average sentence length.
  Five of them look for compressed text: too many names and numbers in one
  sentence, an acronym never spelled out, arrows and other shorthand, a table
  cell that holds a sentence, and a phrase such as "as discussed" that points
  off the page. It
  reads `README.md` and the Markdown files directly in `docs/`. It always exits
  with status 0, because a records list or a reference table breaks the rules
  for good reason. Files to leave out go in `.prose-load-ignore`.
- **What the score showed on a real document:** a retrospective of about 8,500
  words gave 231 findings before a rewrite to these rules and 14 after.
- **Where the rules come from:** the commenting guide's voice rules, the
  rewrite above, and ideas adapted from the MIT-licensed
  [iso-24495 skills](https://github.com/GaZmagik/iso-24495). The guide makes no
  claim to conform to ISO 24495.
- **Where the reasons are:** the repository's copy of the guide ends with a
  table that gives each newer rule its sources and the kind of evidence behind
  it. `writing-for-humans.md`, at the repository root, holds the full record
  of that research. Neither is installed in a project.

**The section in a project's README.** A person who opens a project reads its
README, not `AGENTS.md`. The installer therefore keeps one section in the
project's `README.md`, between `dexiotites:readme-begin` and
`dexiotites:readme-end` markers. It lists the installed guides, the commands to
run before finishing a change, and the ignore file of each check. Text outside
the markers is never touched. The installer does not create a README; it warns
on every run while there is none.

### Code review

`dex-code-review` is installed in every project. It was built by reading five
widely installed review skills and the review skill built into Claude, scoring
each against dexiotites' own rules, and keeping what scored. The scores and
the reasons are in `docs/DECISIONS.md`.

What the skill does that no single source did:

- **It runs the project's checks first,** and does not review by eye what a
  check already enforces.
- **Three passes, kept apart:** intent, standards and defects. A change can
  pass one and fail another, so they are not merged into one ranked list.
- **Standards means written rules.** A standards finding quotes the rule and
  names its file. Taste is not a finding.
- **Every finding is verified before it is reported,** by a command that shows
  the fault or by a traced read of the lines and what reaches them. A finding
  carries its evidence and no confidence score.
- **Tests are reviewed as checks:** one condition the change adds is inverted
  in a separate checkout, and a test that still passes is a finding.
- **The report says what was not checked.**
- **It is read-only,** and posts nothing without approval.
- **It covers the receiving side:** verify a finding before acting on it.

It needs no tool that only one harness has. Subagents are used when the harness
offers them.

### Figures and diagrams

`dex-dataviz` is installed in every project. It gives plots, diagrams and
mathematical figures one look, for readers who are scientists and engineers.
It was built the way `dex-code-review` was: five widely installed skills and
the `dataviz` skill built into Claude were read and scored against dexiotites'
own rules, and the published guides they rest on were read at the source. The
scores are in `docs/DECISIONS.md`.

- **One visual language, defined once.** The colours, typefaces, line weights
  and sizes live in `scripts/dexviz.py`. Matplotlib reads them through
  `dexviz.apply()`. Graphviz, Mermaid and hand-written SVG take them as text
  from `dexviz.py tokens`.
- **Colour is Paul Tol's.** The bright scheme in his order for up to seven
  series, black as the eighth, his banded schemes for up to 12 and up to 20,
  and nightfall for ordered values. Data with no reference value takes one
  half of nightfall, so the scale does not show a centre the data lacks.
- **Type is Computer Modern,** with mathematics set by the renderer.
- **Diagrams have a fixed grammar:** one shape for each kind of node, solid
  and dashed lines with fixed meanings, one reading direction.
- **A figure may not mislead.** Bars start at zero, one plot has one vertical
  scale, a gap in the data is a gap in the line, and an error bar says what it
  is.
- **Checks decide.** `dexviz.py check` reports any colour or typeface outside
  the language, `dexviz.save` refuses a character the typeface cannot draw,
  and the skill requires the agent to open the picture and look at it.
- **The source is kept.** A figure is made by a script or a diagram file that
  stays beside it and makes it again.

### Rule triggers

Antigravity reads `AGENTS.md` whole on every turn. A file in `.agents/rules/` is
different: it must begin with YAML frontmatter that names a `trigger`, or
Antigravity drops it without a message. The trigger is one of four values:

| `trigger` | When the rule is loaded | Use it for |
|---|---|---|
| `always_on` | In full, on every turn | A standing rule that applies whatever the task is |
| `model_decision` | Only its path and `description` are shown; the agent opens it when the task matches | A detailed guide for one kind of task. The `description` is required |
| `glob` | When the agent works on files matching `globs` | Rules for one file type or folder |
| `manual` | Only when the user mentions it with `@` | Rarely needed instructions |

Both rule files dexiotites installs are `always_on`. The legacy pointer to
`PROJECT_INSTRUCTIONS.md` applies before any task. The personal defaults of
`--with-jim` shape every reply, and no task description could predict when they
are needed. A rule that must hold throughout the work cannot wait for a trigger;
the same reasoning keeps the core rules in `AGENTS.md`.

Other harnesses do not use this frontmatter. Claude Code reaches the personal
defaults through an import line in `CLAUDE.md`, where the four frontmatter lines
are read as ordinary text.

### Feeding lessons back

A project that has worked with the standards for a while learns things they do
not say. The route back has two halves, done by two different sessions:

1. **In the project,** an agent runs the `dex-baseline-findings` skill. It
   compares the project's practice with the installed baseline and writes
   findings to `docs/BASELINE-FINDINGS.md`. It keeps the project's names and
   numbers, says what each practice needs, and does not say where anything
   belongs.
2. **In dexiotites,** a session with none of the project's history takes the
   report in. It decides what is universal, what is opt-in and what stays local,
   and writes the text. `MAINTENANCE.md` section 2 has the checks.

The split exists because a session inside one project cannot judge what is
general. A first attempt to write general guides from inside a project removed
the project's names and kept its machinery as an unstated requirement.

### Running annotate-code

| Where | How |
|---|---|
| Claude Code (project install) | `/annotate-code path/to/File.kt`, or ask: "annotate `src/tracking/` per COMMENTING.md". |
| Antigravity (project or global install) | Ask in plain language ("annotate `src/tracking/` per COMMENTING.md"). The agent activates the skill from its description. |
| Claude desktop app (account skill) | Connect the project folder, then `/annotate-code <path>` or ask. The account skill carries the same `scripts/` folder. |
| By hand | `python3 .agents/skills/annotate-code/scripts/comment_diff_check.py --strict <files>` from the project root. With `--strict`, exit code 0 guarantees every named file is a supported type (`.kt`, `.kts`, `.rs`, `.py`, `.lua`, for C++ `.cpp`, `.cc`, `.cxx`, `.hpp`, `.hh`, `.hxx`, `.ipp`, `.h`, for JavaScript `.js`, `.mjs`, `.cjs`, or for TypeScript `.ts`, `.mts`, `.cts`; files with JSX, `.jsx` and `.tsx`, are not supported), has a `HEAD` baseline, and changed comments only. Without `--strict`, unsupported (`SKIP`) and untracked (`NEW`) files are reported without failing whole-repo `git diff` scans. |

## Extending to a new language or harness

Both kinds of extension work the same way: add the new thing in a short list of
known places, then let the test suite name whatever was left out. The list is
the same whether an agent or a person makes the edits. What differs is who has
to bring the knowledge the repo cannot hold, so the two workflows are described
separately below.

Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` after
each row.

### What a new language touches

| # | Where | What to add | What checks it |
|---|---|---|---|
| 0 | `install.py` and `instructions/lint/check_portable_paths.py` | The language's name and file suffixes in `LANGUAGES`, in both files, and its suffixes removed from `OTHER_SUFFIXES`. | `test_gate_script_knows_the_same_languages_as_the_installer` |
| 1 | `instructions/COMMENTING.md` §6 | A subsection for the language, between `<!-- dexiotites:only Name -->` and `<!-- dexiotites:end-only -->`: doc-comment syntax, how parameters, return values and failures are written, known pitfalls. Also a `- Name:` item for the file-header form in §2.1. | The wording is review only. `test_every_compiled_guide_keeps_its_sections_and_passes_the_markdown_gate` checks the markers. |
| 2 | `skills/annotate-code/scripts/comment_diff_check.py` | A function that strips comments from the language's source, wired into `code_only` under the new file suffix. Write the tests first: `MAINTENANCE.md` §4 lists the lexer failure classes to cover. | `tests/test_comment_diff_check.py` |
| 3 | `skills/annotate-code/SKILL.md` | Add the suffix where the skill lists supported types. | Hygiene test `test_checker_languages_are_documented_everywhere` (add the new suffix set to its `supported`) |
| 4 | `instructions/lint/` | A doc-linter config that enforces documentation rules only, with a header saying what it matches in the guide. | `tests/test_lint_configs.py` |
| 5 | `tests/fixtures/lint/<language>/good` and `bad` | A compliant and a non-compliant sample project, plus a test in `tests/test_lint_configs.py` that runs the gate on both. The bad one should break each rule the config enforces. | The test itself; `tests/mutation_audit.py` |
| 6 | `instructions/COMMENTING.md` §8 | A table row: tool, config name, finish-gate command. The tests run this exact command. | `test_finish_gate_commands_agree_everywhere` (add the language to its list) |
| 7 | `install.py` | One `LintConfig` entry in `LINT_CONFIGS`: suffixes, config name, where it is installed, and which file names mean a project already has its own config. A language whose linter leaves a gap may have a second entry for a checker script, as Lua has. | `tests/test_install.py` (copy `test_python_and_kotlin_configs`) |
| 8 | `README.md` | The language and suffix wherever supported ones are listed, and a row in the [Doc linters](#doc-linters-tier-1) table. | Hygiene tests |

- A new test module goes in `MODULES` in `tests/mutation_audit.py`, or the audit
  never runs it; a hygiene test compares the list with the files.
- A language with no usable doc linter can stop after row 3: the guide and the
  retrofit skill work without Tier 1.
- A linter configured inside a file the project owns (as Rust's is, in
  `Cargo.toml`) cannot be a `LintConfig` entry. It needs a planner that
  maintains a marked block; copy `plan_cargo_lints`.
- Rows 2 and 3 change a skill. The maintainer's Claude account holds the primary
  copy of each skill, so after a contribution lands, `sync-skills-repo` reports
  that skill as `repo-ahead` and the maintainer merges it into the account.
  Contributors only edit the repo.

### What a new harness touches

A harness is the program that runs the agent (Claude Code, Antigravity, and so
on). The installer puts the real content in `AGENTS.md` and
`.agents/skills/<name>/`. A harness that reads both by itself needs no code at
all. For any other, first establish four facts **from the harness's current
documentation** (these change often, and a model's recollection of them is
frequently out of date):

1. Which file does it load into every session, and does it read `AGENTS.md`
   itself?
2. If not, can its always-loaded file import another file, and with what syntax?
3. Where does it discover skills (folders containing a `SKILL.md`)? Does it read
   `.agents/skills/`?
4. Does it follow symlinks in that folder?

| Where | What to add | What checks it |
|---|---|---|
| `install.py` | One `Harness` entry in `HARNESSES`: the always-loaded file, the import format (leave it empty and the file becomes a symlink to `AGENTS.md`), and the skills folder (each skill is symlinked into it). | `tests/test_install.py` (copy `test_one_harness_entry_supports_a_new_harness`) |
| `README.md` | The harness under "How each agent finds them", the files it adds to the installed-files table, and a row in [Running annotate-code](#running-annotate-code). | Hygiene test (every `HARNESSES` name appears) |
| `skills/*/SKILL.md` | Nothing, usually. Re-read `MAINTENANCE.md` §1 with the new harness in mind: skills must activate from their description alone, and must not assume tools only one harness has. | Review only |

If the harness has no skills mechanism or does not follow symlinks, skip the
skills folder. The `AGENTS.md` section names the skill's path, so an agent can
still read `.agents/skills/annotate-code/SKILL.md` as an ordinary file and
follow it.

### (a) Having an agent do the work

The repo already steers an agent: `AGENTS.md` sends it to `MAINTENANCE.md` and
the test gate, and the tables above are its checklist. Your part is the
knowledge it cannot get from the repo, and the review of what no test can judge.
Paste one of these, filled in:

```text
Add <language> support to dexiotites. Follow README.md, "Extending to a new language or
harness", row by row, on a new branch.
- Doc-comment convention to follow: <link to the language's official documentation guide>
- Doc linter: <tool and version>. It must be limited to documentation rules; stop and tell
  me if it cannot be.
- What counts as public API in this language: <for example: exported identifiers>
- Traps for the comment-only checker: <nested comments? raw strings? line breaks that end
  statements? operators that look like comment markers?>
- Exemplar project for the guide's table: <a well-commented open-source project>
Run the tests after each row and finish with `python3 tests/mutation_audit.py`.
```

```text
Add support for the <harness> agent harness to dexiotites. Follow README.md, "Extending to a
new language or harness".
Facts, from <documentation link>, checked on <date>:
- Always-loaded file: <name>. Reads AGENTS.md itself: <yes/no>
- Import syntax in that file: <syntax, or "none">
- Skills folder: <path>. Reads .agents/skills/ itself: <yes/no>
- Follows symlinks there: <yes/no/unknown>
If any fact is "unknown", stop and tell me what to test by hand before writing code.
```

Then review, in this order:
1. The new §6 subsection against the convention you linked: is it the language's
   real practice?
2. The bad fixture: does it break every rule the config enforces, and does the
   gate report each one?
3. `python3 tests/mutation_audit.py`: no survivors.
4. `python3 install.py --check <a real project in that language or harness>`:
   the plan it prints is what you expect, and nothing of the project's own would
   be replaced.

### (b) Doing the work by hand

Same tables, same order. The practical differences:

- **Start from the fixtures** (row 5 before row 4): write the good and bad
  sample projects, then tune the linter config until the gate passes one and
  fails the other. It is the fastest way to learn what the linter can enforce.
- **Edit the checker as a normal Python file**, with its tests open. It is the
  only copy; `SKILL.md` names it and does not repeat it.
- **Python you add follows this repo's own standard**
  (`instructions/COMMENTING.md`); the gate is `ruff check --select D .`, and the
  test suite runs it when ruff is installed.
- **Finish with** `python3 tests/mutation_audit.py`, and add a mutation for each
  new rule you made the tests enforce, so a later edit cannot quietly undo it.

---

## Skills

`install.py` installs every skill in this folder into a project. The personal
ones need `--with-jim`, and `--no-skill` leaves out any other but
`annotate-code`.

**Some skills need Claude.** A skill that relies on tools only Claude has
(connectors, the past-chats search, the Claude app's own folders) is still
installed, and any agent can load it, but it may stop at the step that needs
them. The installer prints a note naming those tools whenever it installs or
updates such a skill; the External requirements column below says the same.
Nine skills work in any agent: `annotate-code`, `write-retrospective`,
`dex-baseline-findings`, `dex-distill-learnings`, `dex-new-issue`,
`fix-escaped-defect`, `dex-code-review`, `dex-cold-read` and `dex-dataviz`.

### Portable / project skills

Reusable across coding repositories and agent harnesses (Antigravity, Claude
Code, Claude Desktop). Installed in every project:

| Skill | What it does | External requirements |
|---|---|---|
| `annotate-code` | Comment-only retrofit of existing code (Kotlin, Rust, Python, Lua, C++, TypeScript, JavaScript) to `COMMENTING.md`, verified by `scripts/comment_diff_check.py` and the project's doc linter, then checked against the guide's voice rules with `scripts/comment_load.py` and a read-through. | The project's `COMMENTING.md`; git, with target files committed (the checker compares against `HEAD`); Python 3.9+. The project's build command and doc linter (detekt, `cargo clippy`/`cargo doc`, ruff, or lua-language-server; see [Doc linters](#doc-linters-tier-1)) when the project has them. |
| `distill-spec` | Distills a finished working conversation into a standalone RFC-2119 functional spec (with cold-read subagent check and optional evaluation harness). | Subagent tool for the cold-read test (optional; falls back to asking you to paste the spec into a fresh chat). Past-chats tool or session transcript to re-read summarized turns (optional; unreachable turns are marked as gaps). |
| `write-retrospective` | Writes the next part of a project's `docs/RETROSPECTIVE.md`: a readable synthesis of a span of work, for the user to reread as external memory, with what worked and what did not, lessons, the options compared and the patterns behind the project's goals. | Git, to commit the part (optional; without it the part is only saved). Session transcripts (optional; work known only through summaries is named as such). |

| `dex-baseline-findings` | Compares how a project came to work against the dexiotites standards installed in it, and writes the differences to `docs/BASELINE-FINDINGS.md` as findings for the dexiotites maintainer: evidence, conditions, what a project needs in order to follow each, and its relation to the installed guides. It reports and does not decide; [Feeding lessons back](#feeding-lessons-back) describes the other half. | The project's `.dexiotites.json` and installed guides (without them, every finding is marked new). Git, to commit the report (optional). |
| `dex-distill-learnings` | Distills transferable, project- and model-agnostic practices, failure modes, patterns, terms of art, and references from the current project into a shared evergreen `LEARNINGS.md`, updated in place by the rules of `docs/WRITING.md`, with justified restructuring when needed. Several projects can feed one guide: a ledger beside it, `LEARNINGS-SOURCES.md`, records what each project has contributed, so nothing is distilled twice and no project undoes another's item. | Required destination directory (`<dest_dir>`); upward-only ancestor search may suggest an existing `LEARNINGS.md`. Project `docs/WRITING.md` and `./scripts/check_*.py` (optional). |
| `dex-new-issue` | Reports a fault in an installed dexiotites file, or requests a feature, as an issue on this repository: what was observed, on which installed commit, and what was expected. Shows the user the text first, keeps private things out, and never patches the installed copy. See [Reporting a fault or a suggestion](#reporting-a-fault-or-a-suggestion). | The GitHub command-line tool `gh`, signed in (optional; without it the skill hands the user the text to file). |
| `fix-escaped-defect` | Handles a bug that got past the project's checks, in a fixed order: reproduce it, classify where it entered and which check missed it, add a check for that class of bug and see it fail, then fix. Carries out `SOFTWARE-ENGINEERING.md` section 7. | The project's own test, build and lint commands. Git, for the record in the commit message (optional). |
| `dex-code-review` | Reviews a code change against the project's own checks, written standards and stated intent, in three passes that are kept apart. Every finding is verified by a run or a traced read before it is reported, and the report says what was not checked. Read-only; it posts nothing without approval. Also covers acting on a review. See [Code review](#code-review). | `git`. `gh` (optional; to read or comment on a pull request). A subagent tool (optional; the passes then run one after another). The `fix-escaped-defect` skill (optional; for a finding that shows a gap in the checks). |
| `dex-cold-read` | Tests whether a document for a person can be read without the session that produced it. A fresh reader that has only the page lists every term and reference it cannot resolve, every sentence it read twice, and what it would do next; the writer then repairs the document. See [Writing for a person](#writing-for-a-person). | A subagent tool (optional; without one the skill gives the user the reader's prompt to run in a new session). |
| `dex-dataviz` | Draws plots of data, diagrams (data flow, protocols, state machines, processes) and figures of mathematical ideas in one visual language: Paul Tol's colour schemes, Computer Modern type, fixed line weights and diagram shapes. Sets what a figure may not do to its data, and checks colours and typefaces with `scripts/dexviz.py` before the figure is looked at and delivered. See [Figures and diagrams](#figures-and-diagrams). | Python 3.9+ with matplotlib 3.6+ (for plots and mathematical figures). Graphviz `dot` and `rsvg-convert` (optional; for graph and state machine diagrams). Mermaid's `mmdc` (optional; for sequence diagrams). The Latin Modern or CMU typefaces installed (optional; matplotlib carries its own Computer Modern, the diagram programs warn and use another typeface without them). |

### Personal workflow & maintenance skills

Tailored to Jim's Claude Desktop setup, Google Doc prompting guide, and this
repository. Installed only with `--with-jim`; outside Claude, the last two do
not work:

| Skill | What it does | External requirements |
|---|---|---|
| `prompt-lint` | Checks a draft prompt against the prompting guide's checklist, routes model tier + effort, and returns a tightened version. | Google Drive connector (optional; falls back to embedded checklist). |
| `prompt-guide-update` | Folds new prompt feedback from recent chats into the prompting guide Google Doc and syncs the coaching block. | Google Drive & Google Docs connectors; `google-workspace` skill (`docs_index.py`). |
| `sync-skills-repo` | Syncs the Claude account versions of these skills into this repo using a recorded merge base to detect repo-side edits, copies each skill's files, commits, and pushes. | Access to `~/.claude/skills/synced/` and push access to `daemacles/dexiotites`. |

### Keeping the copies current

- **Account vs. repo ownership:** `instructions/` and `tests/` are mastered
  directly in this git repo. For `skills/`, the account copies in the Claude app
  are the primary source, synced here by `sync-skills-repo`.
  `skills/.sync-base.json` records which account version each repo copy was last
  synced from (its merge base), so the sync can tell "only the account changed"
  (copy) from "the repo was edited" (stop and offer a merge). After a merge, the
  skill stays flagged until the account copy is updated to match.
- **Scripts:** a skill's helper scripts are files in its `scripts/` folder,
  in the account copy and here alike. A `SKILL.md` names a script and tells the
  agent to run it; it never holds the script's text, which would be read into
  context on every use. A hygiene test fails if one does. A skill whose script
  changed goes to the account as a `.skill` package of its whole folder.
- **New skills:** add each new account skill here by running `sync-skills-repo`.
- **Contributions to a skill:** edit the copy in this repo. The next
  `sync-skills-repo` run reports it as `repo-ahead`, and the maintainer merges
  it into the account copy.
- **Repo to projects:** a project's copies come from `install.py` and are never
  edited in the project. After changing `instructions/` or
  `skills/annotate-code/` here, rerun the installer in each project that uses
  them; `python3 install.py --check <project> ...` reports which are behind. So
  a change to a skill travels: Claude account, then this repo
  (`sync-skills-repo`), then projects (`install.py`).

---

## License

[MIT](LICENSE). Files the installer copies into a project (the guide, the skill
and its checker, the linter configs) are covered by the same license;
`.dexiotites.json` in the project records the repository they came from.
