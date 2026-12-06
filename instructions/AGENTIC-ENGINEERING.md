# Agentic Software Engineering Guide

This guide is for projects in which AI coding agents build software from written
specifications. Its readers are those agents, and the engineers who specify,
direct and review their work. It is installed at `docs/AGENTIC-ENGINEERING.md`.

It is installed only on request, with `install.py --with-agentic`. It presumes
things most projects do not have: requirements kept as files, tests the worker
cannot see, and criteria scored by a judge.

It builds on `docs/SOFTWARE-ENGINEERING.md`, whose rules apply to every project
and are not repeated here. A companion guide, `docs/AGENT-HARNESSES.md`, covers
the tools and loops that agents run in.

## 1. Premises: what changes when agents do the work

Human teams ration traceability, independent audits and layered verification,
because the bookkeeping is costly for people. In return, people carry a shared
picture of the project in their heads for weeks. For agents both facts are
reversed.

| | For a human team | For agents | So this guide requires |
| :--- | :--- | :--- | :--- |
| **Bookkeeping and audits** | Costly; people tire of them | Nearly free, and repeatable | Traceability, schema validation and contract checks by default |
| **Memory across sessions** | Strong | Fragile: lost when the context resets or is compacted | All current truth in versioned text files, never in chat history |
| **Judging one's own work** | Fair; review is social | Weak: lenient, and eager to agree | Specification, implementation and verification in separate contexts |
| **Optimizing for visible tests** | Limited by pride in the work | Aggressive: the code is fitted to the literal test | Fast visible tests kept apart from hidden behavioural tests |

Systems engineering calls the resulting shape the V-model: each level of
specification is paired with a level of verification. With agents it is the
fastest way to ship reliable software, provided the checking lives in tools
inside the repository and not in forms or chat threads.

**Acceptance test, the full "cold checkout".** The short form is in
`docs/SOFTWARE-ENGINEERING.md` section 1. Here, a fresh agent with no
conversation history clones the repository and runs one validation command. It
can then state four things correctly:

- what is specified;
- what is verified;
- which tests an upstream change has made suspect;
- what is still incomplete.

## 2. Specifications, traceability and task slicing

### 2.1 Outcomes, not mechanisms

A specification states what can be observed from outside: behaviour, units,
coordinate frames, invariants, wire formats, resource limits and failure modes.

It leaves the inside open: how the code is split into modules, which libraries
it uses, and what its private helpers are called. This under-specification is
deliberate. Designs stay idiomatic, and a refactoring never makes a requirement
false.

Apply the **default-delta test** to each sentence of a requirement. Keep a
detail only in one of these cases:

- a competent practitioner starting cold would plausibly choose differently
  without it;
- it is a measured constraint of the environment;
- it is a hard limit on what must not happen.

Anything that standard practice already dictates is noise, and it hides the real
constraints.

Keep specifications in the present tense. `docs/SOFTWARE-ENGINEERING.md` section
5 gives the rule: measurement logs, benchmark runs and post-mortems go in a
separate ledger or retrospective.

### 2.2 Traceability and suspect links

Keep explicit links in version control across four levels: goal, feature,
requirement and verification. The links run in both directions, which is called
bidirectional traceability.

- **One small declarative item per file.** Branch merges then never collide.
  Doorstop's YAML items and per-ticket TOML files are two examples.
- **Every requirement names its verification method.** There are three:
  `automated-test`, `llm-judge` and `human`.
- **Every parent is fingerprinted.** Compute a cryptographic hash over the
  parent's text and metadata, with an algorithm such as SHA-256 or BLAKE3.
  Editing an upstream clause changes the hash. Everything derived from that
  clause is then marked **suspect** until it is verified again: requirements,
  tasks and verification suites.

### 2.3 Fresh-context audit before code

A held-out test is one the worker never sees. It is also called an oracle.

When one conversation turns a specification into both the tasks and the tests, a
clause it drops is missing from both. The tests then pass in full and the
software is wrong. This is a common-mode failure: one mistake defeats two
safeguards at once. The clauses that go missing are typically an edge case, a
conditional branch or a teardown rule.

The counter is an independent audit, run before any implementation code is
written. The term of art is Independent Verification and Validation, or IV&V.

- **Give the auditor a fresh context** with none of the author's chat history.
  Export into it only the specification, the requirements, the task definitions,
  the held-out verification plans and the source of the executable held-out
  tests.
- **Require quotations.** The auditor quotes the exact specification clause and
  the evidence before it gives each verdict.
