# Maintenance & Authoring Checklist (`dexiotites`)

This checklist guards against semantic and cross-agent regressions that
lower-tier models commonly miss. Mechanical invariants (no script text inside a
`SKILL.md`, every script a skill names present in its folder, `#!` executable
bits, valid `SKILL.md` frontmatter, `README.md` skill-table coverage and
external-requirements column, guide section numbers and the citations of them,
finish-gate commands, file paths and links named in the docs, trailing newlines,
and clean skill folders with no `__pycache__`) are enforced automatically by
`tests/test_repo_hygiene.py`. `tests/mutation_audit.py` checks the tests
themselves: it plants one fault at a time and reports any that the suite fails
to catch.

**Required gate on every edit:**
1. Read and check every section below that matches what you touched.
2. Run `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` and
   fix any failure before committing or finishing.

---

## 1. Editing or adding a `SKILL.md`

- **A new skill folder is installed into every project.** `install.py` copies
  every folder in `skills/` that has a `SKILL.md`, and an update brings it to
  projects that installed earlier. Give it an entry in `SKILL_RULES` in
  `install.py` and a row in the matching `README.md` skills table. The entry
  records two decisions: whether the skill is personal (installed only with
  `--with-jim`), and which Claude-only tools it needs, which the installer
  prints as a note. *(A hygiene test fails until the entry exists, so no skill
  reaches projects unreviewed.)*
- **Plain-language activation (`description:`):** State *what* the skill does
  and *when* to use it in third person without assuming slash commands (`/foo`)
  are the only trigger. *(Prevents silent non-activation in description-routed
  agents like Antigravity.)*
- **Step 0 vs. Step N dependency audit:** List every MCP connector, CLI binary,
  and external skill called anywhere in Steps 1..N. Verify each one is checked
  in Step 0 / Preconditions (for example, **both** Google Drive and Google Docs
  if both are called) and listed in `README.md`'s external-requirements column.
- **Advertisement parity:** Every flag/argument in the Arguments table and every
  section heading in the Template must have concrete rules in the body.
  *(Prevents hollow options like advertising an evaluation harness with an
  undefined appendix.)*
- **Explicit interactive pauses:** Whenever a step asks the user questions that
  a later step acts on, write **"stop and wait for the user's reply"** at the
  end of that step. *(Prevents lower-tier models from assuming defaults and
  completing both steps in a single turn.)*
- **Zero-context subagent isolation:** Whenever a step spawns a "fresh" or
  "cold-read" subagent, explicitly forbid reading workspace files, git history,
  and transcripts inside the subagent prompt. *(Coding-agent subagents in
  Antigravity and Claude Code inherit file/search tools by default.)*
- **Run every example a skill prints, and look at what it draws.** A code or
  diagram example is extracted from the `SKILL.md` and run before the skill
  ships; a picture it makes is opened. *(The first plot example in
  `dex-dataviz` ran without error and drew three labels on top of one
  another.)*
- **A script is a file the agent runs, not text the agent reads.** Put it in
  the skill's `scripts/` folder, say "run it; do not read it", and give the
  few lines of usage the agent needs in `SKILL.md`. *(Three skills carried
  their scripts inside `SKILL.md`, which made 47% to 83% of each file code
  that was read on every use.)*
- **Workspace vs. Claude Project storage:** In portable skills (`annotate-code`,
  `distill-spec`, and future repo-usable skills), pair every mention of "Project
  knowledge" or "attached files" with its git-workspace equivalent (`docs/`,
  `specs/`, `AGENTS.md`).
