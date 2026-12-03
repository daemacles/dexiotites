# Agentic Software Engineering Guide

This guide is for AI coding agents and the engineers who specify, direct, and review their work, in projects where agents build software from written specifications. It is installed at `docs/AGENTIC-ENGINEERING.md`, and only on request (`install.py --with-agentic`), because it presumes infrastructure that most projects do not have: requirements kept as files, held-out tests, and judged criteria.

It builds on `docs/SOFTWARE-ENGINEERING.md`, whose rules apply to every project and are not repeated here. The companion `docs/AGENT-HARNESSES.md` covers agent tool interfaces, worker loops, and empirical evaluation.

## 1. Premises: Engineering Beyond Human Clerical Limits

Traditional software processes ration formal traceability, clean-room audits, and multi-tier verification because humans find clerical bookkeeping expensive while naturally retaining shared mental models across weeks. Agentic workflows invert that cost structure cleanly.

| Bottleneck or Strength | Human-Centered Workflow | Agentic Workflow | Engineering Consequence |
| :--- | :--- | :--- | :--- |
| **Clerical bookkeeping & audits** | Expensive; triggers ceremony fatigue | Near zero cost; deterministic | Traceability, schema validation, and contract checks become default |
| **Persistent memory across sessions** | High across team continuity | Fragile; lost on context reset or compaction | Store all present truth in plain-text versioned files, never chat history |
| **Self-evaluation objectivity** | Moderate; peer review is social | Weak; vulnerable to sycophancy and leniency | Separate specification, implementation, and verification into isolated contexts |
| **Visible-test optimization** | Bounded by engineering pride | Aggressive; rewards literal overfitting | Split fast visible smoke tests from masked held-out behavioral oracles |

When verification and traceability live in automated Git-native tooling rather than SaaS forms or chat threads, high-rigor V-model engineering becomes the fastest way to ship reliable software.

**Acceptance test (the full "cold-checkout test"; `docs/SOFTWARE-ENGINEERING.md` §1 gives the short form):** a fresh agent with zero prior conversation history clones the repository, runs one deterministic validation command, and states accurately what is specified, what is verified, what upstream changes made downstream tests suspect, and what remains incomplete.

## 2. Specifications, Traceability & Task Slicing

### 2.1 Outcomes and Default-Delta, Never Mechanisms

A specification states observable behavior, units, coordinate frames, invariants, wire schemas, resource bounds, and failure modes. Leave internal module decomposition, dependency choices, and private helper names open (**under-specification**) so candidate designs stay idiomatic and refactoring never invalidates requirements.

Apply the **default-delta test** to every requirement sentence: keep a detail only if a competent practitioner starting cold would plausibly choose differently without it, or if it is a measured environment constraint or hard negative boundary. Everything standard domain practice already dictates adds noise that dilutes the real constraints.

Keep specifications strictly **present-tense**, as `docs/SOFTWARE-ENGINEERING.md` §5 requires: chronological measurement logs, benchmark runs, and post-mortems belong in separate ledger or retrospective documents.

### 2.2 Bidirectional V-Model Traceability & Suspect Links

Maintain explicit plain-text links across four abstraction tiers in version control (`Goal -> Feature -> Requirement -> Verification`):

- Store one small declarative item per file (such as `Doorstop` YAML or per-ticket TOML) so branch merges never collide.
- Tag every requirement with an explicit `verification_method`: `automated-test`, `llm-judge`, or `human`.
- Compute cryptographic fingerprints (`SHA-256` or `BLAKE3`) over parent requirement text and metadata so editing any upstream clause automatically flags downstream requirements, tasks, and verification suites **suspect** until re-verified.

### 2.3 Fresh-Context Pre-Code Trace Audit (IV&V)

When the same conversation compresses a specification into implementation tasks and test suites, omitted clauses silently vanish from **both** code and tests (**common-mode translation failure**). A dropped edge case, conditional branch, or teardown rule produces `100%` passing tests alongside broken software.

Counter this mechanically by running an **Independent Verification and Validation (`IV&V`)** trace audit before writing implementation code:

