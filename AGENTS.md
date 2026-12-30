# Repository Rules (`dexiotites`)

This repository holds reusable instructions (`instructions/`) and agent skills
(`skills/`).

## Reader

Documents in this repository are read by its maintainer and by engineers who
install dexiotites in their own projects. They know software engineering, git
and the command line well. They have not seen the session that wrote a text,
and they may not know the names of this repository's files, tests, skills or
decision-log entries. Many read on a phone.

## Mandatory Pre-Flight & Verification Gate

- **Before editing `skills/`, `instructions/`, or `README.md`:** read
  **`MAINTENANCE.md`** and apply every check in the section(s) matching what you
  are changing.
- **Before finishing any edit in this repo:** run
  `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v` and fix
  any failure.
- **When you uncover a new class of miss:** encode it in
  `tests/test_repo_hygiene.py` if checkable in Python, or add a concise trigger
  bullet to `MAINTENANCE.md` (§5).

## Source-of-Truth & Editing Rules

1. **`instructions/`, `install.py`, `tests/`, and `MAINTENANCE.md` are mastered
   in this git repository.** Edit them directly here. Projects get their copies
   from `install.py`; after changing `instructions/` or `skills/annotate-code/`,
   tell the user which projects to rerun it in.
2. **`skills/` mirrors Claude account skills via
   `skills/sync-skills-repo/SKILL.md`.**
   - If you edit anything under `skills/` in git, commit cleanly and remember
     that the Claude account copy should also be updated (otherwise the next
     `sync-skills-repo` run will pause and ask to merge).
3. **A skill's scripts are files in its `scripts/` folder.**
   - A `SKILL.md` names its scripts and tells the agent to run them. It never
     holds a copy of one: text in `SKILL.md` is read into context on every use.
   - Keep the executable bit (`chmod +x`) on `#!` scripts, and do not leave
     `__pycache__` directories inside `skills/`.
   - A skill with a changed script reaches the account as a `.skill` package of
     its whole folder, not as a review card.
4. **`skills/.sync-base.json` is written only by `sync_classify.py --record`.**
   It records the account version each repo copy was last synced from; never
   edit it by hand.

## Engineering Practice (Checks Decide)
Full guide: **`instructions/SOFTWARE-ENGINEERING.md`**. It applies to work in
this repo too. Core rules:
- **Checks decide:** the test gate above runs after your last edit; report its
  result. Never weaken a test to get a pass.
- **Stay inside the task:** change and format only the files the task needs.
- **Portable files:** no home-directory paths, hostnames or secrets in tracked
  files. Gate: `python3 instructions/lint/check_portable_paths.py .` (the test
  suite runs it).
- **Markdown:** prose wraps at 80 columns. Gate:
  `python3 instructions/lint/check_markdown_width.py .` (the test suite runs
  it); add `--fix` to rewrap.

## Code Comments (Purpose-First Documentation)
Full standard with examples: **`instructions/COMMENTING.md`**. Read it before
writing or editing Python/script code in this repo. Core rules:
- **Reader:** an experienced engineer who should not have to read function
  bodies to understand purpose. No explanations of language features; no
  analogies to other languages.
- **Required:** a header on every file; a doc comment on every non-trivial type
  and function (purpose, parameters with units/ranges, return value, plus side
  effects, failure behavior, and calling contract where present/non-obvious).
  Omit `"None"` boilerplate on pure helpers.
- **Never invent rationale:** cite the source, derive it from the code, or write
  `RATIONALE-UNKNOWN: <question>`.
- **Keep comments true:** any code change updates the comments describing it in
  the same edit.
- **Doc linter gate:** `ruff check --select D .` must pass (the test suite runs
  it when ruff is installed).