- **Coupled state across skills:** If Skill A updates data that Skill B embeds
  as a fallback snapshot (e.g., `prompt-guide-update` Section 1 vs.
  `prompt-lint`'s fallback checklist), add a reminder at Skill A's
  verification/reply step naming Skill B's file.

## 2. Editing standards or examples (`instructions/`)

- **Rule ↔ example cross-check:** Re-read every worked example in the file
  against every rule you added or changed in the same edit. *(Prevents
  contradictions such as mandating `@property` in rules while using `@param` in
  the example.)*
- **Lint config ↔ guide cross-check:** When a rule in `COMMENTING.md` changes,
  check the matching config in `instructions/lint/` and its fixtures in
  `tests/fixtures/lint/` (e.g. the `@property` vs `@param` rule is also
  `OutdatedDocumentation.allowParamOnConstructorProperties`). *(Prevents the
  linter enforcing a different rule from the one the guide states.)*
- **Anti-boilerplate & inheritance clauses:** Whenever requiring multi-part doc
  comments (side effects, errors, calling contract), state *"omit when pure,
  infallible, and unrestricted"* so literal models do not emit
  `"Side effects: none"` noise, and specify behavior for `override` / trait
  implementations and unit test files.

- **Three engineering guides, one owner per rule:** `SOFTWARE-ENGINEERING.md` is
  installed in every project, so it may hold only rules that need nothing beyond
  git, source files and the project's existing test and lint commands. A rule
  that needs requirements files, held-out tests, judges or a harness goes in
  `AGENTIC-ENGINEERING.md` or `AGENT-HARNESSES.md`, which cite the universal
  guide instead of repeating it.
- **Counter-anchor test for a universal rule:** before a rule enters
  `SOFTWARE-ENGINEERING.md` or its `AGENTS.md` section, apply it to two projects
  unlike the one it came from: a mobile app with no agent tooling, and a script
  of three files. An agent there must be able to follow the rule as written. A
  rule that fails either case is opt-in. *(A draft made "project-agnostic"
  inside one project kept that project's machinery as an unstated precondition:
  only its names had been removed.)*
- **Taking in a findings report:** lessons arrive from a project as
  `docs/BASELINE-FINDINGS.md`, written by the `dex-baseline-findings` skill. The
  report describes; this repo decides. For each finding:
  1. Read its *Needs* field and apply the counter-anchor test above. That
     settles universal, opt-in, or not taken.
  2. Check its *Relation* against the current guides, not the baseline commit
     the report names: the rule may have changed since.
  3. Take a *contradicts* finding as a question about the baseline rule. Narrow
     or remove the rule if the evidence holds; do not add an exception beside
     it.
  4. Write the rule in this repo's words, without the project's names. Its
     numbers go in the guide's "Where the numbers come from" table, with the
     conditions the finding gives.
  5. A finding observed once is recorded with that limit, or held until a second
     project reports it.

  Use the *unused* list to look for kernel rules that could give up their slot.
  Tell the user which findings were not taken and why.
- **Cold read before a guide drafted elsewhere ships:** text written in another
  project's session is reviewed here, against `install.py` and this file, by a
  reader with none of that session's history. Ask the reader to follow the
  `AGENTS.md` section alone in an ordinary project and report every rule it
  could not act on.
- **Section ↔ guide cross-check:** each rule in `AGENTS-engineering-section.md`
  and `AGENTS-agentic-section.md` must be followable without opening the guide,
  and must cite the guide section it summarizes. A section selects; it does not
  compress. It holds the rules an agent needs most often, eight at most, and
  says when to read the guide for the rest. It is not a summary of every
  chapter. Sections are loaded in every session, and `AGENT-HARNESSES.md` §4.1
  explains what a long rule list costs. *(A test caps the count.)*
- **Labels already taken:** "Tier 1" means the doc-linter gate of
  `COMMENTING.md` §8. The engineering guides name their verification methods and
  triage passes instead of numbering them as tiers.
- **Numbers need a source:** a threshold in a guide either cites its source or
  is listed in that guide's "Where the numbers come from" table as a
  project-derived default. The prose names the limit; the table holds its value,
  so each number is stated once.
- **The guides follow the Voice rules they ship:** `COMMENTING.md` §10 applies
  to guide prose too. Say what a thing is before naming it, give a term of art
  after the plain words, keep asides out of sentences, and turn a sentence that
  needs more than two code names into a list.
- **Prose for a person follows `instructions/WRITING.md`,** in this repo as in
  a project: `README.md`, `docs/DECISIONS.md` and the guides. Run
  `python3 instructions/lint/check_prose_load.py .` on a document you wrote or
  rewrote and read what it names. The score is advice: this repo's README has
  findings that are right to leave, such as a sentence listing file suffixes.
- **A number in a guide example is counted, not estimated.** *(The first draft
  of the before-and-after example in `WRITING.md` gave a word count from
  memory.)*
- **Text the installer writes into a project's own file must pass the gates
  that project runs.** The README section is wrapped at 80 columns, and a test
  runs the installed Markdown gate over it.
- **A new kind of installed file needs its header before it ships.** Add its
  answer to `how_to_extend` in `install.py`, and its comment form to `stamp` if
  the file type is new. The installer raises an error without one, and
  `TestEveryInstalledFileSaysWhoOwnsIt` installs everything and checks each
  path. A file the installer shares with the project gets a marked region
  whose opening marker says where the project's own text goes.
- **Compare an installed file with its source through `stamp`,** not byte for
  byte: the installed copy carries the header and the source does not.
- **A message about a conflict gives what the reader needs to decide:** which
  file the installer's version comes from, and how it differs from theirs.
  Naming the path and a reason is not enough. Diff against what would be
  written, which for a compiled or merged file is not the source file.
- **Markdown wraps at 80 columns:** run
  `python3 instructions/lint/check_markdown_width.py --fix .` after editing a
  `.md` file. Tables, code and headings are left alone. Skills are wrapped too;
  a skill rewrapped here needs the same text in the account copy. Tests that
  look for two things "on the same line" use `_logical_lines`, which joins a
  wrapped paragraph or list item. *(A wrapped sentence broke a line-based
  test.)*
- **A shipped script is linted by the project, not only here:**
  `ruff check instructions/lint` must pass under this repo's settings and
  under ruff's defaults (`--isolated`). The test suite runs both. *(A project's
  ruff reported an unused variable in an installed script it may not edit.)*