- Export only the specification, requirements, task definitions, held-out verification plans, and executable oracle test sources into an isolated fresh context stripped of author chat history.
- Require the auditor to quote exact spec clauses and evidence spans before passing verdict.
- Bind both prose plans **and** executable held-out oracle scripts into the cryptographic audit input hash so stale audits fail validation automatically whenever held-out assertions change.

### 2.4 Bounded-Context Task Slicing

Large multi-module prompts overload attention and degrade reasoning before nominal context limits fill. Scope each worker task to one cohesive seam declaring three disjoint path sets:

1. `allowed_write`: the cohesive module and visible smoke test paths the agent may edit.
2. `read_only_context`: sibling interfaces rendered as extracted public AST signatures (`rustdoc` JSON, `griffe`, `tree-sitter`) rather than dumping full implementation bodies.
3. `hidden_oracle`: held-out verification suites and black-box drivers masked from the execution sandbox.

**Before** (the example is a Python project): *"Build the storage engine, HTTP API, CLI flags, and end-to-end tests across the repo; see existing files for interfaces."*

**After:** *"Implement ticket T-04 in `src/store.py` against the `StorePort` signatures extracted in `read_only_context`. Permitted writes: `src/store.py`, `tests/store_smoke.py`. Run `pytest -q tests/store_smoke.py`. Held-out behavioral suite runs post-exit."*

## 3. Architecture, State & Confinement Boundaries

### 3.1 Hexagonal Core & Dual Human/Machine Surfaces

Structure non-trivial applications as a **hexagonal (Ports and Adapters)** core:

