---
name: dex-distill-learnings
description: Distill transferable, project- and model-agnostic practices, failure modes, patterns, terms of art, and references from the current project into a shared evergreen LEARNINGS.md, updated in place and written by the rules of the project's docs/WRITING.md guide. Use when asked to extract general cross-project LLM or engineering learnings, update a global LEARNINGS.md file, or integrate new lessons without append-only history. Not for a chronological project retrospective (write-retrospective), a findings report for the dexiotites maintainer (dex-baseline-findings), or a functional specification (distill-spec).
---

# dex-distill-learnings

This skill creates or updates a shared, project- and model-agnostic
`LEARNINGS.md` in a required destination directory `<dest_dir>`. Unlike a
chronological retrospective, `LEARNINGS.md` is a curated living field guide:
new insights integrate **in-place** into existing sections rather than appending
dated entries.

Several independent projects feed one `LEARNINGS.md`. A companion file beside
it, `LEARNINGS-SOURCES.md`, is the ledger: it records what each project has
already contributed and which projects stand behind each item. The guide itself
never names a project; the ledger does.

Requirement IDs (`PROC-n`, `LEDGER-n`, `SCOPE-n`, `MERGE-n`, `VOICE-n`,
`CHECK-n`) let any update be checked against this skill. When requirements
conflict, follow this order: workflow control (`PROC`) > the ledger (`LEDGER`)
> generalization scope (`SCOPE`) > in-place integration (`MERGE`) > prose
quality (`VOICE`) > verification (`CHECK`).

## Arguments and destination

- **Required parameter (`<dest_dir>`):** The directory holding (or to hold)
  `LEARNINGS.md`. If the user passes a full path ending in `LEARNINGS.md`,
  treat its parent directory as `<dest_dir>`.
- **Optional directives:** The user may instruct you not to wait for plan
  approval (for example, `"no plan"` or `"apply directly"`), name specific
  source files to read, or request new top-level sections.
- **Upward-only discovery when `<dest_dir>` is omitted:** Inspect the current
  working directory and each ancestor directory straight up to the filesystem
  root (`cwd`, parent, grandparent, ..., root). In each one, check for exactly
  three files: `LEARNINGS.md`, `dexiotites.git/docs/LEARNINGS.md` and
  `dexiotites/docs/LEARNINGS.md`. The last two find a guide kept in a clone of
  the dexiotites repository that sits beside the project or above it. **Never**
  descend into any other child or sibling directory. If `LEARNINGS.md` files
  are found along that upward chain, suggest them, nearest first; otherwise say
  none was found. Ask the user to confirm or name `<dest_dir>`, then **stop and
  wait for the user's reply** before reading further or writing.

## When to write

- `PROC-1`: Run only when the user asks to distill learnings or create or update
  a shared `LEARNINGS.md`.
- `PROC-2`: Require `<dest_dir>` before writing. When omitted, use upward-only
  discovery solely to suggest candidates, then stop and wait for confirmation.
- `PROC-3`: By default, present a proposed outline (new file) or
  in-place merge plan (existing file) — listing additions, merges, tightening,
  applicability scoping, and explicit justification for any new section or
  restructuring — then **stop and wait for the user's reply**. Skip this pause
  only when the user explicitly instructed not to wait for approval. The pause
  in `LEDGER-8` is never skipped.
- `PROC-4`: Keep the current project repository unmodified unless the user asks.
  If `<dest_dir>` sits inside a git repository, commit only if the user asks,
  and then commit `LEARNINGS.md` and `LEARNINGS-SOURCES.md` together. If git
  ignores the ledger, commit the guide alone (`LEDGER-10`).
- `PROC-5`: If `<dest_dir>` sits inside a git repository and either file has
  uncommitted changes, another update may be unfinished. Say so, then **stop
  and wait for the user's reply**.

## Procedure

