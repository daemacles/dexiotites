---
name: dex-new-issue
description: Report a fault in a file that dexiotites installed, or request a feature or a change, as an issue on the dexiotites repository - what was observed, on which installed commit, and what was expected - after showing the user the text. Use when an installed guide, check script, skill or the marked block in AGENTS.md gives wrong output, contradicts another rule or blocks the work; when the user asks to report something to dexiotites, file an issue or request a feature there; or when a findings report is ready to send upstream. Use it in place of editing an installed file. Not for a bug in the project's own code (fix-escaped-defect) or for writing up the lessons of a span of work (dex-baseline-findings).
---

# dex-new-issue

The dexiotites installer owns some of this project's files: the guides in
`docs/`, the check scripts in `scripts/`, the skills, and the marked blocks in
`AGENTS.md` and the README. The same files serve other projects, so a change
to one is decided in the dexiotites repository, by a maintainer who knows
nothing about this project. An issue is how this project tells that
maintainer something. It must stand without this session: the reader can ask
no questions.

Requirement IDs (PROC-n, PRIV-n, BODY-n) let an issue be checked against this
skill. "Must", "must not", "should" and "may" are used in their RFC 2119
senses. When requirements conflict, decide in this order: how to work (PROC) >
what stays private (PRIV) > content of the issue (BODY).

## What an issue is for

| Kind | Example |
|---|---|
| Fault | An installed script gives wrong output or stops with an error. Two installed rules contradict. A gate fails because of an installed file. |
| Request | A feature, an option, a language or a skill that is missing. A rule that the work showed is needed. |
| Findings | A findings report is written and ready to send (`dex-baseline-findings` writes it). |

Not an issue for dexiotites: a bug in the project's own code, a question that
the user can answer, or lessons that have not yet been written up as a
findings report.

## Procedure

1. **Confirm the file is dexiotites'.** It is if its path is in the `files`
   table of `.dexiotites.json`, or the text is inside a `dexiotites:begin` and
   `dexiotites:end` pair of markers. Otherwise the file is the project's own,
   and this skill does not apply.
2. **See it again.** For a fault, run the command once more and keep its exact
   output. For a request, write down what the work was doing when the lack was
   felt, and what was done in its place.
3. **Look for an existing issue:**
   `gh issue list -R daemacles/dexiotites --state all --search "<two or three words>"`.
   If one covers the matter, show it to the user and offer a comment on it in
   place of a new issue. If the command is refused or `gh` is missing, skip
   this step and say that it was skipped.
4. **Write the issue** to a file outside the repository, to BODY-1 to BODY-5.
5. **Read it for private things** (PRIV-1 to PRIV-4) and remove them.
6. **Show the user** the title and the whole text, then **stop and wait for
   the user's reply** (PROC-2).
7. **File it** with the first command under "Commands", or the second where
   the first is refused. Give the user the address of the new issue.
8. **Carry on without patching** (PROC-3). In your report to the user, say
   which check or rule is affected until the fault is fixed.

## Requirements

### How to work (PROC)

- PROC-1: One issue holds one fault or one request. Two unrelated matters are
  two issues.
- PROC-2: You MUST show the user the issue and wait for agreement before
  filing, because the repository is public. The one exception is a project
  whose own rules in `AGENTS.md`, outside the dexiotites block, say that
  reports may be filed without asking.
- PROC-3: You MUST NOT edit an installed file to work around a fault, and MUST
  NOT silence a gate that fails because of one. The next install would replace
  the edit, and the fault would stay hidden from other projects.
- PROC-4: Report what you saw, not a patch. The maintainer decides what
  changes and where, because the same files serve other projects. A suggestion
  is welcome, in its own section (BODY-5).
- PROC-5: If `gh` is missing or not signed in, give the user the issue's text
  and say plainly that it was not filed.
- PROC-6: End by saying which of two things happened: the issue was filed, with
  its address, or it was not filed, with the reason.

### What stays private (PRIV)

- PRIV-1: No home-directory paths, hostnames, credentials or hardware product
  names. `docs/SOFTWARE-ENGINEERING.md` section 6 forbids them in tracked
  files, and an issue is more public than those.
- PRIV-2: No text from the project's own files. Quote only dexiotites' files
  and the output of dexiotites' scripts.
- PRIV-3: Output that shows one of the project's paths has the path replaced
  by a placeholder such as `<project>/src/<file>`, unless the user says the
  names may be shown.
- PRIV-4: An issue for a findings report carries the report's summary and its
  findings. It links to the report file only when the project's repository is
  public. A findings report names the project's tools and files, so if the
  user does not want them public, do not file: the user gives the report to a
  session working in the dexiotites repository.

### Content of the issue (BODY)

The repository's issue template has these fields; fill each one.

- BODY-1, **Title:** one line that names the installed file and the symptom,
  such as "check_markdown_width.py: --fix rewraps a file that is not
  Markdown". A request starts with "Request:".
- BODY-2, **Installed commit, File, Reported by:** the `commit` value from
  `.dexiotites.json`; the installed file's path; the agent, its model if
  known, and the harness it ran in.
- BODY-3, **What was observed:** what happened, with the exact command and its
  exact output, and how often. Once is a fair answer and is stated as once.
  For a request: the situation in which the lack was felt.
- BODY-4, **What was expected:** what should have happened, and why. If a rule
  or a test of the project depends on it, name the rule, without quoting the
  project's files (PRIV-2). For a request: what would have served.
- BODY-5, **Suggestion (optional):** a possible change, kept apart from the
  observation.

## Commands

```text
gh issue create -R daemacles/dexiotites --title "<one line>" --body-file <file>
```

Where that command is refused, as in some cloud sessions:

```text
gh api repos/daemacles/dexiotites/issues -f title="<one line>" -F body=@<file>
```

A comment on an existing issue, number N:

```text
gh api repos/daemacles/dexiotites/issues/N/comments -F body=@<file>
```

## Checklist before filing

- [ ] The file is one that dexiotites installed (step 1).
- [ ] The command and its output were read from this session, not recalled
      (step 2).
- [ ] The installed commit is given (BODY-2).
- [ ] Observation and suggestion are in separate sections (PROC-4, BODY-5).
- [ ] No private path, hostname, credential, hardware name or project text
      (PRIV-1 to PRIV-3).
- [ ] The user saw the text and agreed (PROC-2).
- [ ] No installed file was edited and no gate was silenced (PROC-3).