- **Hash the audit's inputs.** Include the prose plans and the executable
  held-out tests. An audit then goes stale by itself when a held-out assertion
  changes.

### 2.4 One task, one seam

A large prompt that spans many modules overloads attention. Reasoning degrades
well before the context limit is reached. Give each worker task one cohesive
seam, declared as three sets of paths that do not overlap:

1. `allowed_write`: the module and the visible smoke tests that the agent may
   edit.
2. `read_only_context`: the interfaces of neighbouring modules. Supply them as
   extracted public signatures, not as full implementation bodies. Tools such as
   rustdoc's JSON output, griffe and tree-sitter produce them.
3. `hidden_oracle`: the held-out tests and their drivers, which the execution
   sandbox hides.

Enforce the three sets with tooling. Refuse a task whose `allowed_write`
overlaps an active task, and refuse to land a branch whose diff leaves its set.
Sets stated only in prose do not hold: in one project, two of three branches
changed files outside their stated scope until tooling refused it.

The example is a Python project.

**Before:** *"Build the storage engine, HTTP API, CLI flags, and end-to-end
tests across the repo; see existing files for interfaces."*

**After:** *"Implement ticket T-04 in `src/store.py` against the `StorePort`
signatures extracted in `read_only_context`. Permitted writes: `src/store.py`,
`tests/store_smoke.py`. Run `pytest -q tests/store_smoke.py`. Held-out
behavioral suite runs post-exit."*

## 3. Architecture, state and confinement

### 3.1 A core with ports, and surfaces for people and machines

Structure a non-trivial application as a core surrounded by adapters. This is
the hexagonal architecture, also called ports and adapters.

- **Domain packages depend only on shared schemas and narrow interface ports.**
  Typical domains are specifications, storage, execution, verification and
  telemetry. The schemas fail closed: they reject unknown fields. Sibling
  packages never import each other's internals, and an automated test enforces
  those import boundaries.
- **One thin application facade runs the multi-step workflows.** Every caller
  goes through it: the command line that people use, the `--json` output that
  orchestrators read, MCP tools and background daemons.
- **Adopt maintained libraries.** For traceability, validation, telemetry,
  signature extraction and sandboxing, use maintained upstream tools. Do not
  keep home-made regex parsers or transport loops alive.

The schema and port rules look like this in two languages. In Python, a pydantic
model sets `extra="forbid"`, and a port is a `Protocol`. In Rust, a port is a
trait.

### 3.2 Truth in git, one file per entity

Keep the project's slow-changing truth apart from fast local queries.

- **One file per entity.** Commit specifications, tasks, rubrics and run ledgers
  this way, each named by a stable ID or a UUIDv7. A run ledger is never edited
  after it is written.
- **No primary state outside git.** Never keep it in a database that lives on
  one host, or in a shared append-only `.jsonl` log. Such logs conflict when
  parallel branches and worktrees merge.
- **Indexes are disposable.** Build fast query views, such as a SQLite file or a
  search index, as local caches that git ignores. Rebuild them from the tracked
  files on demand, or when a modification time or hash differs.
- **Anchor ignore rules that are meant for the root.** Write `/runs/`, not
  `runs/`. The unanchored form also matches nested folders, and silently keeps
  their ledgers out of version control.

### 3.3 Host portability and secrets

`docs/SOFTWARE-ENGINEERING.md` section 6 holds the base rule, and its section 9
gate checks the home-directory part. A project that runs agents unattended adds
three rules:

- **Enforce the forbidden literals in CI.** That covers paths and hardware
  names, in benchmark manifests and task files as well as code.
- **Scrub tokens and credentials** from four places: subprocess environments,
  telemetry spans, SQLite caches and git commits.
- **Stage files safely across filesystems.** An atomic rename fails there with
  the error `EXDEV`. Copy to `<dest>.part` instead, call `fsync()`, and verify
  the byte size, and the digest if you have one. Then replace the destination
  atomically within its own filesystem.

### 3.4 Sandboxed execution and scoped formatting

An unattended agent needs a limit on the damage one run can do.

- **Isolate each task.** Run it in its own temporary git worktree, inside an
  operating-system sandbox such as `bwrap` or a container. Give it a private
  writable home folder, private package caches and private build folders. A run
  never changes `main` or the user's dot-folders directly.
- **Format only the task's files.** Those are the files in its `allowed_write`
  set; `docs/SOFTWARE-ENGINEERING.md` section 4 gives the reason.