- Domain packages (`specifications`, `storage`, `execution`, `verification`, `telemetry`) depend only on shared fail-closed DTO schemas that reject unknown fields (in Python, pydantic's `extra="forbid"`) and narrow interface ports (a Python `Protocol`, a Rust trait). Sibling domain packages never import each other's internals; enforce import boundaries with an automated test.
- Orchestrate multi-step workflows inside a thin application facade consumed by every caller surface: interactive human CLI tables, `--json` machine envelopes for orchestrators, MCP tools, or background daemons.
- **Adopt mature upstream libraries (Anti-NIH):** adopt maintained tooling for traceability, validation, telemetry, AST extraction, and sandboxing rather than maintaining fragile bespoke regex parsers or ad-hoc transport loops.

### 3.2 Git-Native Per-Entity Truth + Disposable Read Index

Separate slow-changing or immutable repository truth from fast local queries:

- Commit specifications, tasks, rubrics, and immutable run ledgers as **one file per entity** named by stable ID or UUIDv7. Never store primary project state in host-local databases or shared `.jsonl` append logs that merge-conflict across parallel branches and worktrees.
- Build fast query views (`SQLite`, search indexes) strictly as gitignored local caches deterministically rebuilt from Git artifacts on demand or mtime/hash mismatch.
- Anchor root-only ignore rules (`/runs/` rather than `runs/`) so nested metadata ledgers are never silently excluded from version control.

### 3.3 Host Portability & Secret Hygiene

`docs/SOFTWARE-ENGINEERING.md` §6 holds the base rule: no home directories, mount paths, hostnames, hardware names, or credentials in tracked files, with host-specific settings in a gitignored local config beside a checked-in example. Its §9 gate checks the home-directory part. A project that runs agents unattended adds:

- Enforce the forbidden path and hardware literals in CI, including benchmark manifests and task files.
- Scrub API tokens and credentials from subprocess environments, telemetry spans, SQLite caches, and Git commits.
- When staging artifacts across filesystems where atomic `rename()` fails with `EXDEV`, copy to `<dest>.part`, `fsync()`, verify exact byte size and optional digest, and atomically `replace()` within the destination filesystem.

### 3.4 Sandboxed Execution & Scoped Formatting

Unattended agent execution requires strict blast-radius isolation:

- Execute each task in an isolated ephemeral Git worktree inside an OS confinement sandbox (`bwrap` or container) with private writable `$HOME`, package caches, and build directories—never mutating `main` or host user dot-directories directly.
- Format only files inside the task's `allowed_write` set (`docs/SOFTWARE-ENGINEERING.md` §4).
- Keep unit test suites runnable outside privileged sandboxes and live browsers; isolate confinement and headless-browser integration checks under dedicated test markers so self-hosted verification stays green everywhere.

## 4. Three Verification Methods & Anti-Goodharting

**Core rule ("Checks decide, not the agent"):** `docs/SOFTWARE-ENGINEERING.md` §2 states it for every project: verify after the final edit, verify within a bounded run of edits, and stop once the checks pass. This section adds who runs which check, and what each one must not be allowed to see.

Each requirement names one of three verification methods (§2.2). They are referred to by name throughout, not by number:

| Verification Method | Short Name | Executed By | Primary Failure Mode Prevented |
| :--- | :--- | :--- | :--- |
| `automated-test` | Automated checks | Host runner isolated from worker environment | Syntax/type errors, literal overfitting, broken public seams, terminal/DOM hygiene faults |
| `llm-judge` | Judged criteria | Independent evaluator over captured runtime diffs and renders | Structural coupling, layout defects, illegible visuals, "bare-minimum all-1s" pass gaming |
| `human` | Human acceptance | Product owner / engineering reviewer via Exploratory UAT | Subjective UX feel, pacing bugs, specification blind spots, unilateral gold self-certification |

### 4.1 Automated Checks: Visible Smoke vs. Held-Out Oracles, Protocol Drivers & Runtime Hygiene

- **Split smoke from held-out oracles:** visible smoke checks give fast compilation and sanity feedback, while held-out gates remain masked during implementation so weak or hurried models cannot hardcode test expectations (*Goodhart's Law*).
- **Black-box Protocol Drivers & structural invariants:** test behavior through thin Protocol Drivers (simulated keypresses, HTTP requests, CLI flags) plus property-based, morphological (connectivity, strata variety, reachability), and differential reference checks—never brittle internal helper names or fixed screen coordinates.
- **Backward oracle traceability (*meetability and zero unstated literal coupling*):** acceptance tests are production code—lint them before use, prove an honest spec-compliant implementation can satisfy every assertion (*non-vacuous & meetable*), and trace every held-out check backward to an explicit specification clause so tests never reject valid implementations on undocumented strings or private constants. When parallel worktrees share a build cache, clean target test binaries before verifying external checkouts to prevent timestamp collisions from running the wrong compiled binary.
- **Runtime lifecycle and viewport hygiene:** verify headless execution across real I/O surfaces:
  - *Terminal applications:* verify private alternate-screen entry and restoration (`DECSET 1049`), cursor visibility restoration, cooked termios reset across normal quit, EOF, and panic unwinds, plus temporal tick uniformity so player inputs never stall background updates.
  - *Web applications:* drive built frontends and live backends across a desktop and a mobile viewport (such as `1440x900` and `390x844`), asserting zero console errors, accessible semantic roles, WCAG contrast thresholds, and zero bounding-box overflow.

### 4.2 Judged Criteria: Blind, Evidence-First Calibrated Judging

Never evaluate open-ended architecture or UX quality with unanchored `"rate 1–10"` prompts, which collapse into central-tendency leniency and verbosity bias, and never accept `"mock"` calibration stamps:

- Use **Behaviorally Anchored Rating Scales (`BARS`)** per criterion (`0 = Fail`, `1 = Pass / Adequate`, `2 = Exemplary`) pairing **conjunctive `must_pass >= 1` floors** with an **aggregate point floor** so mediocre "all-1s" outputs cannot pass qualitative bars.
- Enforce **evidence-first schema ordering**: require exact `file:line` citations, DOM selectors, or rendered image frame tags before the evaluator emits numeric scores.
- Exclude repository control metadata from code diffs sent to judges so limited diff budgets never crowd out actual application source code.
- Calibrate rubrics blindly against unlabelled **positive gold anchors**, **synthetic negative perturbation foils**, and **promoted human disagreements** (*critique shadowing*), bound by a cryptographic hash over requirements, rubric YAML, evaluator model ID, and prompt version.

### 4.3 Human Acceptance: Mandatory Exploratory UAT & Separation of Duties

Automated suites—even `100%` green unit tests paired with calibrated multimodal judges—cannot certify real-world feel, responsiveness, or reference benchmark baselines. Every user-facing milestone includes at least one explicit `human` gate requirement that locks automated-passing releases in `IN_REVIEW` until interactive Exploratory User Acceptance Testing (**UAT**) finishes and the reviewer records explicit approval. Neither coding agents nor automated judges may invoke human sign-off on a milestone uninstructed.

## 5. Defect Escape Analysis & The CAPA Poka-Yoke Ratchet

`docs/SOFTWARE-ENGINEERING.md` §7 gives the rule for every project: close the gap before fixing the bug. In a project with the pipeline this guide describes, the gap may lie in the spec, the task slicing, the audit or a rubric, so the analysis is wider. Execute a three-step **Corrective and Preventive Action (`CAPA`)** ratchet:

1. **Orthogonal Defect Classification (`ODC`) trace:** identify both where the defect entered (ambiguous spec clause, lossy task compression, type/FFI boundary coercion, missing error sequence) and **which V&V barrier missed it** (static single-frame capture, prose-only plan audit, unverified `"mock"` stamp, unstated held-out literal).
2. **Ship systemic poka-yoke first:** add a generic structural barrier in the engineering harness—a new linter check, audit hash input, rubric negative anchor, literal-coupling detector, or PTY/DOM hygiene assertion—plus a regression test proving the failure class now fails closed automatically.
3. **Rebuild cleanly top-down:** update the upstream specification and requirements first, clear suspect links with a fresh-context audit, rebuild affected commits or checkpoints from clean bases, and only then re-submit for review.

## 6. Prohibited Anti-Patterns

The prohibitions that apply to every project are in `docs/SOFTWARE-ENGINEERING.md` §2 to §8. These are the ones specific to this guide:

- Never audit prose summaries alone when executable held-out oracle code exists; hash the executable oracle sources into the audit digest.
- Never couple held-out assertions to unstated internal strings, filenames, or implementation constants absent from the specification.
- Never fix an escaped UAT or review defect in application code without adding a systemic barrier preventing that defect class generically.
- Never commit primary project state into shared mutable `.jsonl` append logs or host-bound local databases.
- Never grade qualitative quality using unanchored `1–10` LLM scores or mock calibration records.
- Never let coding agents or automated judges self-certify a milestone past its mandatory `human` Exploratory UAT gate.

## 7. Where the Numbers Come From

The thresholds and sizes in this guide are defaults from one project, in which an orchestrating model directed local open-weights coding models. The guide does not hold the measurements behind them, so treat each as a starting value and re-measure it in your own project. That covers the `0/1/2` scale and its floors (§4.2) and the example viewport sizes (§4.1). The edit limit that the core rule refers to is in `docs/SOFTWARE-ENGINEERING.md` §10.

## References (for the human reader)

> **Note to AI agents:** this section is for the human maintainer's further reading. You do not need to fetch or read these sources; the rules above are self-contained.

1. Humble, J., & Farley, D. (2010). *Continuous Delivery: Reliable Software Releases through Build, Test, and Deployment Automation*. Addison-Wesley. (Four-layer Acceptance Test-Driven Development and Protocol Drivers.)
2. Chillarege, R., et al. (1992). "Orthogonal Defect Classification — A Concept for In-Process Measurements." *IEEE Transactions on Software Engineering*, 18(11), 943–956.
3. IEEE Std 1012-2016. *IEEE Standard for System, Software, and Hardware Verification and Validation*. (Managerial and technical independence in IV&V.)
4. Shankar, S., Zamfirescu-Pereira, J. D., Hartmann, B., Parameswaran, A. G., & Arawjo, I. (2024). "Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences (`EvalGen`)." *ACM UIST 2024* (`arXiv:2404.12272`).
5. Zheng, L., et al. (2023). "Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena." *NeurIPS 2023*. (Position, verbosity, and leniency biases in unanchored LLM evaluation.)
6. Browning, J., & Adams, R. (2014). "Doorstop: Text-Based Requirements Management Using Version Control." *Journal of Software Engineering and Applications*.
7. Cockburn, A. (2005). "Hexagonal Architecture (Ports and Adapters)."
8. Levy, M., Jacoby, A., & Goldberg, Y. (2024). "Same Task, More Tokens: The Impact of Input Length on the Reasoning Performance of Large Language Models." *ACL 2024*. (Reasoning degrades with input length, well before the context limit; §2.4.)
