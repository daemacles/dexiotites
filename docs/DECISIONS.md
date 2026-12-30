# dexiotites: decisions, evidence and open threads

This file holds what the repo's other files do not: why things are built as they
are, the evidence that changed a decision, and what is still open. It was first
written on 2026-12-04 from two working sessions, so that those sessions could be
closed. Everything here was true at commit `8b6b46e` on `main`, and E18 with its
open threads at the commit that added it.

`README.md`, `MAINTENANCE.md` and `AGENTS.md` are binding and more current than
this file. When they disagree with it, they are right and this file needs a
correction.

Add to this file when a decision is made for a reason the code does not show, or
when a result surprises you. Give each new evidence entry the next E-number, and
never renumber.

"Jim" is the maintainer. GneissFind and turtle are two of his projects, used as
test cases: an Android app in Kotlin with a Python pipeline, and a Rust program
scripted in Lua.

## 1. Decisions and why

- **Copies, not a git submodule.** A submodule was tried. It cannot replace
  copying, because the `AGENTS.md` section and Cargo's `[lints]` tables cannot
  be linked. It fails quietly on clones that skip `--recurse-submodules`, and it
  drags the repo's own tests, agent files and personal skills into the project
  tree. The installer still runs from a submodule if wanted.
- **The installer writes nothing when any change is unsafe.** A file is safe to
  replace if it is unchanged since the last install, or identical to any version
  dexiotites ever shipped (looked up in the clone's git history, which is how
  hand-made installs upgrade). Anything else is a conflict: exit code 1, nothing
  written, `--force` to override.
- **The installer commits only its own changes.** It builds the commit in a
  temporary index starting from `HEAD`. For files it edits in place
  (`AGENTS.md`, `CLAUDE.md`, `Cargo.toml`) it commits its edit applied to the
  last committed version, so the user's uncommitted work in the same file stays
  uncommitted. Message: `dexiotites installed to remote @ <6-char hash>`, or
  `updated`.
- **The Rust gate denies documentation lints only**
  (`cargo clippy --all-targets -- -D missing_docs`, with the clippy doc lints
  set to `deny`). `-D warnings` also failed on style lints, which a comment-only
  pass cannot fix.
- **The Lua gate is two commands.** The language server, then
  `python3 scripts/check_lua_docs.py .`. The server checks only globals and
  locals assigned to a field of the module table (E12). The script checks every
  named function for a `---` block with a description and one `---@param` line
  per parameter, and every file for a `--` header.
  - It is stricter than the guide's section 2.3: short private helpers need a
    doc comment too. Functions named `test_*` are exempt.
  - It does not check `---@return`. Telling from text alone whether a function
    returns a value risks a finding that no comment can clear, which is the
    fault E5 removed from the Rust gate. The server checks returns for any
    function with at least one annotation. What stays unchecked: a function with
    no parameters that returns a value.
  - Its skip list is `workspace.ignoreDir` in the project's `.luarc.json`, so
    both commands leave out the same folders. It also skips dot-folders and
    files git ignores.
- **A file at a `LINT_CONFIGS` destination does not count when the installer
  detects a project's languages.** Without this the installed Python script made
  a Lua project count as Python, and a second run added `ruff.toml`.
- **Tests run the gate commands exactly as written in `COMMENTING.md` section
  8.**
- **Guide section numbers are an interface.** Other files cite sections 2, 3, 4,
  5, 6, 8, 9 and 10 by number; a test fails on renumbering. Add new sections at
  the end.
- **Section 10, "Voice".** Doc comments hold the contract in the caller's terms;
  how the code works goes inline. Purpose first in plain words; at most two code
  names and no parentheticals per sentence; facts defined once; file names,
  on-disk layout and data formats count as contract and stay. The kinds of
  comment and their places follow antirez's essay. The section came from Jim's
  objection that agent-written comments in GneissFind were complete but
  exhausting to read.
- **Voice is checked two ways.** `comment_load.py` counts the sentence rules and
  prints an advisory score. Then the agent rereads each type comment as a
  newcomer, with that report as input. The counter catches form; the reader
  catches missing contracts and contradictions.
- **New languages and harnesses are table entries** (`LINT_CONFIGS`, `HARNESSES`
  in `install.py`). A language may have more than one entry, one per file to
  copy. The README section "Extending to a new language or harness" lists every
  place each one touches.
- **`.agents/skills.json` in dexiotites itself**, not a symlink: Antigravity
  documents the manifest and is silent on symlinks.
- **The installer finds skills by scanning `skills/`.** A fixed list meant a new
  skill reached no project. Now every folder with a `SKILL.md` is installed, the
  manifest records only the skills a project left out, and a skill added later
  arrives on the next update.
  - Personal skills need `--with-jim`. The repo is public, and three skills are
    written for one person's setup.
  - `--no-skill NAME` leaves a skill out. `annotate-code` cannot be left out,
    because the `AGENTS.md` section points to it.
  - The note about Claude-only tools lives in `SKILL_RULES` in `install.py`, not
    in each skill's frontmatter. The account copy of a skill is its master, and
    saving a skill there keeps only `name` and `description`, so a
    `compatibility` field would be stripped by the next sync.
- **The engineering guides are split by what a project must have, not by
  topic.** The universal guide holds only rules that need git, source files and
  the project's own test and lint commands. Everything that presumes
  requirements files, held-out tests, judges or a harness is in the two opt-in
  guides, behind `--with-agentic`. E13 is the evidence.
- **An `AGENTS.md` section selects; it does not compress.** It holds the rules
  an agent needs most often, eight at most, each one followable without the
  guide, plus the trigger for reading the guide. A test caps the count.
- **Thresholds sit in one table per guide,** "Where the numbers come from", with
  their source or the statement that they are defaults from one project. The
  prose names the limit.
- **Standing rules stay in always-loaded text; only procedures become skills.**
  A skill is matched against the task description. A rule such as "keep comments
  true" applies as a side effect of almost any task, so no description predicts
  it: a broad description loads the whole guide every time, and a narrow one
  skips the rule silently. The three layers are the section in `AGENTS.md`, the
  guide in `docs/`, and a skill for a discrete job. This is reasoning from how
  the mechanisms load, not a measurement.
  - Two procedures were taken out of the guides as skills on this test: someone
    asks for it by name or an event starts it; it has ordered steps and a
    finished output; it is needed rarely; skipping it is visible. They are
    `fix-escaped-defect` and `distill-lessons`.
  - Considered and left as rules or scripts: the cold-checkout test, writing a
    worker task, the standing-rule lifecycle, the benchmark preflight, updating
    dexiotites in a project. Considered as a maintainer-only skill and not
    built: adding a language or harness.
- **Lessons come back from projects as findings, not as patches.** A session
  inside one project cannot judge what is general, and does not know this repo's
  structure. So `distill-lessons` reports what the project does, with its
  evidence, its numbers and what it needs, and keeps the project's names. This
  repo decides what becomes a rule and where. `MAINTENANCE.md` section 2 has the
  receiving steps.
- **Markdown prose wraps at 80 columns, and a script checks it.** The script is
  the project's own, in Python, like the other two gates: a maintained Markdown
  linter would need Node or Ruby in every project. Its fix mode refills only the
  paragraphs and list items that hold a long line, and refuses blocks it cannot
  refill safely. It skips files the installer owns, so a project is never failed
  by dexiotites' own text.
  - The repo's files were rewrapped in one commit. Every file renders to the
    same HTML as before; that was checked with a CommonMark renderer.
  - `skills/` was left out at first, because those files mirror the account
    copies. Decided 2026-12-04: wrap them too. The eight skills were rewrapped
    in git and sent to the account as review cards with the same text.
- **A project's own rules go in `AGENTS.md`, outside the marked block (decided
  2026-12-04).** This reverses the earlier design, a separate
  `PROJECT_INSTRUCTIONS.md` with a pointer rule and an import line. In the
  reporting project of E18 that file's rules went unfollowed for most of a day,
  for a different reason in each of three harnesses. OpenCode does not load the
  file. Antigravity loads only the pointer, and its effect was lost after a
  compaction. Claude Code imported an empty copy from a checkout on a stale
  branch. `AGENTS.md` is the one file every harness loads.
  - A new `AGENTS.md` gets a `## Project Rules` heading after the block. An
    existing one gets nothing: the installer does not write outside the block.
  - The installer does not move a project's text. While the old file holds
    text, the pointer and the import stay and a note is printed. Once it is
    empty or gone, the installer removes all three.
- **Projects report upstream as GitHub issues, written as observations (decided
  2026-12-05).** Considered and set aside: a branch in the maintainer's working
  clone (one machine only, and nothing announces it), a request branch on
  GitHub, and a patch file. All three hand over a fix, and the fix decision
  belongs upstream for the reasons E19 shows. A patch may be attached to an
  issue when the fix is mechanical.
  - Tested the same day: Claude Code, Antigravity and OpenCode on the
    maintainer's machine each ran `gh` against the repository, and a cloud
    session filed and closed issue #1 through `gh api`. `gh issue create` is
    refused in cloud sessions, so the guide gives both commands.
  - An agent asks before filing, because the repository is public. A project
    may lift that in its own rules.
- **The commenting guide is compiled per project (decided 2026-12-06).** A
  project gets the rules its languages need and no others, to save context and
  to keep rules it cannot use from diluting the ones it can. The master keeps
  every language in one file, with markers; the installer filters it.
  - Measured on the master of that day: a one-language guide is 78% to 85% of
    the all-languages guide by characters. The saving is modest because most of
    the guide is not about any language. It grows with each language added.
  - Section numbers do not change, because other files cite them.
  - Detection is by file suffix among the project's own files. The gate script
    prints a note when a new language appears, and does not fail.
  - Each guide's sections for the human reader are not installed either
    (decided the same day). Leaving them out takes 17% off the commenting guide
    and 3% to 7% off the others, by characters. With one language, the
    commenting guide is then 63% of the full master. The installed copy links to
    its master, and `--with-references` installs them.
  - Considered and not done: leaving out the `annotate-code` scripts for a
    project with no supported language. The skill would need a second form.
