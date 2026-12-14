## Engineering Practice (Checks Decide)
Full guide with reasons and examples: **`docs/SOFTWARE-ENGINEERING.md`**. Read
it before changing code, tests or specs. Core rules:
- **Checks decide:** run the project's tests, build and linters after your last
  edit, and report the commands and their results. Check during a long change,
  not only at the end. State a fact about code, git or a command's result only
  after reading it from the source in this session. When the checks pass and the
  task is met, stop: no refactoring that nobody asked for. If no check covers
  your change, say it is unverified. Do not simulate behaviour this environment
  cannot exercise: after two failures with the same environmental cause, stop,
  report it as unverified and give the person the steps to check it
  (`docs/SOFTWARE-ENGINEERING.md` §2).
- **Fix the cause:** never weaken an assertion, skip or delete a test, raise a
  timeout or add a retry to get a pass. Tests assert behaviour the spec or
  public interface states, not private names or unpromised strings (§3).
- **Stay inside the task:** change and format only the files the task needs.
  Never run a formatter over the whole project. Report other problems instead of
  fixing them (§4).
- **Truth lives in files:** a decision or fact that a later session needs goes
  in a tracked file, not only in the chat. Specs describe the present; history
  goes in a separate log (§5). Before writing a document a person will read,
  read `docs/WRITING.md`.
- **Portable files:** no home-directory paths, hostnames, hardware names or
  secrets in tracked files. Machine-specific settings go in a git-ignored local
  config with a checked-in example (§6).
- **Escaped defects:** when a bug got past the checks, first add the check that
  catches that kind of bug and see it fail, then fix the bug. The
  `fix-escaped-defect` skill has the steps (§7).
- **Human acceptance:** never record a person's approval yourself. Report the
  work as ready for review (§8).
- **Gate:** before finishing, run `python3 scripts/check_portable_paths.py .`
  and `python3 scripts/check_markdown_width.py .`, and fix every finding.
  Markdown prose wraps at 80 columns; the second command takes `--fix` (§9,
  §11).
<!-- dexiotites:with bug-lints -->
  Also run `python3 scripts/check_bug_patterns.py .` and fix every finding.
  Its exit status 2 means a linter is missing, which is not a pass (§9).
<!-- dexiotites:end-with -->