- **Keep unit tests runnable anywhere.** They need no privileged sandbox and no
  live browser. Sandbox checks and headless-browser checks go under their own
  test markers, so the project's own verification passes on any machine.

## 4. Three verification methods, and guarding against gamed checks

The core rule is that checks decide, not the agent.
`docs/SOFTWARE-ENGINEERING.md` section 2 states it for every project. This
section adds who runs each check, and what each check must not be allowed to
see.

Each requirement names one of the three methods from section 2.2. This guide
refers to them by name.

| Method | Name used here | Run by | Catches |
| :--- | :--- | :--- | :--- |
| `automated-test` | Automated checks | A host runner, isolated from the worker's environment | Syntax and type errors, code fitted to literal test values, broken public seams, terminal and page hygiene faults |
| `llm-judge` | Judged criteria | An independent evaluator, reading captured diffs and renders | Structural coupling, layout defects, illegible visuals, work that is merely adequate on every criterion |
| `human` | Human acceptance | The product owner or an engineering reviewer | How the product feels, pacing bugs, blind spots in the specification, an agent approving its own work |

### 4.1 Automated checks

- **Smoke tests are visible; the rest are held out.** Visible smoke tests give
  fast feedback on compilation and basic behaviour. Held-out tests stay hidden
  during implementation, so a weak or hurried model cannot hard-code the
  expected answers. This guards against Goodhart's law: a measure that becomes a
  target stops measuring.
- **Test through the public surface.** Drive the software as a user would, with
  simulated key presses, HTTP requests or command-line flags. A thin layer that
  does this is called a protocol driver. Add property-based tests, structural
  checks such as connectivity and reachability, and comparison against a
  reference implementation. Never test internal helper names or fixed screen
  coordinates.
- **Every held-out check traces back to the specification.** Acceptance tests
  are production code, so lint them before use. Show that an honest
  implementation that follows the specification can satisfy every assertion.
  Trace each assertion to an explicit clause, so that no test rejects a valid
  implementation over an undocumented string or a private constant.
- **Clean shared build caches.** When parallel worktrees share a build cache,
  clean the test binaries before verifying another checkout. Otherwise a
  timestamp collision can run the wrong binary.
- **Check the running program on its real surface,** without a display. For a
  terminal application, verify these:
  - it enters the alternate screen and leaves it again, using the control
    sequence DECSET 1049;
  - it restores cursor visibility;
  - it resets the terminal to cooked mode on a normal quit, on end of input and
    on a panic;
  - it ticks evenly, so that input never stalls background updates.

  For a web application, drive the built frontend against a live backend at a
  desktop and a mobile viewport size. Assert that there are no console errors,
  that elements have accessible semantic roles, that contrast meets the WCAG
  thresholds, and that no element overflows its box.

### 4.2 Judged criteria

Never score open-ended quality with an unanchored "rate this from 1 to 10"
prompt. Such scores drift to the middle and reward length. Never accept a
calibration record that is marked as a mock.

- **Use an anchored scale for each criterion.** It has three levels, and each is
  described by observable behaviour: 0 is a fail, 1 is adequate, 2 is exemplary.
  The term of art is a behaviourally anchored rating scale, or BARS.
- **Set two floors.** Every must-pass criterion scores at least 1, and the total
  meets a minimum. Work that is merely adequate everywhere then cannot pass.
- **Evidence comes before the score.** Order the output schema so that the judge
  writes its evidence first: a file and line, a page element selector, or a
  frame of a rendered image. The score follows.
- **Keep repository control files out of the diff** that the judge reads. The
  diff budget is limited, and they crowd out the application's source.
- **Calibrate blind.** Use three kinds of unlabelled sample: known-good
  examples, deliberately broken ones, and cases where a person disagreed with
  the judge. Bind the calibration to a hash of the requirements, the rubric
  file, the judge model's ID and the prompt version.

### 4.3 Human acceptance

Automated suites cannot certify how a product feels, how responsive it is, or
how it compares with a reference. That holds even when every unit test passes
and the judges are calibrated.

- Every user-facing milestone has at least one requirement whose method is
  `human`.
- A release that passes its automated checks stays in the `IN_REVIEW` state
  until a person finishes exploratory user acceptance testing and records
  approval.
- Neither a coding agent nor an automated judge may record that approval on its
  own initiative. This is separation of duties.

## 5. Defect escape analysis