- **C++ is the fifth language with full support (2026-12-06).** `.h` counts as
  C++; plain C gets the general rules.
  - The doc gate is Doxygen, because no compiler flag requires a doc comment.
    A script of ours runs it, for three reasons. Doxygen checks nothing in a
    file without a `@file` comment, so the script reports such files itself.
    Doxygen must write output to warn at all, so the script sends that output
    to a temporary folder. And a missing Doxygen must not read as a pass, so
    the script exits with status 2 and prints where to get it.
  - **Not verified:** the gate has never run against a real Doxygen. It could
    not be installed in the session that wrote it. The settings follow
    Doxygen's documentation; the tests use a stand-in program, and one test
    runs the real tool where it is installed. The first run on a machine that
    has Doxygen is the real test.
  - The comment-only checker has its own C++ lexer, not the Kotlin and Rust
    one: C++ comments do not nest, a backslash joins lines, and the end of a
    preprocessor directive matters.
- **TypeScript and JavaScript are the sixth and seventh languages
  (2026-12-06).** They are two entries, so a project gets TSDoc rules, JSDoc
  rules or both: the two differ in where a parameter's type is written.
  - The doc gate is a script of ours, `check_js_docs.py`, shared by both
    languages. Biome 2.6.10 was installed and read: it has no rule that
    requires a doc comment. The maintainer chose Biome for bug patterns plus
    this script until Biome has such a rule. ESLint with a JSDoc plugin was the
    alternative; it needs a Node toolchain and a config that competes with the
    project's own.
  - The script reads text, not a syntax tree. It checks declarations at the
    top level of a file and methods of top-level classes, and nothing inside a
    function. Known misses: a function assigned to a variable whose type
    annotation holds `=>`; an anonymous default-exported class; text between
    JSX tags, which is read as code.
  - **Checked against real code, not against a reference tool.** It ran over
    1500 files from installed npm packages without a crash; 28 findings drawn
    at random were all real declarations. Nothing measured what it misses.
  - The comment-only checker supports `.js`, `.mjs`, `.cjs`, `.ts`, `.mts` and
    `.cts`. It refuses `.jsx` and `.tsx`: text between JSX tags cannot be told
    from code without parsing, and a checker that guards behavior must not
    guess. The doc gate does read those files, because a wrong guess there
    costs one missed or one false finding, not a changed program.
- **The bug-pattern gate is opt-in and holds its own settings (2026-12-06).**
  `--with-bug-lints` installs one script, `check_bug_patterns.py`, which runs
  ruff, clippy, clang-tidy, detekt and Biome on the languages a project has.
  - **Scope: bug patterns only.** Formatting, naming and complexity limits are
    a project's policy. A general linter's defaults for them would compete with
    that policy and produce findings a task cannot fix inside its scope.
  - **Opt-in**, because a project may already run these tools. The installer
    prints one `INFO` line on every run until the option is on. It prints the
    line whether or not the project has a linter: it cannot tell reliably.
  - **One script, no config files.** The first design installed a config per
    tool. Each tool discovers its config by name, so a shipped `ruff.toml` or
    `biome.json` would have changed the project's own runs and collided with
    the doc-linter config's rival check. The script writes the settings to a
    temporary folder and passes the path.
  - **The installer installs no tool**; it names the missing ones. Biome is a
    project dependency the maintainer chose to leave as a printed `npm` line.
  - **Lua has no entry.** The doc gate already runs lua-language-server with
    its default diagnostics. A second config would drop the globals a project
    declares in `.luarc.json`.
  - **Not verified: Kotlin.** detekt was not installed. The command line
    follows its documentation and has met only a stand-in. Projects that run
    detekt through Gradle get exit status 2 from the script until a
    command-line detekt is installed.
  - ruff, clippy 0.1.97, clang-tidy 18 and Biome 2.6.10 were run on a sample
    with a bug and on a sample with style faults only. The suite runs Biome
    only where `BIOME_BIN` names it or it is on the `PATH`.
- **Both shipped rule files are `always_on`.** Antigravity loads a file in
  `.agents/rules/` only if it starts with trigger frontmatter (E15). The pointer
  to a legacy `PROJECT_INSTRUCTIONS.md` applies before any task, and the
  personal defaults shape every reply, so neither can wait for a
  `model_decision` trigger. No shipped file is a `model_decision` rule. Wrapping
  the two opt-in guides in such rules was offered and not decided.

## 2. Working conventions and traps

- Read `MAINTENANCE.md` before editing `skills/`, `instructions/` or
  `README.md`.
- Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` and
  read the result before committing or pushing. A stray `__pycache__` under
  `skills/` fails the hygiene test.
- `tests/mutation_audit.py` plants one fault at a time and reports any the suite
  misses. Run it after adding or changing a test, and add a mutation for each
  new invariant. A full run took about 25 minutes at 84 mutations. Since
  2026-12-04 it takes about 2 minutes at 101 mutations on two cores. Test
  selection did most of that: `CAUGHT_BY` names the test that catches each
  mutation, and that test runs first. Mutations also run in parallel, `-j N`,
  each in a scratch copy. What remains is the installer tests, 43 of the
  suite's 50 seconds: they run once for the unmodified copy and once for each
  known gap. `-k TEXT` runs a subset. The audit names stale mutations before it
  starts.
- A mutation names an exact piece of source text. When a change rewrites that
  text, the mutation matches nothing and the audit stops there. Check after any
  refactoring that every mutation still matches once; the term for one that does
  not is a stale mutant.
- Helper scripts are files in their skill's `scripts/` folder and are not
  copied into `SKILL.md` (E27).
- Editing anything under `skills/` means the account copy needs the same edit (a
  review card, or a `.skill` package when a script changed), then a
  `sync-skills-repo` run to record the new sync point in
  `skills/.sync-base.json`.
- Commits in dexiotites are authored as the maintainer, with a co-author trailer
  for the agent.
- From a cloud chat linked to the maintainer's computer: git there needs delete
  permission for the folder, and that permission lapses between sessions. A pull
  without it leaves lock files behind.
- A cloud chat can do repo work without the maintainer's computer: clone from
  GitHub, download lua-language-server 3.19.2 from its GitHub releases,
  `pip install ruff`. cargo was present; detekt was not. Pushing needs the repo
  added to the session with push access.
- A cloud chat whose link to the computer has file tools but no shell can read
  and copy files there, and cannot run the installer or git.

## 3. Evidence that changed a decision

Only results that were unexpected, or that changed what was built. Each entry
gives what was expected, what was found, and what changed. The experiments ran
in mid-November 2026. "Agent" means a fresh Claude Sonnet instance at medium
reasoning effort that had not seen the work it was judging.

### E1. A submodule made the host project lint dexiotites' code

- **Expected.** A git submodule would be the lowest-effort way to share the
  standard.
- **Found.** With dexiotites as a submodule of a copy of turtle,
  `ruff check --select D .` from the project root reported on seven of
  dexiotites' own Python files as if they belonged to the project. A fresh clone
  without `--recurse-submodules` leaves the folder empty, so every link into it
  dangles. And two parts of the install can never be links: the `AGENTS.md`
  section and Cargo's `[lints]` tables.
- **Changed.** The submodule was dropped. Since an installer was needed for the
  unlinkable parts anyway, it copies everything.

### E2. Both real projects were already out of date, silently

- **Expected.** The hand-copied installs in turtle and GneissFind were current.
- **Found.** Both still held the first version of the standard: no Lua support,
  no linter configs, no doc-linter rule in `AGENTS.md`. Nothing had signalled
  this.
- **Changed.** This is why the manifest records the source commit and why
  `--check` exists. Drift, not first-time setup, became the problem the
  installer is built to solve.

### E3. The old manual procedure passed the clean-room test too

- **Expected.** Agents following the old README by hand would make mistakes that
  the installer would prevent.
- **Found.** Seven agents, one scenario each, graded by a script written and
  hashed before any of them ran.

  | Scenario | Criteria passed |
  |---|---|
  | Old manual procedure, fresh project | 10 of 10 |
  | Installer, fresh project | 12 of 12 |
  | Installer on turtle's real state: hand-made install plus uncommitted work | 13 of 13 |
  | Update after the standard changed | 4 of 4 |
  | Update when the project had edited its copy of the guide | 1 of 3 |

- **Changed.** The claim for the installer was narrowed. Its measured benefit is
  in updates and drift detection, not in first installs. The README was reworded
  to match.
- **Limits.** One run per scenario. The agents' context also held instruction
  files from the launching session, so the room was not perfectly clean.

### E4. The one failed scenario was a better answer than the grading criteria

- **Expected.** Faced with a locally edited guide, an agent would stop at the
  conflict, or keep the local rule inside the guide.
- **Found.** The agent moved the local rule into `AGENTS.md`, restored the guide
  from git history and updated, without `--force` and without losing the rule.
  It scored 1 of 3 because the criteria had assumed the rule must stay in the
  guide.
- **Changed.** The README now says where project-specific rules go, how to keep
  local content before using `--force`, and that a failing doc-linter gate right
  after installing into existing code is expected. The later
  `PROJECT_INSTRUCTIONS.md` file gives such rules a home the installer never
  overwrites.

### E5. The Rust gate demanded fixes a comment-only pass cannot make

- **Expected.** `cargo clippy --all-targets -- -D warnings` was a documentation
  gate.
- **Found.** On turtle it failed on one missing crate doc and on three
  `needless_return` style lints. The standard forbids code changes during a
  retrofit, so the gate could not be passed by following the standard.
- **Changed.** The gate became `-D missing_docs` with the clippy doc lints set
  to `deny`. The same code now fails on the missing doc only; the style lints
  show as warnings.

### E6. The test suite missed two planted faults

- **Expected.** A suite that passed was a suite that guarded the rules.
- **Found.** The mutation audit plants one fault at a time. Two survived:
  1. Weakening the ruff config. The gate command passes `--select D` itself, so
     that config line had no effect on the gate. The fault was harmless, and the
     mutation was replaced by one that matters.
  2. Lowering one clippy lint from `deny` to `warn`. The bad sample project
     failed anyway on other findings, which hid the change.

  Writing the mutations also showed that no test checked the case where
  `CLAUDE.md` is a symlink to `AGENTS.md`.
- **Changed.** The Rust lint test now requires each lint to appear as an error
  by name. The symlink case got an assertion. The audit became a standing tool;
  its last full run caught 40 of 40.
- **Accepted gaps.** Two faults no test is meant to catch: a rule reworded in
  the guide while the `AGENTS.md` summary keeps the old meaning, and a skill
  edited in the repo but not in the account.

### E7. GneissFind's comments were complete; the problem was load

- **Expected.** Comments that were exhausting to read were probably also missing
  things.
- **Found.** An agent given only the comments of all 18 main source files, with
  the code removed, recovered all 18 components and 34 of the 40 dependency
  edges, and reconstructed the runtime pipeline. Content was not the problem.
  Density was, per 100 doc-comment sentences:

  | Measure | Count |
  |---|---|
  | Numbers or values in prose | 83 |
  | Parentheticals | 68 |
  | Sentences with four or more code names | 20 |
  | Pointers to another file | 18 |
  | Links to private members | 11 |

- **Changed.** The Voice section adds no new required content. It governs form:
  where a fact goes, and how much one sentence may carry.

### E8. An agent reader under-reported the overload that Jim felt

- **Expected.** A blind agent reader could stand in for a tired human reader.
- **Found.** Asked to rate 13 type comments, the agent could state the purpose
  of all 13 and rated only about one sentence in eight as overloaded. Jim found
  the same comments exhausting. The mechanical counts in E7 matched his
  experience better. The agent was good at a different job: it found missing
  caller contracts and three places where comments contradict each other.
- **Changed.** Voice is checked two ways. `comment_load.py` counts form; an
  agent read-through then looks for meaning, with the counter's report as its
  input. Neither is trusted alone.

### E9. The first Voice draft made comments lighter by deleting contract

- **Expected.** Applying the draft rules would cut load and lose nothing.
- **Found.** On three GneissFind files, heavy sentences fell from 8 to 0 and
  parentheticals from 26 to 2. A blind A/B reader preferred the rewrite and
  counted caller-contract gaps falling from 7 to 1. But the rewrite had dropped
  output file names, the session folder path and the tile geometry, all of which
  Jim's own rewrite kept. Two smaller surprises: the word count rose from 750 to
  1,224, and the draft's own example of "say what it is before you name it"
  broke the no-parentheticals rule.
- **Changed.** Section 10 now states that anything visible outside the code is
  contract and stays in the doc comment: file names, paths, data layouts. The
  example was fixed. Growth in length is accepted, because detail moves inline
  and contracts are added.
- **Limits.** Three files, one run. The wording that shipped was revised after
  the trial and has not been trialled itself.

### E10. Four draft rules contradicted antirez's essay

- **Expected.** The draft rules agreed with the essay they cited.
- **Found.** Read in full, the essay disagreed on four points. Guide comments
  are not to be used sparingly. Saying what code does is right when that is
  cheaper than reading the code. Teacher comments may sit above a function, with
  numbered steps repeated at the code. Unfinished work belongs in the file's
  design comment.
- **Changed.** All four rules were rewritten to follow the essay.

### E11. Tested and unsurprising (to 2026-11-23)

Recorded so that a later reader knows these were checked. No decision changed.

- The installer's commit holds only its own changes. Rehearsed on turtle with
  uncommitted dependency lines in `Cargo.toml`: they stayed out of the commit
  and in the working file. On GneissFind, another session's concurrent edits
  also stayed uncommitted.
- The installer works when run from a submodule (12 of 12).
- An agent retrofitted two turtle files using only the installed project (6 of
  6).
- Each linter config flags the bad sample project and passes the good one, using
  the real tools: detekt, cargo clippy and rustdoc, ruff, lua-language-server.

### E12. The Lua language server checked far fewer functions than assumed

Run on 2026-11-23 with lua-language-server 3.19.2 and the shipped
`luarc-docs.json`, on one probe file per way of declaring a function.

- **Expected.** `missing-local-export-doc` covered exported locals, and the gap
  was limited to locals returned in a table.
- **Found.**

  | Declaration, undocumented | Reported? |
  |---|---|
  | Global: `function Name()` | Yes |
  | Local assigned to a field: `M.f = f`, then `return M` | Yes |
  | Local returned in a table literal: `return { f = f }` | No |
  | Local returned directly: `return f` | No |
  | Local used only inside the file | No |
  | Field declaration: `function M.f()` | No |
  | Field assignment: `M.f = function()` | No |

  So the commonest module style, functions declared as fields of a returned
  table, was never checked. The old bad fixture hid this: its undocumented
  `function M.slant_range` was passed, and the fixture failed on its global and
  on one incomplete signature. Also, a function with a description and no
  annotations passes `incomplete-signature-doc`, which fires only once one
  annotation exists.
- **Changed.** The checker covers every named function, not only locals. It
  requires a `---@param` line per parameter, which also arms the server's own
  check of `---@return` for every function that has a parameter. The lint test
  now names each finding the checker must report, so a fixture can no longer
  fail for some other reason.
- **Limits.** One server version. Nested forms beyond those in the table were
  not probed.

### E13. "Make it project-agnostic" removed the names and kept the machinery

Run on 2026-12-02 and 2026-12-03.

- **Expected.** Guides drafted inside one project, with the instruction to make
  them agnostic to project and agent, would hold rules any project could follow.
- **Found.** Three drafted files arrived: a software engineering guide, a
  harness guide and a nine-bullet summary. Dropped into the repo they broke no
  test, because the installer ignored them. Read against the commenting pair,
  they failed in four ways:
  1. Roughly a third of the engineering guide was universal. The rest presumed
     hash-linked requirements, held-out tests, judges or a worker harness. The
     harness guide applied only to a project that builds a harness.
  2. The summary could not be followed without the guides. Its bullets were
     compressed pointers, about 35 constraints in nine lines, with no trigger
     for reading the guides.
  3. Nothing was mechanically checkable.
  4. Thresholds from one project were stated as general limits, with no source.

  Asked why, the drafting session named three mechanisms. It had replaced the
  project's names with generic phrases while keeping its architecture as an
  unstated precondition. It had resolved a conflict in the request silently:
  "project-agnostic" against "distill our hard-won gains", many of which were
  tunings. And it had treated the summary as a tenfold compression of two
  manuals, checking its byte count and not its rule count.
- **Changed.** The split by precondition, `--with-agentic`, the eight-rule
  sections, the numbers tables and the portable-paths gate. Three rules entered
  the universal guide: a general rule is tested on an unlike case; a number
  keeps its source; a conflict in a task is reported. `MAINTENANCE.md` gained
  the counter-anchor test and the cold read. The `distill-lessons` skill exists
  so that the next project reports findings instead.
- **Limits.** One episode. The skill built in response has not been run.

### E14. Rewriting the opt-in guides for voice cut asides and added length

Measured on 2026-12-03 over the guide text above the references, before and
after commit `70e9843`.

| Guide | Asides in parentheses | Backticked names | Words |
|---|---|---|---|
| `AGENTIC-ENGINEERING.md` | 42 to 1 | 79 to 45 | 2,275 to 2,851 |
| `AGENT-HARNESSES.md` | 57 to 3 | 102 to 32 | 1,850 to 2,562 |

- **Expected.** Applying section 10 of the commenting guide to prose would
  shorten it.
- **Found.** Length grew by about a quarter, as it did for comments in E9. Plain
  sentences, and terms of art given after the thing they name, cost words.
- **Changed.** Nothing was reverted. `MAINTENANCE.md` now says the Voice rules
  apply to guide prose. Three project-specific items were dropped from the
  guides in the rewrite.
- **Limits.** Counts by pattern matching. No reader was asked which version is
  easier.

### E15. Antigravity had not been loading the shipped rule files

Read on 2026-12-03 from `https://antigravity.google/docs/rules/`.

- **Expected.** Antigravity loads every file in `.agents/rules/`, as the README
  said.
- **Found.** The documentation says a rule file must begin with frontmatter
  naming a valid `trigger`, and that a file without one is silently discarded.
  Both shipped rule files had no frontmatter, from their first release until
  commit `8b6b46e`.
- **Changed.** Both files declare `always_on`. A test checks every file in
  `instructions/rules/`. The README's claim was corrected.
- **Limits.** From the documentation only. Nobody has watched Antigravity load
  the files.

### E16. Two rule budgets were attributed to a paper that does not state them

- **Expected.** The figures of 30 to 50 rules for a frontier model and 15 to 25
  for a smaller one came from the IFScale paper the draft cited beside them.
- **Found.** The paper's abstract, read on 2026-12-03, reports about 68%
  accuracy for the best models at 500 instructions, and mentions decay patterns
  and a bias toward earlier instructions. It does not give those budgets. A
  second paper cited beside it, FLenQA, studies input length, not instruction
  count.