- **A check script says what it read:** a clean run prints its file count, and
  a run that read nothing prints `no files to check`. Tests pin both lines for
  each script.
- **One rule for installer-owned files:** every `check_*.py` carries the same
  `installed_files` function and leaves those files out. A test compares the
  copies. *(One gate exempted a file that its sibling checked.)*
- **Language-specific text in a compiled guide sits inside markers:**
  `<!-- dexiotites:only Name -->` around a block, or
  `<!-- dexiotites:by-language -->` around a table or list whose rows and items
  name their language. Text outside the markers reaches every project, so it
  must not name a tool, tag or syntax of one language. Section headings stay
  outside the markers: other files cite them by number.
- **Reading for the human maintainer goes last in a guide, inside
  `<!-- dexiotites:repo-only -->` markers.** It is not installed. A number the
  guide's body cites from it ("reference 18") is resolved through the link the
  installed copy carries, so keep such citations rare.
- **Installed text must pass the installed gate:** the guides and scripts land
  in projects as tracked files. Write example paths with placeholders
  (`/home/<name>/…`), or `check_portable_paths.py` will fail on dexiotites' own
  text.

- **Every file in `instructions/rules/` starts with trigger frontmatter:**
  Antigravity drops a rule file that lacks it, with no message. Choose
  `always_on` for a standing rule that applies whatever the task is, and keep
  the file short. Choose `model_decision` for a detailed guide to one kind of
  task, and write its `description` as the trigger: what the task looks like, in
  the words a request would use. Values are snake_case. *(A test checks the
  frontmatter. For two installs, both rule files shipped without it and
  Antigravity never loaded them.)*

## 3. Editing the installer (`install.py`) or what it installs