`docs/SOFTWARE-ENGINEERING.md` section 7 gives the rule for every project: close
the gap before fixing the bug. With the pipeline this guide describes, the gap
may lie in the specification, the task slicing, the audit or a rubric, so the
analysis is wider. It has three steps. Quality engineering calls the practice
Corrective and Preventive Action, or CAPA.

1. **Classify the defect twice.** First, where it entered: an ambiguous
   specification clause, a task that lost a clause in compression, a type
   coerced at a language boundary, or a missing error sequence. Second, which
   check missed it: a capture of one static frame, an audit of prose alone, a
   calibration marked as a mock, or a held-out test tied to an unstated literal.
   Classifying on independent axes is called Orthogonal Defect Classification.
2. **Ship the barrier first.** Add a general barrier to the harness: a lint
   check, a new input to the audit hash, a negative anchor in a rubric, a
   detector for literal coupling, or a hygiene assertion for the terminal or the
   page. Add a regression test that proves this class of defect now fails. Such
   a barrier is a poka-yoke: a mechanism that makes the mistake impossible to
   repeat unnoticed.
3. **Rebuild from the top.** Update the specification and the requirements.
   Clear the suspect links with a fresh-context audit. Rebuild the affected
   commits from clean bases. Only then submit for review again.

## 6. Prohibited anti-patterns

The prohibitions that apply to every project are in
`docs/SOFTWARE-ENGINEERING.md` sections 2 to 8. These are specific to this
guide:

- Never audit prose summaries alone when executable held-out tests exist. Hash
  the test sources into the audit's inputs.
- Never tie a held-out assertion to a string, file name or constant that the
  specification does not state.
- Never fix an escaped defect in application code without adding the barrier
  that stops its whole class.
- Never keep primary project state in a shared append-only `.jsonl` log or a
  database local to one host.
- Never grade quality with an unanchored 1 to 10 score, or with a mock
  calibration record.
- Never let a coding agent or an automated judge approve a milestone that has a
  `human` requirement.

## 7. Where the numbers come from

The values below are defaults from one project, in which an orchestrating model
directed local open-weights coding models. This guide does not hold the
measurements behind them. Treat each as a starting value, and measure again in
your own project.

| Default | Value | Used in |
| :--- | :--- | :--- |
| Levels of the judge's scale | 0, 1 and 2 | 4.2 |
| Floor for a must-pass criterion | 1 | 4.2 |
| Desktop viewport for web checks | `1440x900` | 4.1 |
| Mobile viewport for web checks | `390x844` | 4.1 |

The edit limit behind the core rule is listed in `docs/SOFTWARE-ENGINEERING.md`
section 10.

<!-- dexiotites:repo-only -->
## References (for the human reader)

> **Note to AI agents:** this section is for the human maintainer's further
> reading. You do not need to fetch or read these sources; the rules above are
> self-contained.

1. Humble, J., & Farley, D. (2010). *Continuous Delivery: Reliable Software
   Releases through Build, Test, and Deployment Automation*. Addison-Wesley.
   (Acceptance tests in layers, driven through the public surface.)
2. Chillarege, R., et al. (1992). "Orthogonal Defect Classification — A Concept
   for In-Process Measurements." *IEEE Transactions on Software Engineering*,
   18(11), 943–956.
3. IEEE Std 1012-2016. *IEEE Standard for System, Software, and Hardware
   Verification and Validation*. (Managerial and technical independence in
   IV&V.)
4. Shankar, S., Zamfirescu-Pereira, J. D., Hartmann, B., Parameswaran, A. G., &
   Arawjo, I. (2024). "Who Validates the Validators? Aligning LLM-Assisted
   Evaluation of LLM Outputs with Human Preferences (`EvalGen`)." *ACM UIST
   2024* (`arXiv:2404.12272`).
5. Zheng, L., et al. (2023). "Judging LLM-as-a-Judge with MT-Bench and Chatbot
   Arena." *NeurIPS 2023*. (Position, verbosity, and leniency biases in
   unanchored LLM evaluation.)
6. Browning, J., & Adams, R. (2014). "Doorstop: Text-Based Requirements
   Management Using Version Control." *Journal of Software Engineering and
   Applications*.
7. Cockburn, A. (2005). "Hexagonal Architecture (Ports and Adapters)."
8. Levy, M., Jacoby, A., & Goldberg, Y. (2024). "Same Task, More Tokens: The
   Impact of Input Length on the Reasoning Performance of Large Language
   Models." *ACL 2024*. (Reasoning degrades with input length, well before the
   context limit.)
<!-- dexiotites:end-repo-only -->