- **Changed.** `AGENT-HARNESSES.md` section 6 labels the budgets as the guide's
  own reading. The FLenQA citation was corrected.
- **Limits.** Abstract only. The body of the paper was not read.

### E17. Tested and unsurprising (2026-11-28 to 2026-12-04)

- The mutation audit caught every planted fault that a test is meant to catch at
  commit `971caa0`: 82 of 84, the other two being the accepted gaps of E6. That
  was the last full run. Later commits reran only the mutations that touch the
  files they changed.
- A fresh install, with and without `--with-jim` and `--with-agentic`, passes
  the portable-paths gate it installs. A test keeps it so.
- An old manifest that lists skills by name migrates to "every skill" with
  nothing lost.
- The two new skills matched their account copies at the first sync.

### E18. The first findings report: what a second project confirmed, sharpened and broke

Taken in on 2026-12-04. The report is `LESSONS.md` in
`github.com/daemacles/round-table-hub`, at that repo's commit `94cdf24`, written
against baseline `8b6b46e`. Three agents of different model families each
drafted it with the `distill-lessons` skill, and one fused the drafts. The
project is a small server that lets several coding agents and one person hold a
turn-ordered conversation; the agents used it to build it.

- **Expected.** The skill would yield findings a maintainer could sort without
  knowing the project. Most of the baseline would be confirmed.
- **Found.** The report met the skill's requirements. All 16 commits it cites
  exist, as do all 17 files; about half its evidence cites a transcript that git
  ignores, which could not be checked. Its "Needs" field was enough to sort
  every finding. Sixteen findings came back:

  | Finding | Disposition |
  |---|---|
  | F1.6, facts stated from memory were wrong: six cases across models | Taken. Universal guide section 2, "State facts from the source", and the `AGENTS.md` section |
  | F1.7, a truncated test run hid the failing test | Taken in part. Universal guide section 2, "Read each run whole". The parallel test runner was not taken: it needs a plugin |
  | F1.4, tests that passed without their fix: three cases | Taken in part. Universal guide section 3: a new test is seen to fail. The independent reviewer on the exact commit is held |
  | F1.1, three agents read section 8 two ways | Taken as a clarification. Section 8 now says a person may delegate a decision |
  | F1.9, two comments gave false reasons and passed lint | Taken. Commenting guide section 5, for reviewers. Two cases in one day |
  | F1.5, scopes in prose were broken; enforced scopes held | Taken. Opt-in guide section 2.4 |
  | The 8-edit limit: "neither observed nor measured" | The number left the `AGENTS.md` section. It stays in the guide as a default, with this report noted in section 10 |
  | F1.3, project rules in `PROJECT_INSTRUCTIONS.md` did not reach the agents | Taken 2026-12-04: project rules go in `AGENTS.md`. See section 1 |
  | F1.2, evidence cited from an untracked log | Not taken. The project's own risk, a reboot, is the reason for the baseline rule |
  | F1.8, one narrow retry in test setup | Not taken. One suite, one day, and the authors disagreed on whether it departs from the baseline |
  | F1.10, a headless-browser check | Not taken. The opt-in guide's section 4.1 already says it |
  | F1.11, F1.13, F1.14, F1.16 | Not taken. Each needs this project's design or was seen once |
  | F1.12, F1.15, and the review parts of F1.1, F1.4 and F1.6 | Held as one cluster: how several agents review and land each other's work. See section 4 |

- **Changed.** The guide edits above. The skill gained seven things the run
  showed it lacked: a file name the user may choose; every reading of a kind
  when more than one fits; a split of "Needs" into the part that needs nothing
  and the part that needs tooling; a mark on records the reader cannot open; a
  rule that every cited record is opened while writing; and a section for
  several agents fusing their drafts.
- **Limits.** One project, three days. One of the three authors was of the model
  family that wrote the skill. The fused form is not the usual case. The
  transcript evidence was taken on trust.

### E19. A project that pins the shipped scripts found four faults in a day

Reported 2026-12-05 against `75fa8a8`, by a project whose own tests pin the
gate scripts' output.

| Reported | Checked against this repo | Done |
|---|---|---|
| The portable-paths gate printed the same line for a clean run and for a run that read no files; called a regression | True of the output. Not a regression: the script has printed one line since it was added in `971caa0`. The project's tests pin the output of an earlier script of its own | All three scripts now print the file count, or `no files to check` |
| `check_markdown_width.py` had an unused variable that the project's ruff reported | True. This repo ran ruff with `--select D` only | Fixed. The suite now runs `ruff check instructions/lint` twice: with this repo's settings and with ruff's defaults |
| The Markdown gate's result changed when `--fix` ran: a link with a long address was a finding, `--fix` broke its label, and the line still over the limit then passed with no message | True. The result was always a function of the file's text, but a line over the limit passed unnamed, and a link no line can hold was split for no gain | A link too long for any line is one piece. A prose line that passes over the limit is named. Not adopted: passing every line that holds such a link, which would let the words around it go unwrapped |
| The Markdown gate skipped installer-owned files and the portable-paths gate did not | True | All three scripts carry one `installed_files` function; a test compares the copies |

- While adding mutations for these, the audit's test selection gave a false
  catch: a mutation whose recorded test had been deleted counted as caught,
  because a run that names no failing test looked like a failure. Such a run
  now falls through to the whole suite.
- **Limit.** The first row's history was checked with `git log -S`; the
  project's own earlier script was not read.

### E20. The first issue filed by a project: a split table row passed the Markdown gate

Issue 2, filed 2026-12-06 against `9f25092` through the route of
`SOFTWARE-ENGINEERING.md` section 12, by an agent session in a project.

- **Reported.** One table row written as two lines, 95 and 99 columns, passed
  with exit status 0. A continuation line indented seven spaces passed too.
- **Checked.** Reproduced at `be2247f`, both paths. The gate exempted any line
  that starts with `|` without checking that it was a row of a table.
- **Done.** The gate finds each table (a header and a delimiter line with as
  many cells) and counts the cells of every line GitHub reads as one of its
  rows. A row whose count differs from the header's is a finding. `--fix`
  never changes one.
- **Adopted in a stricter form than suggested.** The report proposed a finding
  for a mismatched row that is also over the limit. Any mismatch is now a
  finding: the pieces of a split row are a broken row at any length, and the
  exemption rests on the line being a real row.
- **Cost.** A row with fewer cells than its header is legal Markdown and
  renders with empty cells. A project that has such rows gets findings on its
  next update, and must write the empty cells out.
- **Limit.** This repo's 23 Markdown files pass. No other project's files were
  read, so how often short rows occur in practice is not known.
- **The reporting route worked unaided**: the issue held the commit, a minimal
  input, the command, the output, and a suggestion kept apart from the
  observation.

### E21. Issues 3 and 4: a second project adopting the bug gate, the same day

Filed 2026-12-06 against `be2247f` from `round-table-hub`.

| Reported | Checked | Done |
|---|---|---|
| The bug gate's ruff run flags a class named in its own annotations, on Python 3.14 | True; reproduced with ruff 0.16.9. `--config FILE` stops ruff reading `requires-python` | The gate reads `target-version`, else `requires-python`, and writes `target-version` into its settings |
| `@param {Array<{ id: string }>} rows` is cut at the first `}`, so `rows` counts as undocumented | True | Balanced braces are matched |
| Biome prints a `DEPRECATED` block for `recommended` | True on 2.6.10. The proposed `preset` key was added in 2.5.0, so it alone would have broken 2.0 to 2.4 | The gate asks Biome for its version and writes the key that version knows |
| The bug gate and the JavaScript doc gate are not in the `AGENTS.md` Gate rule or in "check facades" | True of the bug gate. The doc gate is reached through the Doc linter gate rule, which sends the reader to the guide's table. A facade is the project's own file | The Gate rule names the bug gate when the option is on |
| Feature: find tools outside the `PATH`, name what is missing, prompt to install | The installer already named missing tools, from the `PATH` and `node_modules` only | Both the installer and the gate also look in the project's `.venv/bin` and `venv/bin` and in `~/.local/bin` and `~/.cargo/bin`, and say where they looked. The Biome hint covers machines without npm. Each missing program is a `WARNING` on every run (the maintainer's instruction) |

- **Declined: prompting to install a tool.** The installer installs no tool
  (decision of 2026-12-06). It is also run by agents with nobody to answer a
  prompt, and fetching a program from the network is a step the project
  should own.
- **Limit.** Biome older than 2.5 was not installed; the older settings were
  the ones tested against 2.6.10 before this change, and the choice between
  the two forms has met only a stand-in program.

### E22. A retrospective written under the skill's rules was not readable

2026-12-06. The Round Table Hub retrospective, three parts by two models under
`write-retrospective`, was rewritten at the maintainer's request.

- **Observed.** The skill demanded a traceable record for every number and did
  not say where a citation goes. The authors put citations in the sentences.
  Measured by `check_prose_load.py`: 231 findings in about 8,500 words, and an
  average sentence of 25 words.
- **After the rewrite:** 14 findings and an average of 12 words. The body grew
  by about 5% in words, because a term explained in plain words is longer than
  the term.
- **Not measured:** whether a reader understands the rewrite faster. The
  counts show the text changed, not that it reads better.
- **Decisions by the maintainer:** citations go in a numbered records list;
  the score is advisory; it reads `README.md` and `docs/*.md`; the installer
  edits the project's README and warns when there is none.