1. **Resolve destination and tools.** Confirm `<dest_dir>` (or suggest via
   upward-only search and stop). Check whether `<dest_dir>/LEARNINGS.md` and its
   ledger `<dest_dir>/LEARNINGS-SOURCES.md` already exist, and apply `PROC-5`.
   Check whether `docs/WRITING.md` and `./scripts/check_*.py` exist in the
   current workspace. Settle this project's name for the ledger (`LEDGER-2`).
2. **Read target, ledger, and project sources.** Read all of existing
   `<dest_dir>/LEARNINGS.md` and `<dest_dir>/LEARNINGS-SOURCES.md` (if present)
   and read `docs/WRITING.md` (if present). Find this project's row in the
   ledger, and read each source only from where the row says the last run
   stopped (`LEDGER-3`). Read the
   current project's durable synthesis documents from disk —
   for example `docs/RETROSPECTIVE.md`, `docs/BACKGROUND.md`,
   `docs/BASELINE-FINDINGS.md`, `docs/DECISIONS.md`, or user-named files —
   never relying on compacted chat memory alone.
3. **Extract, filter, and generalize (`SCOPE-n`).** Pull out transferable
   engineering practices, failure modes, helping/hindering patterns, distilled
   principles, terms of art, and enduring references. Strip all project names,
   model/vendor names, bake-off tables, dates/timelines, git commits, file
   paths, code snippets, and stack-only jargon.
4. **Plan in-place integration (`MERGE-n`).** Fit new lessons into existing
   sections, merge overlapping bullets, generalize existing prose, add table
   rows or glossary entries cleanly, and tighten stale wording. Add new sections
   or propose document-level restructuring only when requested by the user or
   when cogency breaks, and write out the justification explicitly. For every
   existing item the plan touches, look up in the ledger which projects stand
   behind it, and apply `LEDGER-4` to `LEDGER-6`. With no ledger, apply
   `LEDGER-8` instead.
5. **Propose and pause (unless waived by `PROC-3`).** Present the merge plan
   or outline — highlighting applicability levels, what gets stripped, any
   justification for new sections or restructuring, and every item of another
   project that the plan changes (`LEDGER-4`) — then **stop and wait for the
   user's reply**.
6. **Write `<dest_dir>/LEARNINGS.md`, following `docs/WRITING.md` (`VOICE-n`).**
   Edit or create `<dest_dir>/LEARNINGS.md` cleanly using short active
   sentences, zero parenthetical asides in prose, plain words before terms of
   art, `<= 80`-column wrapping, and stable principle IDs.
7. **Update the ledger (`LEDGER-7`), then verify and report (`CHECK-n`).** Run
   all checks on `<dest_dir>/LEARNINGS.md`, scan it for leaked
   project/model/code strings, confirm the current workspace repository was
   untouched, and report to the user (`CHECK-4`).

## Requirements

### The ledger (`LEDGER`)

`<dest_dir>/LEARNINGS-SOURCES.md` has a revision line and two tables:

```markdown
# Sources of LEARNINGS.md

Revision 7, 2026-12-11.

## Projects

| Project | Last run | Contributed through |
|---|---|---|
| orbit-planner | 2026-12-11 | `docs/RETROSPECTIVE.md` Parts 1-3; `docs/DECISIONS.md` to E12 |
| tide-logger | 2026-11-30 | `docs/RETROSPECTIVE.md` Part 1 |

## Items

| Item | Added by | Also supported by | Disputed by |
|---|---|---|---|
| L4 | orbit-planner | tide-logger | |
| L9 | tide-logger | | orbit-planner |
```

- `LEDGER-1`: The ledger is the only place a project is named. `SCOPE` and the
  leakage scan (`CHECK-2`) do not apply to it. It MUST NOT hold home-directory
  paths, hostnames or credentials.
- `LEDGER-2`: Name this project the same way on every run: the name of its git
  remote repository, or the name of its root folder if it has no remote. If the
  ledger holds a similar name, ask which is meant, then **stop and wait for the
  user's reply**.
- `LEDGER-3`: Do not distill the same material twice. This project's row says
  how far each source was read on earlier runs; read each source from that
  point on. If a part read earlier has changed since, say so in the plan, and
  distill it again only if the user agrees. A project with no row has
  contributed nothing yet.