- **Safety properties are tests:** a second run changes nothing; any conflict
  means nothing is written; content the project owns is replaced only with
  `--force`; the commit holds the installer's changes and none of the user's
  uncommitted work. Every new kind of file the installer writes needs a case in
  `tests/test_install.py` for each of these. *(Prevents an installer change from
  clobbering a project's own files.)*
- **Renames are breaking:** `docs/COMMENTING.md`, `.agents/skills/<name>/`, the
  `Code Comments` heading and the `dexiotites:begin`/`end` markers are how the
  installer finds earlier installs. Changing one needs migration code for
  projects already installed, plus a test of it.
- **Guide section numbers are an interface:** `COMMENTING.md` §2, §3, §4, §6, §8
  and §9 are cited from the skill, the `AGENTS.md` section, the lint configs and
  the README. Add new sections at the end; the hygiene tests fail on a
  renumbering.

### Taking in a report from a project

Projects report faults and suggestions as GitHub issues
(`SOFTWARE-ENGINEERING.md` §12, `.github/ISSUE_TEMPLATE/report.md`).

- **Check the premise first:** read the file and its history before accepting
  what the report says happened. *(A report called an output line a regression;
  `git log -S` showed the script had never printed anything else.)*
- **Look for the same fault in sibling files:** a reporter sees one script.
- **An exemption must check that the thing is what it looks like.** A rule of
  the form "a line that starts like X is exempt" passes anything dressed as X.
  *(The Markdown gate exempted every line starting with `|` as a table row, so
  a row split across lines passed at 99 columns; issue 2.)*
- **Weigh a suggested rule against other projects:** adopt, adopt in part, or
  decline, and say which in the issue.
- **A fix needs a test and a mutation,** like any other change here.
- **Record the outcome** as an evidence entry in `docs/DECISIONS.md` when the
  report changed a decision, and close the issue with the commit.

## 4. Editing parsers, lexers, or verification scripts

- **Mandatory regression tests in `tests/`:** Cover all four failure classes
  before trusting a code/comment scanner:
  1. Wrapping single-line calls or constructors across lines (around `(`, `)`,
     `,`) to attach per-parameter comments.
  2. Interpolated strings containing nested quotes and `//` URLs
     (`"${f("https://...")}"`).
  3. Language-specific raw strings (`"""`, `$$"..."`, `r#""#`, `br#""#`,
     `cr#""#`, C++ `R"d(...)d"`) and char escapes (`'\\'`, `'\''`, `'\u0027'`).
     Also a quote that is not a literal at all: the C++ digit separator in
     `1'000`.
  4. Exit codes and agent instructions when a target file is untracked (`NEW`)
     or an unsupported language (`SKIP`).
  5. Line breaks the language treats as meaningful (Kotlin statement ends
     outside `()`/`[]`; the end of a C++ preprocessor directive), and comment
     syntaxes that collide with operators (Lua `--` vs `//` floor division; `]]`
     inside a Lua long comment).
  6. A comment that swallows code: a C++ `//` comment whose line ends in a
     backslash runs on to the next line.
  7. A character whose meaning depends on what came before it: in JavaScript
     and TypeScript a `/` starts a regular expression after an operator and
     divides after a value, and a regular expression may hold `//`, quotes and
     braces.
  8. Literals that hold code: a JavaScript template literal's `${...}` is code
     inside text, and may hold further templates.
- **A lexer that masks text must be tested through what the masking protects.**
  A scanner that only matches at line starts never sees a declaration inside a
  one-line string, so a test of that proves nothing; a brace inside the string
  does change the block depth. *(Two mutants of `check_js_docs.py` survived
  until its tests used braces.)*
- **`tests/mutation_audit.py` lists the test modules it runs.** A new test
  module must be added to `MODULES`; a hygiene test compares the list with the
  files. *(`test_check_js_docs` was missing, and nine mutants survived that its
  tests catch.)*
- **A gate that needs a tool this repo cannot install is tested with a
  stand-in:** a small program on the test's `PATH` that plays the tool, plus one
  test that runs the real tool where it exists. Say in the README that the real
  tool was not run here. *(Doxygen could not be installed in the session that
  wrote the C++ gate.)*
- **A gate that runs other tools keeps their settings to itself.**
  `check_bug_patterns.py` writes each linter's settings to a temporary folder
  and names the file on the command line. Do not ship a config under a name the
  tool discovers (`ruff.toml`, `biome.json`, `.clang-tidy`): it would change
  what the project's own runs of that tool report, and the installer would
  have to merge it. Test such a gate twice: with stand-in programs for what it
  tells each tool and how statuses combine, and with each real tool on a sample
  that has a bug and a sample that has style faults only.
- **Isolating a tool's settings also cuts off inputs its result depends on.**
  List what the tool reads from the project besides rule choices, and carry
  each one over on purpose. *(ruff run with our settings file no longer saw
  `requires-python`, assumed an older Python, and reported a class named in
  its own annotations as undefined; issue 3.)*
- **A settings key is true for a range of versions.** Before adopting a newer
  key, find the version that introduced it and keep the older form for
  versions below it. *(Biome's `preset` exists from 2.5.0; the report that
  proposed it had tested 2.6.10 only.)*
- **A gate named in a guide must be named in the AGENTS.md rule as well,** in
  the managed block, where a project cannot add it durably.
- **Run a linter's sample through the tool before trusting it as a test.** A
  rule moves between tools: comparing with `f64::NAN` was a clippy error and is
  now a compiler warning, so a sample built on it passed the gate.
- **`comment_load.py` is advisory:** it counts the sentence rules of
  `COMMENTING.md` §10 and never blocks. When a rule in §10 changes, change the
  matching check and its test in `tests/test_comment_load.py`.
- **Adding a language or a harness:** follow the tables in `README.md`,
  "Extending to a new language or harness", row by row. If you find a place they
  do not list, add the row. *(Prevents the how-to and the code drifting apart.)*

## 5. Evolving this file

- **Graduate to code first:** If a new miss can be checked mechanically in
  Python, add an assertion to `tests/test_repo_hygiene.py` instead of
  lengthening this file.
- **Format for new bullets:** Place under the matching trigger heading as
  `- **Short name:** concrete check to perform. *(One-line failure mode it prevents.)*`
  Keep total length under ~100 lines so smaller models read every line.
- **A decision made for a reason the code does not show, or a result that
  surprised you:** add it to `docs/DECISIONS.md`, as a decision in section 1 or
  as the next numbered evidence entry in section 3. Move an open thread out of
  section 4 when it is settled.