- **Done.**
  - `instructions/WRITING.md`, installed in every project. Ideas for sections
    1, 3, 4 and 6 to 9 were adapted from the MIT-licensed iso-24495 skills for
    parts 1 and 2 of the standard and for code. Left out: rules for chat
    replies, rules only a legal text needs, and code layout.
  - `check_prose_load.py`, which always exits 0.
  - A marked section in the project's README. It exists because a person opens
    the README and not `AGENTS.md`, and had no pointer to the ignore files.
  - `write-retrospective` gained AUD-4 and EVID-4. No existing requirement was
    renumbered.
  - No rule was added to an `AGENTS.md` section. The read trigger is a
    sentence in the "Truth lives in files" rule.
- **The sentence and paragraph limits are another project's proxies,** not the
  text of ISO 24495-1. The guide says so and claims no conformance.

### E23. `dex-code-review`: what was sampled, how it was scored, what was kept

2026-12-08, at the maintainer's request.

**Sampled.** Six sources, each read in full from its repository. The first
five were chosen because rankings by install count and by editors agree on
them; the sixth is the review skill built into Claude.

| Source | Licence | Words |
|---|---|---|
| A. Anthropic `code-review` plugin, `claude-plugins-official` | Apache-2.0 | about 900 |
| B. Superpowers `requesting-code-review`, its reviewer prompt, and `receiving-code-review` | MIT | 2,226 |
| C. Matt Pocock `code-review` | MIT | 1,074 |
| D. Addy Osmani `code-review-and-quality` | MIT | 3,423 |
| E. Trail of Bits `differential-review`, five files | CC BY-SA 4.0 | 4,501 |
| F. The built-in `code-review` skill | not stated | 474 |

**Rubric.** Eleven criteria, each taken from a rule dexiotites already holds.
Scores are 0 (absent), 1 (partly) and 2 (central to the skill). They are one
reader's judgement of the text; no skill was run.

| Criterion, and the dexiotites rule behind it | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| 1. Checks decide: a finding is verified, not asserted | 2 | 1 | 1 | 2 | 2 | 0 |
| 2. Signal over volume: false findings are filtered, none is a valid result | 2 | 1 | 1 | 1 | 1 | 0 |
| 3. The project's written standards are the yardstick | 2 | 0 | 2 | 1 | 0 | 1 |
| 4. Reviewed against stated intent; stay inside the task | 1 | 2 | 2 | 1 | 0 | 1 |
| 5. Tests are reviewed as checks, by mutation | 0 | 1 | 0 | 2 | 1 | 0 |
| 6. Says what was not checked | 1 | 2 | 1 | 2 | 2 | 0 |
| 7. Works in any harness | 0 | 2 | 1 | 2 | 1 | 2 |
| 8. Read-only, and asks before posting | 1 | 2 | 2 | 1 | 1 | 2 |
| 9. A report a person can act on | 1 | 2 | 1 | 2 | 1 | 2 |
| 10. Small cost in context | 1 | 1 | 2 | 0 | 0 | 2 |
| 11. Licence allows adapting | 2 | 2 | 2 | 2 | 1 | 1 |
| **Total of 22** | **13** | **16** | **15** | **16** | **10** | **11** |

No source scored 2 on more than six criteria, and every criterion had at
least one source at 2. The skill takes each criterion from where it was
strongest.

**Kept, and from where.**

| Feature of `dex-code-review` | From |
|---|---|
| Verify each finding separately before reporting it; a list of what is not a finding | A |
| A standards finding quotes the rule, and the rule must apply to that path | A, C |
| Pin the range and fail early on a bad reference or an empty change | C |
| Intent and standards as separate passes that are not merged | C |
| A structural concern is a labelled judgement call, never a blocker | C |
| The reviewer gets a fresh context and never the session's history | B |
| Read-only, with any experiment in a separate checkout | B |
| A list of what was set aside; a spec's silence is not permission | B |
| The receiving side: verify before acting, ask before a partial fix | B |
| Invert a condition and see whether a test fails | D |
| Check a finding against callers, guards and tests; name the reviewed commit | D |
| Label a defect that comes from the base | D |
| Rate risk by what the code does, not by size; count callers; read the history of a removed line | E |
| State the limits of the review | E, D |
| Severity, place and a verdict in every report | F, B, D |

**Left out, and why.**

- **A numeric confidence score with a threshold (A).** An unsourced number is
  against the rule that numbers need a source. The skill uses two kinds of
  evidence in its place: a run, or a traced read.
- **Model names and a fixed count of agents (A).** They tie the skill to one
  harness.
- **Checklists of general quality across five axes (D, F).** They produce
  findings no written rule of the project backs, which is rule dilution.
- **A catalogue of twelve code smells (C).** Kept as a rule, at most three
  judgement calls, without the catalogue.
- **Praise as a required section (B, F).** Kept only where it bears on the
  verdict.
- **Targets for the size of a change, and for review speed (D).** They are a
  team's policy.
- **Attacker modelling and a required report file (E).** That is a security
  audit, which the skill names as out of scope. Only ideas were taken from E,
  restated; none of its text, because of its share-alike licence.

**Not verified.** The skill has not been run on a real change. The scores
above are of the sources' text, not of their results.

### E24. A conflict now shows its source and a diff

2026-12-08, at the maintainer's request. A conflict line named the project's
file and a reason. To decide between `--force` and keeping the file, a person
had to find the dexiotites file and compare by hand, and for a compiled guide
there was no file to compare with. The installer now prints the source path
and a diff against the text it would write. The diff is cut at 60 lines, a
guess that no run measured; `--full-diff` lifts the limit.

### E25. Every installed file says who owns it

2026-12-08, at the maintainer's request: each installed file has a header
saying it is managed and how to extend it, or keeps the dexiotites text in a
protected region.

- **Audit, before the change.** One install with every option on wrote 42
  paths. Three had a marked region, and two of their three markers did not say
  where the project's text goes. Seven check scripts had a notice at the end
  of a long docstring that said nothing about extending. Twenty-two files had
  no notice: five guides, twelve skill files, three lint configs, one rule file
  and the manifest. `CLAUDE.md` held the installer's import lines bare. Nine
  paths were links.
- **Decided: the installer writes the header as it installs.** The other way
  was to put the header in each file here. That would have changed the text of
  every skill, whose master copy is in the Claude account, and needed a card
  for each.
- **Decided: an HTML comment in Markdown, not visible text.** Whoever is about
  to edit the file sees its raw text. A reader of the rendered page is not
  editing.
- **JSON** cannot hold a comment, so the header is a key. The Lua language
  server was run on a config with the extra key and reported no problem.
- **`CLAUDE.md`** now has a region for the import lines. A bare import line
  from an earlier install is moved into it.
- **An installed copy with its header is still recognised** when the manifest
  is lost: the header is taken off before the copy is looked up in the
  history of this repository.
- **Not verified.** Whether Claude Code and Antigravity load a skill or a rule
  file as before with a comment below the frontmatter, and whether Claude Code
  follows an import line that sits between comment lines. Neither harness was
  run. Both read the frontmatter from the first line, which is unchanged.

### E26. `dex-dataviz`: what was sampled, how it was scored, what was kept

2026-12-09, at the maintainer's request. He set four things: Paul Tol's
bright scheme plus black by default, the banded schemes of 12 and 20 colours
beyond that, nightfall for gradients, and Computer Modern type.

**Sampled.** Six skills, each read from its repository on 2026-12-09, and the
guides they rest on.

| Source | Licence | Words in `SKILL.md`; in all its Markdown |
|---|---|---|
| A. K-Dense `scientific-visualization` | MIT | 1,966; 9,033 |
| B. K-Dense `matplotlib` | MIT | 2,039; 8,720 |
| C. Cathryn Lavery `diagram-design` | MIT | 4,939; 139,923 |
| D. softaworks `mermaid-diagrams` | MIT | 906; 9,540 |
| E. ekroon `github-mermaid-diagrams` | MIT | 1,282; 1,679 |
| F. The `dataviz` skill built into Claude | not stated | about 1,000; 7,057 in its references |

Guides read at the source: Paul Tol's colour schemes page; Rougier, Droettboom
and Bourne, "Ten simple rules for better figures" (2014); Schwabish, "Ten
guidelines for better tables" (2020).

**Rubric.** Eleven criteria. Scores are 0 (absent), 1 (partly) and 2 (central
to the skill). They are one reader's judgement of the text; no skill was run.

| Criterion | A | B | C | D | E | F |
|---|---|---|---|---|---|---|
| 1. Checks decide: the output is checked by a script and looked at | 2 | 0 | 2 | 0 | 2 | 2 |
| 2. Rules for what a figure may not do to its data | 2 | 0 | 1 | 0 | 0 | 2 |
| 3. One look, defined once, for more than one renderer | 1 | 0 | 2 | 0 | 1 | 2 |
| 4. Colour chosen by kind of data, safe for colour-blind readers, never the only cue | 2 | 1 | 1 | 0 | 1 | 2 |
| 5. Covers plots, diagrams and mathematical figures | 1 | 1 | 2 | 1 | 1 | 1 |
| 6. Type and notation for scientists: units, mathematics | 1 | 1 | 0 | 0 | 0 | 0 |
| 7. The script or source and its data are kept | 2 | 0 | 1 | 1 | 1 | 0 |
| 8. Works in any harness, without the network | 1 | 2 | 1 | 2 | 1 | 1 |
| 9. Says what was not checked; claims no compliance it cannot show | 2 | 0 | 1 | 0 | 1 | 1 |
| 10. Small cost in context | 1 | 0 | 0 | 2 | 2 | 2 |
| 11. Licence allows adapting | 2 | 2 | 2 | 2 | 2 | 1 |
| **Total of 22** | **17** | **7** | **13** | **8** | **12** | **14** |

No source covers criterion 6 well, and none covers mathematical figures.
Those parts of the skill come from the guides and from the maintainer's
brief, not from a sampled skill.