- `LEDGER-4`: An item that another project added or supports is not this
  project's to undo. On this project's evidence alone you may extend it, scope
  it to an applicability level, reword it without changing its claim, or merge
  it with an item that says the same. You MUST NOT delete it, retire it,
  reverse it or narrow its claim. List every such item the plan changes, with
  its text before and after.
- `LEDGER-5`: When this project's evidence agrees with an existing item, enter
  this project under "Also supported by". The item's text need not change.
- `LEDGER-6`: When this project's evidence contradicts an item of another
  project, keep the item. Add the condition under which it did not hold, as a
  limit on the item, and enter this project under "Disputed by". Retiring a
  disputed item needs the user's explicit approval for that item.
- `LEDGER-7`: After writing the guide, update the ledger in the same run. Raise
  the revision by one and set its date. Set this project's row to today's date
  and to how far each source has now been read. Add a row for each new item.
  Mark a retired item's row "retired" and keep the row.
- `LEDGER-8`: If the guide exists and the ledger does not, no item is
  protected. `LEDGER-3` to `LEDGER-6` do not apply, and any item may be merged,
  reworded or scoped on this project's evidence. Two things still need the
  user's answer, even when plan approval was waived (`PROC-3`). List every item
  the plan would delete, retire, reverse or narrow, with its text before and
  after. Ask whether to create the ledger. Then **stop and wait for the user's
  reply**.
- `LEDGER-9`: A ledger created for an existing guide starts at revision 1, with
  a row for every item and "unknown" under "Added by". Enter this project only
  for the items this run added or supported. On later runs, treat an item of
  unknown origin as another project's (`LEDGER-4`). If the user declines a
  ledger, write none, and skip `LEDGER-7` and `CHECK-5`. For a new guide, create
  both files without asking.
- `LEDGER-10`: The ledger names projects, so its owner may keep it out of
  version control. If git ignores it, do not force it into a commit.

### Generalization scope (`SCOPE`)

- `SCOPE-1`: Exclude project timelines, dates, model bake-off comparisons,
  commit hashes, repository file paths, and code snippets.
- `SCOPE-2`: Remove project, tool-stack, model, vendor, host, and hardware names
  that only apply to one system.
- `SCOPE-3`: Apply the **counter-anchor test** before promoting any practice:
  verify it still holds on an unlike project lacking the current project's
  custom harness or workflow (**infrastructure precondition**, not regex-only
  name substitution, avoiding **identifier laundering**).
- `SCOPE-4`: Tag or scope sections by **applicability level** (for example:
  every LLM workflow, agents and tool builders, evaluation and local serving) so
  tool-specific advice never impersonates universal rules.
- `SCOPE-5`: Never dogmatize project-measured thresholds into universal laws.
  State qualitative principles unconditionally; label any illustrative number
  explicitly as a starting default.

### In-place integration (`MERGE`)

- `MERGE-1`: Update `<dest_dir>/LEARNINGS.md` **in-place**. Merge overlapping
  items, refine existing paragraphs, and keep tables and the glossary unified.
  Never append chronological parts, changelogs, or per-project headings.
- `MERGE-2`: Keep identifiers (`L1`, `L2`, ...) stable across updates
  (`docs/WRITING.md` section 6). Never renumber existing items; add new
  principles sequentially and mark retired items removed.
- `MERGE-3`: New top-level sections are allowed when the user requests them or
  when new material genuinely does not fit existing sections cogently.
- `MERGE-4`: Document-level restructuring is allowed when incremental merges no
  longer read cleanly from top to bottom.
- `MERGE-5`: Every new section (`MERGE-3`) or restructuring (`MERGE-4`) MUST
  carry an explicit justification in both the proposal and final summary: what
  broke cogency and why in-place edits were insufficient.

### Prose quality (`VOICE`, from `docs/WRITING.md`)

- `VOICE-1`: Organize for linear read-through (`Conclusion first`). Define every
  term of art in plain words before naming it; keep multi-section terms in the
  glossary and cite sources in a `## References` section.