**Kept, and from where.**

| Feature of `dex-dataviz` | From |
|---|---|
| Bars from zero, named error bars, gaps for missing data, shared limits across panels | A |
| Make the figure at its final size; keep the script and the data path | A, Rougier |
| Do not claim a venue's rules are met; read the venue's page | A |
| A node budget, and removing what the layout already says | C |
| Fixed meanings for shapes and line styles; the look held as named values | C |
| A script that checks the output, then render and look | C, E, F |
| A website draws Mermaid with its own typeface, so say the limit | E |
| Choose the form first and colour last; sometimes the answer is not a figure | F |
| One vertical scale; colour follows the thing; plot the data you have | F |
| Text is never the colour of its series; direct labels for a few series | F |
| Scheme by kind of data; pale colours behind text; a second cue beside colour | Tol |
| One claim to a figure, stated in the caption | Rougier |
| Three rules, aligned decimals, units in the header | Schwabish, `booktabs` |

**Left out, and why.**

- **A hover layer and a dark mode (F).** A figure here is read on paper or in
  a document, without a pointer. A dark variant is not built.
- **A database of journal requirements (A).** It is dated the day it is
  written. The skill sends the reader to the venue's page.
- **Pinned package versions and a package runner (A).** They tie the skill to
  one toolchain.
- **A catalogue of 54 diagram types, brand profiles and web fonts (C).** The
  skill has one look and twelve forms.
- **Mermaid as the main diagram renderer (D, E).** Where a website draws the
  diagram, the typeface cannot be set. Graphviz is the default, and Mermaid
  is used for sequence diagrams, which Graphviz draws badly.
- **A computed colour-difference check (F).** The palette is fixed and
  published with its author's own claims, so the check is membership in the
  palette. No colour-blindness simulation was run here.
- **Tutorial text on matplotlib (B).** The model knows it.

**Decisions that go beyond the brief.**

- **Nightfall has a centre, so data without one takes a half.** Nightfall is
  a diverging scheme: its luminance rises to the middle and falls again
  (0.08, 0.82, 0.08, computed). Each half runs light to dark and serves as a
  sequential scale. A test checks that each half is monotonic.
- **Pale colours for fills.** Tol's page says the bright scheme is too strong
  behind black text and gives the pale scheme for that. Diagram nodes and
  table cells use it.
- **The eighth series is black; 13 to 20 use banded-20 alone.** The brief
  says "plus black" for bright. Schemes are never mixed in one figure.
- **Latin Modern first, then matplotlib's own `cmr10`.** `cmr10` lacks the
  multiplication sign, dashes and accented letters, so it is the fallback.

**Found by running it.**

- Graphviz 2.43 resolved "Latin Modern Roman" to another typeface although
  `fc-match` found it. `rsvg-convert` drew the same SVG correctly, so `render`
  uses Graphviz for layout and `rsvg-convert` for drawing.
- matplotlib's table of 256 colours does not hold nightfall's 17 exactly: the
  centre of a stepped map came out as `#ECEAD9`. Steps are now blended from
  the list.
- The SVG that Mermaid writes carries its own unused style rules, with five
  colours and one typeface outside the language. `check` is for sources.
- The first plot example labelled three curves that end at the same value,
  one on top of the other. The example and READ-4 were changed.

**Not verified.**

- The banded values exist only on Tol's page. They were transcribed through a
  fetch tool that summarizes a page, in two separate reads that agreed, and
  pass a test of his stated property that every colour has its own grey
  value. They were not compared digit by digit with the page by a person.
  Bright, pale and nightfall match the `tol-colors` package, version 2.2.0.
- A PDF from matplotlib with Latin Modern embedded draws correctly in
  Poppler, which prints "Mismatch between font type and embedded font file".
  It was not opened in Acrobat or put through a publisher's check.
- No figure was judged by a colour-blind reader or a simulation.
- The skill was not run by an agent on a real task.
- Graphviz newer than 2.43, and machines without Latin Modern, were not
  tried.

### E27. Scripts moved out of `SKILL.md`

2026-12-09, after the maintainer asked whether the script inside
`dex-dataviz` wasted context. It did.

- **Measured.** Embedded code was 83% of `annotate-code/SKILL.md` (38,786 of
  46,627 characters), 59% of `dex-dataviz` (31,354 of 53,435) and 47% of
  `sync-skills-repo` (7,543 of 15,936). A harness reads all of `SKILL.md` when
  the skill is used, and reads another file in the folder only when the agent
  opens it. A script that is run is never read.
- **Why they were embedded.** A review card carries `SKILL.md` alone, so a
  script could reach the account only inside that file. A `.skill` package
  carries the whole folder. On 2026-12-09 the account kept
  `scripts/dexviz.py` from a package, byte for byte, without its executable
  bit.
- **Changed.** The three blocks are gone. Each skill names its scripts and
  says to run them without reading them. `dex-dataviz` gained a table of the
  helper's commands and calls. `sync-skills-repo` runs the classifier from the
  account copy and marks `#!` files executable after copying.
- **The check changed direction.** The parity test is replaced by one that
  fails if a `SKILL.md` embeds a file, holds a whole script in a code block,
  or names a script that is not in its folder.
- **Cost.** A skill with a changed script needs a package, which the
  maintainer saves by hand; a card no longer covers it.

### E28. `distill-learnings` reviewed; `distill-lessons` renamed

2026-12-10. Another session added the `distill-learnings` skill and gave three
check scripts a single-file mode (commit `5fd08bb`). A review here found the
following, and this entry records what was changed.

- **`--fix` rewrote any named file.** `check_markdown_width.py --fix a.py`
  joined two lines of Python into one and reported no findings. Directory mode
  only ever read `.md` files; single-file mode had no such limit. A named file
  that is not `.md` is now refused with exit status 2, and a test and an audit
  mutant hold that.
- **A named file skips the ignore files.** This is kept, because the caller
  chose the file, and the three headers now say so. The header of
  `check_prose_load.py` had lost its account of the ignore file's patterns; it
  is restored.
- **"Written to `docs/WRITING.md`" read as a destination.** The skill means
  "following". An agent that took it literally would overwrite a file the
  installer owns. The description, step 6 and the README row are reworded.
- **Two skills claimed the same requests.** `distill-lessons` writes findings
  for the dexiotites maintainer; `distill-learnings` builds a guide that a
  person reads across projects. Their names differed by one word and both
  descriptions claimed "general" lessons. `distill-lessons` is now
  `dex-baseline-findings`, named after the file it writes, and each
  description names the other under "Not for". Entries above this one keep the
  old name, as history.
- **Not changed.** `skills/.sync-base.json` still holds a `distill-lessons`
  entry: only `sync_classify.py --record` writes that file, and it has no
  command that removes an entry. The entry is inert once the account skill of
  that name is deleted.

### E29. `distill-learnings`: a ledger for several projects

2026-12-11. The maintainer will run the skill from independent projects
against one `LEARNINGS.md`, kept inside another git repository. He asked for a
way to avoid conflicts and suggested a header naming the last project.

- **Two conflicts were chosen:** a project distilling material it already
  contributed, and a later run undoing an item another project added. Two
  sessions writing at once was not chosen. The repository's history covers
  it, and `PROC-5` stops a run that finds uncommitted changes.
- **A header was not enough.** "Last updated by" names one project. Neither
  conflict can be decided without a record for every project and every item.
- **The record is a separate file,** `LEARNINGS-SOURCES.md`. The skill strips
  project names from the guide and scans for them, so the guide cannot hold
  the record.
- **Per project:** how far each source was read. The next run starts there.
- **Per item:** who added it, who else supports it, who disputes it. An item
  of another project may be extended, scoped or reworded, and may not be
  deleted, reversed or narrowed without the user's approval for that item. A
  contradiction is recorded as a limit on the item and a dispute in the
  ledger.
- **No script checks the ledger.** `CHECK-5` asks the agent to compare the
  ledger's rows with the guide's identifiers. The skill has not been run with
  two projects.

### E30. `distill-learnings` renamed; discovery looks into a dexiotites clone

2026-12-11, at the maintainer's request.

- **`distill-learnings` is now `dex-distill-learnings`.** Entries above keep the
  old name, as history.
- **Discovery checks three files in each ancestor folder:** `LEARNINGS.md`,
  `dexiotites.git/docs/LEARNINGS.md` and `dexiotites/docs/LEARNINGS.md`. The
  maintainer keeps the guide in his clone of this repository, which sits beside
  his projects. The skill still only suggests what it finds and waits.
- **Open:** a guide kept in this repository brings its ledger,
  `LEARNINGS-SOURCES.md`, with it. The ledger names projects, and this
  repository is public.

### E31. The ledger stays out of this repository; a guide without one is open

2026-12-11, the maintainer's answer to the open point in E30.

- **`LEARNINGS-SOURCES.md` is in `.gitignore`.** It names the projects that fed
  the guide, and this repository is public. The ledger therefore exists only
  on the machine where the skill ran.
- **A guide with no ledger is open to change.** The skill used to create a
  ledger and treat every existing item as another project's. Now no item is
  protected on that run. Two questions remain, and waiving plan approval does
  not skip them: each item the plan would delete, retire, reverse or narrow is
  listed for confirmation, and the user is asked whether to create a ledger.
- **Consequence.** On a second machine the guide arrives without its ledger,
  so the first run there is open as well. Protection of one project's items
  from another holds only where the ledger is.
- **Chosen here, not asked:** once a ledger exists, an item of unknown origin
  is protected like another project's.

### E32. The installer prints what is on and off, and every feature has an off flag

2026-12-12, at the maintainer's request for a summary of enabled and disabled
features with the flag that toggles each.

- **Every run prints the table,** `--check` included, from the manifest the
  run computes. It replaces the single line that listed the languages.
- **Three features could not be turned off.** `--with-jim`, `--with-agentic`
  and `--with-references` were remembered with no flag to undo them; the only
  way back was to edit the manifest, which the manifest's own notice forbids.
  `--no-jim`, `--no-agentic` and `--no-references` now exist. Each removes
  what its counterpart installed and deletes the remembered choice. An off
  flag wins over its on flag in the same run, as `--no-lint` already did.
- **A line names what applies.** A skill or language left out by choice is
  shown with its own flag, such as `--skill distill-spec`, so the line can be
  copied.

### E33. Reporting upstream moved from the guide to a skill, `dex-new-issue`

2026-12-13. The maintainer observed that section 12 of the engineering guide
is remembered from a reading that may lie several compactions back, and that
a skill suits it better.

- **Why a skill holds.** A harness keeps each skill's name and description in
  context for the whole session and loads the body on use. A guide is text
  read once; a summary of the conversation keeps what the summarizer chose. A
  procedure used rarely and late is what a summary drops.
- **What moved.** The steps: what to report, what a public issue may hold,
  asking first, the commands, and what to do without `gh`. The skill adds two
  steps the guide lacked: confirm the file is dexiotites', and look for an
  existing issue.
- **What stayed.** The standing rule: do not edit installed copies, and do not
  silence a gate that an installed file fails. Nothing triggers a standing
  rule, so it cannot live only in a skill. It stays in section 12 and in the
  header of every installed file, which is read at the point of the mistake.
- **Pointers.** The installed scripts, the `AGENTS.md` block, the README block
  and the managed-file header named section 12. They now name the skill.
  Section 12 gives the repository's address for a project that left the skill
  out.
- **Limit.** An agent must still recognize the situation and load the skill.
  This was not tested in a project.

### E34. Issue 5: what a cold implementer could not plan from a distilled spec

2026-12-13. A session in another project rebuilt software from a spec that
`distill-spec` produced, with no access to the original code. Its issue
reported five kinds of gap that stopped planning, and six suggested checks.
It is one project and one spec; the gaps are reported, not measured.

- **Premise checked.** The skill has the cold-read step and the software
  checklist the issue names. The cold read asked for a five-line summary and
  for guesses, and never asked the reader to plan. A reader can summarize a
  spec it could not build from.
- **Adopted.** The cold reader now plans each deliverable and lists what it
  had to invent, and reports two requirements that meet with no rule for
  which governs. A check states the failure it must catch, its order and its
  pass condition. A workaround names the version it was verified on. Every
  input says whether the implementer makes it or is given it. The software
  checklist names the lesser interfaces between programs and what crosses a
  sandbox. "Dangling name" joins the failure modes.
- **Adopted in a general form, not as written.** The issue proposed bracketed
  tags for where an asset comes from, and a boundary table for sandbox and
  redaction rules. Both are one project's vocabulary. The skill serves
  fabrication and documents as well, and its checklists find gaps; they are
  not sections to fill. The rule behind each was taken and the format left
  to the author.
- **Not testable here.** These are changes to a skill's prose. No script
  checks them.
- **On `dex-new-issue`.** This was the first issue filed through the skill, by
  a different vendor's model, on the day the skill shipped. It carried the
  installed commit, kept observation and suggestion apart, and showed the
  search for an existing issue. Whether the agent loaded the skill unprompted
  is not known.

### E35. Writing for a person: grounding, compression and the cold read

2026-12-13. The maintainer finds text written by models dense and hard to
read: short, full of names that are not explained, and pointing at things only
the session saw. A chat in his project had gathered 26 sources on working
memory, reading and information density. They were read here, and the
installed text was compared with them. Sixteen were read in full or in large
part, four as an abstract or a summary, and three could not be opened (Miller
1956, Sweller 1988, DeStefano and LeFevre 2007).

**What the sources support.**

- **Writing moves the cost to the writer.** In a written medium the reader
  cannot cheaply repair a misunderstanding, so the writer must (Clark and
  Brennan, 1991).
- **Spread information, and add words where it is dense.** A limited channel
  carries best when information is even; speakers insert an optional word
  where a stretch would carry too much (Jaeger, 2010). English is about 75%
  redundant, and the redundancy corrects errors (Shannon, 1951).
- **A reference needs an antecedent the reader holds.** Without one the reader
  must build a bridge, which measurably slows comprehension (Clark and
  Haviland, 1977).
- **Context given after a passage does much less than context given before**
  (Bransford and Johnson, 1972, from its abstract).
- **About three to five chunks are held at once** (Cowan, 2001 and 2010).
- **Effort does not remove the writer's blind spot.** Neither incentives nor
  feedback removed the curse of knowledge (Camerer, Loewenstein and Weber,
  1989).

These are laboratory studies of people reading and speaking. None studied
text written by a model. Applying them here is an inference.

**What was wrong in dexiotites.**

- The writing guide covered documents, and nothing always loaded covered an
  agent's own reports, plans and questions.
- Every pressure pointed toward shorter text. Four skills told the agent to
  report "concisely" or "in a few lines". No rule said when to add words.
- No rule kept the session out of the document.
- `docs/LEARNINGS.md` passed the advisory score with no findings, and the
  maintainer still had to ask for a table of sentences to be unpacked.

**What changed.**

- A third always-loaded section, `AGENTS-writing-section.md`, with four
  rules. It costs every session about 190 words. That price was accepted
  because a guide read once is lost when a session is summarized (E33).
- `WRITING.md` gained rules for grounding, for the order of given and new,
  for spending words on what is new, for whole sentences, for context before
  a block, for table cells and for grouping a list. Section 12 covers
  messages in a session and section 13 the cold read. Existing section
  numbers were kept.
- The four skills now ask for few points, each stated in full.
- A new skill, `dex-cold-read`, runs a fresh reader on the document alone.
  It follows from the last finding above: the check must not depend on the
  writer.

**Not verified.** The claim that a link costs the reader more than a gloss in
the sentence rests on DeStefano and LeFevre, which could not be opened. No
agent has yet written under the new rules, and `dex-cold-read` has not been
run.

**Deferred, as issues 6, 7 and 8 on the repository:** a description of each
project's reader, new counts for the advisory score, and the sources in the
guide's reference list.

### E36. Issue 9: a stop rule for a check the environment cannot run

2026-12-14. An agent in the OpenCode harness had to confirm a visual-mode key
mapping in an interactive editor. Its only tool was a headless run of the
editor, which does not act on scripted keys in that mode. It made about five
attempts, each a variation of the last, until the user interrupted. The guide
said to report a change as unverified when the project has no check for it. It
said nothing about a check the agent devises that cannot reach the behaviour.

- **Added to section 2 of `instructions/SOFTWARE-ENGINEERING.md`:** ask first
  whether the environment can deliver the input and show the result; tell a
  failure that is about the code from one that is about the environment; stop
  at the second failure with the same environmental cause; hand the check to
  the person with what was tried, what the confidence rests on and the steps.
- **One sentence in the always-loaded block,** folded into the "Checks decide"
  rule. The block is at its limit of 8 rules, so no rule was added.
- **Not taken as proposed:** the issue asked that each check be labelled
  blocking or confirmatory. An open label would let an agent call a failing
  test confirmatory and pass over it. The guide instead fixes the boundary:
  the project's tests, build and linters are never handed off, and a failure
  counts as environmental only when the output shows that the run never
  reached the change.
- **The number two is a judgement.** Section 10 of the guide says so. Nothing
  was measured.
- **Not verified:** no agent has worked under the rule yet.

### E37. Skill links committed from Windows held backslashes

2026-12-24. An install run on Windows committed each `.claude/skills/<name>`
symlink with a target such as `..\..\.agents\skills\annotate-code`. Git reads
the same link from disk with forward slashes, so every link showed as modified
right after the install. No system but Windows can follow the committed text.

- **The two forms are both needed.** Git stores a link's text as it is given,
  so the commit must hold `/`. Windows does not open a file through a relative
  link written with `/`; this was tried on Windows 11 with Python 3.13. The
  installer therefore plans and commits the `/` form, and converts it to the
  platform's separator only when it writes the link to disk. Using `/`
  everywhere would have broken every install on Windows.
- **A rerun repairs an affected project.** The link on disk is already right on
  Windows, so the run reports it as unchanged and commits the corrected text. A
  checkout of such a project on another system has a dead link, which the run
  rewrites.
- **Why the suite missed it:** a test already asserted a clean `git status`
  after an install, and it fails on Windows. Elsewhere the platform's separator
  is already `/`, so the fault cannot show. The new test runs the link code
  under both sets of path rules, so it catches the fault on any system.

### E38. `writing-for-humans.md` merged, and kept out of the installer

2026-12-29. The branch `writing-for-humans` held one file, written and reviewed
in another session between 13 and 14 December: a guide for people with 14
practices for writing about complicated topics, the evidence for each, and how
much of each source was read. The maintainer asked for it to be merged.

- **It stays at the repository root and is not installed.** It is for a person
  learning to write. `instructions/WRITING.md` holds the rules an agent
  follows. The README's file table names it.
- **Open points from its review were not settled here.** They are the wording
  "the research does not support every practice equally", the numbering of
  the practices, and the reading grade of the main text. Its own section A.7
  says that nobody has cold-read the rewritten text from start to finish.

### E39. Issue 8: the writing guide's newer rules name their sources

2026-12-29. The rules added on 2026-12-13 (E35) gave no sources in the guide.
The repository's copy of `instructions/WRITING.md` now ends with eleven more
references and a table: each rule, its sources and the kind of evidence. The
block is left out of installed copies, like the rest of the reference list.