- `VOICE-2`: Aim for `15–20` words per sentence on average and keep every
  sentence at `30` words or fewer (`P1`). Keep paragraphs at `5` sentences or
  fewer (`P4`), and at most `2` backticked spans per sentence (`P2`).
- `VOICE-3`: Use zero bracketed asides `(...)` inside prose or list sentences
  (`P3`); split important points into their own sentences. Eliminate filler
  phrases such as `"in order to"`, `"prior to"`, or `"utilize"` (`P5`). Use
  `must`, `must not`, and `may` for rules, avoiding `should`.
- `VOICE-4`: Wrap prose and list lines at `80` columns. Keep table rows on one
  line with matching cell counts and blank lines before and after every table.

### Verification and reporting (`CHECK`)

- `CHECK-1`: When installed in the current project, run the three single-file
  checks directly on `<dest_dir>/LEARNINGS.md` and read outputs whole:
  - `python3 ./scripts/check_portable_paths.py <dest_dir>/LEARNINGS.md` (must
    exit `0` with `0` findings)
  - `python3 ./scripts/check_markdown_width.py <dest_dir>/LEARNINGS.md` (must
    exit `0` with `0` findings; `--fix` may be used on that single file)
  - `python3 ./scripts/check_prose_load.py <dest_dir>/LEARNINGS.md` (aim for
    `0` `P1–P5` findings and `15–20` average sentence length)
  If those `./scripts/check_*.py` scripts are missing or older directory-only
  versions without single-file support, check width, prose load, and portable
  paths directly and report what ran.
- `CHECK-2`: Run a strict leakage scan on `<dest_dir>/LEARNINGS.md` confirming
  zero occurrences of current project names, model/vendor names, host/hardware
  names, fenced code blocks, commit hashes, milestone dates, and `should`. Fix
  any finding and re-run checks after the final edit.
- `CHECK-3`: Re-read `<dest_dir>/LEARNINGS.md` (or confirm clean line/word
  metrics) and verify `git status` shows no unintended edits in the project.
- `CHECK-4`: Report in whole sentences, few points and each stated in full:
  target path, summary of items added, merged,
  tightened, or retired, justification for any new section or restructuring,
  the ledger's new revision, every item of another project that was changed or
  disputed, and verified check counts.
- `CHECK-5`: Confirm the ledger and the guide agree: every item identifier in
  the guide has one row in the ledger, and every row not marked "retired" names
  an identifier in the guide. When installed, run `check_portable_paths.py` and
  `check_markdown_width.py` on the ledger as well.

## Not in `LEARNINGS.md`

- Dated narratives, project milestones, or `"What happened next"` logs.
- Specific model comparisons, benchmark tables, hardware specs, or commit SHAs.
- File paths, function symbols, code blocks, or stack-specific rules.
- Unsourced numbers presented as universal engineering law.
- Project names, or a record of who contributed what. The ledger holds those.

## Checklist before saving

- [ ] `<dest_dir>` confirmed explicitly (upward-only search only suggested).
- [ ] Existing `<dest_dir>/LEARNINGS.md` read in full and merged in-place.
- [ ] Approval pause honored before writing (unless user waived it).
- [ ] New sections or restructuring include explicit justification.
- [ ] Counter-anchor test and applicability levels applied (`SCOPE-3`,
      `SCOPE-4`).
- [ ] Stable principle IDs preserved (`MERGE-2`).
- [ ] Zero `P1–P5` prose-load findings, `<= 80`-col wrapping, zero `should`.
- [ ] Zero project, model, host, code, commit, or date leakage (`CHECK-2`).
- [ ] Ledger read first; nothing distilled twice (`LEDGER-3`).
- [ ] No item of another project deleted, retired, reversed or narrowed without
      approval (`LEDGER-4`, `LEDGER-6`).
- [ ] Ledger updated and in agreement with the guide (`LEDGER-7`, `CHECK-5`).
- [ ] With no ledger: deletions confirmed, and the user asked whether to create
      one (`LEDGER-8`).