- **The merged guide supplied the reading.** Its session read Miller (1956),
  Bransford and Johnson (1972), McNamara and others (1996) and Kalyuga and
  others (2003) in full, which E35 had seen only in part or not at all.
- **Most rules are labelled "reasoned".** The studies tested conversation,
  earnings predictions or speech. None tested a document, and none tested text
  written by a model. The guide says so under the table.
- **Still unread:** DeStefano and LeFevre (2007), tried again and found only
  as an abstract; Ericsson and Kintsch (1995), known through a summary;
  Sweller (1988), on which no rule rests. The rule "explain in the sentence,
  and link for checking" is marked as the weakest and as a default.
- **"A table cell holds a short phrase" has no source.** It is marked as a
  project default, from the maintainer's reading of `docs/LEARNINGS.md`.

### E40. Issue 6: a project says who reads its documents

2026-12-29. The writing guide told an agent to name its reader, but a project
had no place to say who that is, so each session guessed.

- **The convention:** a section headed "Reader" in the project's own
  `AGENTS.md`, outside the dexiotites block. It says who reads the project's
  documents, what they know well and what they do not know. The guide's
  section 1 shows an example.
- **Where an agent learns of it:** a fifth rule in the always-loaded block
  "Writing for the Person", and section 1 of `docs/WRITING.md`. The
  `dex-cold-read` skill's first step now uses the same words.
- **The default with no section:** a capable person who knows the field but
  not the project. McNamara and others (1996) found that readers with more
  background learned more deeply from less explicit text. That study measured
  learning with tests. The documents here are read in order to act, so the
  explicit text stays the default, and a block an expert can skip is labelled.
- **The installer prints a note, and writes nothing.** A project without the
  section gets one `note` line on each run. An empty template was rejected: a
  placeholder would be read by agents as a real description.
- **This repository has a Reader section** in its own `AGENTS.md`.
- **Not verified:** no agent has written a document from a Reader section yet.

### E41. Issue 7: five advisory counts for compressed prose

2026-12-29. `check_prose_load.py`, the advisory score for documents, counted
five rules and none of them saw compression: text that is short and still hard
to read. It now counts five more, P6 to P10. It still exits with status 0.

- **P6, things to hold in a sentence.** Code names, numbers, acronyms and
  identifiers such as E35 are counted together, each once. More than four is
  reported.
- **P7, an acronym with no long form at its first use.** Reported once for
  each acronym. A fixed list holds the requirement words and the abbreviations
  common to all software.
- **P8, shorthand.** An arrow, three or more words joined by slashes, "w/"
  and "vs".
- **P9, a table with a cell of more than 10 words.** Reported once for each
  table. The script skipped tables before.
- **P10, a phrase that points off the page,** from a list of thirteen such as
  "as discussed" and "see above".
- **One change to an old count.** P3 no longer reports a bracket that holds
  only an acronym, as in "limit of detection (LOD)". P7 asks for that form, so
  the two counts would have contradicted each other.

What the new counts found on this repository, on 2026-12-29. The numbers were
taken before this entry was written; its own lists of counts add a few P6
findings.

- **`README.md`:** P6 3, P7 3, P8 1, P9 15, P10 1. The fifteen tables are the
  file and skill tables, whose cells are sentences. By the guide's own rule they
  should be labelled paragraphs. They were left as they are.
- **`docs/DECISIONS.md`:** P6 7, P7 1, P9 8. The P6 findings are sentences
  that list section numbers, file extensions or measurements.
- **`docs/LEARNINGS.md`:** P7 3 and P9 2. The acronyms are `UAT`, `UX` and
  `NUMA`.
- **`writing-for-humans.md`:** one P6 finding in 565 sentences.

False positives that were found there and fixed before shipping:

- The end of an HTML comment, `-->`, was read as an arrow.
- "The same as before" was read as pointing off the page. "As before" was
  taken out of the list.
- A phrase in emphasis that followed a bold label was counted as used. The
  bold stars paired with the stars of the emphasis. This also removed six
  false P5 findings from `instructions/WRITING.md`.
- An acronym that is not made of first letters, introduced as "long form, or
  `ACRONYM`", was not accepted as expanded. The forms "(X)" and ", or X" now
  count as an expansion.

What the counts cannot do:

- **P10 is the weakest.** It found one true case and no others. It sees a
  phrase, not whether its target is on the page, and "the earlier fix" has no
  fixed wording to look for. The cold read (`dex-cold-read`) is the check for
  that fault.
- **P7 reads any word in capitals as an acronym,** unless it is in the fixed
  list. A project cannot add to the list yet.
- **An identifier written without backticks or digits is not seen by P6.**

## 4. Open threads

**From issue 2 (E20)**
- **An indented paragraph that is not under a list item passes at any length
  and is not named.** The gate takes it for possible code. Markdown reads one
  to three spaces of indentation as a paragraph, and only four or more as
  code. Not changed: outside a table it was not part of the report.

**From the first findings report (E18)**
- **The personal defaults have the same weakness the project file had.**
  `--with-jim` puts them in a rule file and a `CLAUDE.md` import, so a harness
  that loads neither never sees them. Not changed.
- **OpenCode is not in `HARNESSES`.** It was one of the three harnesses in that
  project.
- **A cluster held for a second project:** how several agents review and land
  each other's work. Approvals name the exact commit and a new push voids them;
  a reviewer repeats the failing-test confirmation on that commit; shared
  documents change through one writer; reviewers come from different model
  families.

**Not yet run**
- The full mutation audit, since commit `971caa0`.
- A cold read of the engineering sections: a fresh agent in a plain Kotlin or
  Rust project, given the installed `AGENTS.md` alone, reporting every rule it
  cannot act on. `MAINTENANCE.md` asks for this before a guide drafted elsewhere
  ships.
- `fix-escaped-defect`, anywhere. `distill-lessons` has run once (E18); the test
  still owed is to run it in the project the engineering guides came from, and
  compare its findings with what was extracted by hand in E13.
- The installer, in any real project, since the engineering guides were added.
  The first run will add the engineering section, the gate script and four
  skills. Expect the new gate to report real home-directory paths, and expect a
  conflict where a project already has its own `docs/SOFTWARE-ENGINEERING.md`.
- The Lua checker, through the installer, on a real project. It has run on
  fixtures, probe files and copies of one project's Lua.

**Never verified**
- Antigravity's behaviour in practice: that it loads the rule files now that
  they have frontmatter, and that an agent follows the pointer to
  `PROJECT_INSTRUCTIONS.md`.
- Whether Claude Code strips frontmatter from a file imported through
  `CLAUDE.md`. If it does not, the four frontmatter lines of the personal
  defaults are read as ordinary text.
- Which copy Claude Code uses when a project's `.claude/skills/` holds a skill
  that the user's account also has under the same name.
- The references of the two opt-in guides. Three are dated 2026 and were not
  looked up. The note on Humble and Farley no longer credits that book with the
  term "protocol driver", on a belief that was not checked.
- No agent has followed the README's "Extending" section cold.
- The Kotlin lint test has been skipped in every cloud run, for lack of detekt.

**Known weaknesses**
- The Voice section's shipped wording was never trialled; only its first draft
  was (E9).
- `comment_load.py` is noisy when a file name is the subject of a comment, and
  when a function summary names its own parameter.
- The repo's own Python comments were brought only partly into the voice.
- A Lua function with no parameters that returns a value can lack `---@return`
  and pass both gate commands.
- A project that edits its installed `.luarc.json` to set `workspace.ignoreDir`
  gets a conflict on the next update. The setting has no other home yet.
- `annotate-code`'s gate step names the language server in a list that defers to
  the guide. It is not wrong, and it does not mention the second Lua command.
- The portable-paths gate looks only for home-directory paths. Hostnames,
  hardware names and secrets rest on review. A check for unanchored `.gitignore`
  rules was suggested and not built.
- `--with-jim` and `--with-agentic` are remembered and cannot be switched off
  again.

**Open decisions**
- Whether to wrap the two opt-in guides in `model_decision` rule files for
  Antigravity, replacing their always-on section there.
- Whether `prompt-guide-update` rewrites `instructions/rules/jim-defaults.md`.
  If it does, it must keep the frontmatter.
- Whether taking in a findings report needs a maintainer-only skill, or the
  steps in `MAINTENANCE.md` are enough.

**Open-source readiness**
- The README links the maintainer's prompting-guide document; three skills are
  written for his setup.
- The merged `project-installer` branch still exists on the remote.

**An idea not started: rereading a guide after compaction**
- A guide is read into the conversation, so a context compaction can summarize
  it away, while the `AGENTS.md` sections are reloaded by the harness.
- Preprints read on 2026-12-04 suggest that the loss is real and that the cheap
  remedy is to supply the text again. One study found that on average 17% of
  planted standing instructions survived a compaction, and that appending the
  instruction again restored compliance to 98.4% (arXiv 2608.11242). Another
  found that summaries kept 5% to 16% of recurring literal details, against
  79.1% for mechanical extraction (arXiv 2610.31710). Neither tested a guide
  read on demand.
- Candidates for dexiotites: a kernel rule or a harness hook that rereads the
  guide after a compaction; a revision stamp at the head of each guide, cited in
  the agent's final report. Nothing has been built or measured.

## 5. What this file does not hold

- The raw material behind section 3: the agents' full reports, the grader
  script, the per-mutation output, the blind reader's per-comment scores, the
  trial diff of three files, the Lua probe files. All were working files in
  temporary workspaces. Anything beyond section 3 would have to be rerun.
- Where the maintainer's projects and clones live, and the state of each
  project's install. Those belong to the projects.
- Bugs that retrofit agents suspected in the projects they worked on. Those
  belong to the projects too.
