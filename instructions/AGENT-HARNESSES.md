# Agentic Harnesses, ACI Ergonomics & Empirical Evaluation Guide

This guide covers designing and hardening agent toolbelts, execution loops, trajectory telemetry, prompt guardrails, and benchmark harnesses. It is installed at `docs/AGENT-HARNESSES.md`, and only on request (`install.py --with-agentic`), because it applies to projects that build or tune the tooling agents run in. It pairs with `docs/AGENTIC-ENGINEERING.md` for repository architecture, traceability, and verification gates, and both build on `docs/SOFTWARE-ENGINEERING.md`.

## 1. First Axiom: Audit the Harness Before Blaming the Model

Across empirical local and cloud coding evaluations, the majority of apparent "model failures" are faults in wiring, limits, or tool contracts rather than model reasoning capacity: silent server defaults (`temperature = 1.0` instead of deterministic coding values), context ceilings advertised higher than the server's actual allocation, unmeasured turn or wall timeouts, missing dependency documentation, or brittle search/edit tools.

Always audit the harness configuration, verification test, and live tool logs before concluding a model lacks capability.

**Acceptance test (the "wire-truth test"):** every completed execution ledger records the resolved wire sampling parameters, server context limit, active prompt guardrails, bound compute device indices, commit hashes, and startup prefix-cache probe outcome verified on the endpoint—never assumed config defaults.

## 2. Agent-Computer Interface (ACI) Ergonomics & Context Hygiene

How a harness exposes files, search, compiler output, and errors shapes solve rates and token burn independently of base model weights.

### 2.1 Tokenized Retrieval & Offline Dependency Surfaces

When workers must use third-party libraries, extract compact plain-text public API references ahead of time directly from **runtime dependencies** (excluding dev/test-only crates or packages whose optional features break offline resolvers). Giving an agent searchable local docs eliminates dozens of turns spent grepping dependency caches.

Implement **disjunctive tokenized and symbol-normalized search** rather than naive literal substring checks:

- Split queries on whitespace, namespace separators (`::`, `.`, `/`), and normalize `CamelCase` identifiers into `snake_case` equivalents.
- Score `(relative_path + line)` matches by matched-token count so qualified lookups (`Type::method`) rank defining files and signatures first.
- Fall back to disjunctive matching when no single line contains every keyword.

### 2.2 Negative-Result Affordances & Actionable Miss Hints

Bare error messages force blind guessing and turn burn. Every miss path must carry a **negative-result affordance** naming the valid next step:

| Tool Situation | Dead-End Response (Broken) | Actionable Affordance (Fixed) |
| :--- | :--- | :--- |
| **Reference search returns zero hits** | `"(no reference matches)"` | `"0 matches for 'A B'. Indexed packages: pkg1, pkg2. Read pkg1/index.txt or retry 1-2 symbol keywords."` |
| **File edit snippet does not match** | `"old_text not found"` | `"old_text not found. Closest lines (±2): 142: fn apply(...)\n143: ..."` |

### 2.3 Bounded Views, Diagnostic Folding & Prefix-Locked Hysteresis Compaction

- **Bounded inspection:** expose `start_line` and `end_line` bounds on file readers and track unread vs. whole-file read ratios so models do not flood context reading multi-thousand-line files unpaged. Reading a new file counts as valid progress under stall detection; only *repeated identical calls* indicate loops.
- **Diagnostic folding:** fold repetitive compiler or test boilerplate down to unique diagnostic codes and tight context spans (`<= 40` lines). In assisted loops, inject targeted remediation snippets only after `>= 2` consecutive failures on the same error code.
- **Prefix lock and hysteresis compaction:** serialize system instructions, standing rules, and tool schemas in fixed canonical byte order at turn 0 so server KV-cache prefixes stay warm (`>= 90%`). When history occupancy crosses a high-water mark (such as `73%`), compact older tool payloads and stale reasoning blocks deterministically down to a low-water mark (such as `46%`), persisting the frozen compacted prefix across turns outside ephemeral per-request middleware wrappers so prefix caching does not re-miss on turn `N + 1`.
- **Clean omission over bracket stubs:** omit compacted historical write bodies cleanly or replace them with a single structural note; never inject synthetic bracket placeholders like `"[elided: 4000 chars]"` that weaker models copy verbatim into later `edit_file` patches.

## 3. Trajectory Telemetry & Defeating Survivorship Bias

### 3.1 Instrument Passing and Failing Runs Alike (*Compensated Friction*)

Diagnosing only failed runs (`gate_passed == False`) suffers from **survivorship bias**: stronger or luckier models absorb broken tool contracts via expensive multi-step workarounds inside *passing* runs (**compensated failures**). A tool failing `80%` of its calls on green runs still wastes minutes of inference, fills context early, and pushes marginal models over turn limits.

Record structured per-call outcomes (`ok`, `fail`, `empty`, `retry`, `validation_error`) on every tool invocation—explicitly logging inside framework retry and schema-validation error handlers, never only on happy-path returns. Never load raw reasoning dumps as default triage.

### 3.2 Repair-Bigram Pricing & Two-Pass Triage

1. **First pass (deterministic digests):** After every evaluation arm, inspect automated summaries spanning both failure trajectories and **ACI friction** across **all** runs: flag any non-test tool exceeding a `> 15%` empty, retry, or validation-error rate; rank **repair bigrams** (`tool_A[empty|retry] -> tool_B`) priced in wasted reasoning tokens and wall seconds; and inspect passing cost-of-pass outliers.
2. **Second pass (targeted fresh-subagent escalation):** Only when a recurring failure (`>= 3` runs) remains `unknown` or a tool breaches friction gates, dispatch a fresh read-only subagent over only the relevant turn slices to return a structured `< 250`-word classification.

## 4. Standing-Rule Governance & Instruction-Dilution Control

### 4.1 Instruction Dilution Cliff

Prompt constraints compete for working attention. An instruction-scaling evaluation (`IFScale`) reports that adherence falls as the number of simultaneous instructions grows, in a pattern that depends on model size and reasoning ability (**threshold decay**, linear decay, or exponential decay), and that models favour instructions placed earlier (**primacy bias**). A separate line of work (`FLenQA`) shows reasoning degrading as input grows longer. As working defaults, budget `~30–50` simultaneous rules for a frontier reasoning model and `~15–25` for a smaller one; §6 says what those figures rest on. Treating system prompts as an unbounded append-only patch list sabotages baseline adherence.

### 4.2 Four-Way Root-Cause Gate

Classify every consistent failure or compensated friction cluster into one of four buckets before changing code or prompts:

| Classification | Qualifying Criteria | Permitted Remediation |
| :--- | :--- | :--- |
| `task_spec_defect` | Unclear requirement, missing test reference, or unstated oracle assumption | Fix spec, task slice, or oracle; **never** add a standing rule |
| `harness_defect` | Tool contract bug, compaction poisoning, telemetry blind spot, or missing loop discipline | Fix deterministically in **tool code**, or queue one scarce standing rule |
| `capability_limit` | Requires **all four**: >= 1 positive-control model passes under identical tools; zero plumbing or ACI defects; `>= 3` closed-loop feedback cycles fail on explicit errors; failure scales inversely with model size/precision | Route task upward or narrow scope; **never** mask with prompt hacks |
| `unknown` | Insufficient evidence or conflicting runs | Escalate narrow turn slices via the second-pass fresh subagent (§3.2) |

### 4.3 Two-Track Cycle Discipline (*Code Fixes vs. Rationed Standing Rules*)

- **Track 1 — Zero-Prompt-Tax ACI Fixes:** Deterministic fixes (tokenized search, edit miss hints, output truncation, timeout splits) ship cleanly in tool code between exploratory cycles. They fix defects permanently at **zero prompt token cost** and **zero rule slots**.
- **Track 2 — Scarce Empirical Standing Rules (`<= 1 provisional` globally):** Only `harness_defect` may create a prompt standing rule. Statements must be one sentence and strictly **task-, file-, and solution-agnostic**, enforced by schema validators. Queue candidates ranked by recurrence, never mutate an active rule in place (`supersedes` issues a new ID), promote at most **one `provisional` rule globally** per cycle, and bind evaluation to fixed initial-attempt checkpoints: **confirm at `10` tasks** if first-pass yield lifts cleanly without regressions, or **retire at `20` tasks** if zero net benefit appears. Report every state transition in one line.

## 5. Unconfounded Benchmarking & Declarative Sweep Governance

### 5.1 Canonical Vocabulary (Never Mix Containment with Learning Cycles)

Keep structural execution nesting separate from the empirical process-improvement axis:

- **Execution containment:** `Turn` (one model request plus tool round-trip) `< Attempt` (one execution of model profile, task, and mode; `attempt == 1` defines **First-Pass Yield (`FPY`)**, while visible-only recovery retries at `attempt >= 2` report separately as **`Pass@2`**) `< Arm` (one model profile over a task slice) `< Stage` (`Stage 1` screen -> `Stage 2` finalists -> `Macro` clean-room build) `< Milestone`.
- **Empirical rule axis:** `Cycle` (`Observe digest and friction -> Classify -> Ship <= 1 provisional rule + ACI tool fixes -> Evaluate on 10/20 initial attempts`). Retire ambiguous terms like `"Phase"` across new specs.

### 5.2 Hardware, Timeout & OS Measurement Hygiene

- **Hardware isolation & attribution:** lock benchmarks to one exclusive local model server at a time unless explicitly studying contention, and query per-GPU power draw strictly for device indices bound to that profile rather than estimating from shared chassis power.
- **Calibrated watchdogs:** set total timeouts from measured passing runs (`~1.5x` passing duration; start unmeasured routes generously at one attempt), and separate per-chunk HTTP stream read timeouts from total inference budgets so slow valid generation is never aborted as a dead socket.
- **OS & storage pre-flight:** verify destination disk headroom, contiguous free hugepage blocks, and asynchronous page defragmentation settings (`defrag=defer`) before loading large memory arenas; fragmented caches under synchronous compaction can turn 30-second model loads into 10-minute stalls invisible to mocked unit tests.

### 5.3 Two-Stage `EVOP -> Frozen OFAT` & Convergent Declarative Manifests

Exploratory sweeps (`Stage 1`) benefit from **Evolutionary Operation (`EVOP`)**: shipping bounded ACI fixes and at most one provisional guardrail between cycles speeds stabilization over halting for full sweeps on every bug, then running targeted catch-up retries on pre-convergence cells once stabilized. However, mixed cycle changes confound strict causal attribution.

Freeze `Stage 2` finalist comparisons and downstream milestones behind a strict **One-Factor-at-a-Time (`OFAT`)** gate: **`0` pending `provisional` or `candidate` standing rules AND `< 15%` non-test tool friction**.

Encode multi-arm stages, split-plot task slices (running Core `k=2` and Breadth `k=1` inside one cold server boot), oracle commit pins, expected active rules, and clean-room macro builds inside version-controlled **declarative sweep manifests**:

- Stamp each completed run ledger with the manifest's cryptographic digest (`BLAKE3`).
- Reject ad-hoc CLI experimental flag overrides when running from a manifest.
- Support `--dry-run` plan inspection, `--arm` slicing, and **convergent cell reconciliation (`--resume`)** so interrupted multi-hour runs skip completed `(sweep, slice, profile, task, mode, replicate)` tuples deterministically.

## 6. Where the Numbers Come From

Most thresholds in this guide are defaults from one project, in which an orchestrating model directed local open-weights coding models on a single workstation. The guide does not hold the measurements behind them. Treat each as a starting value and re-measure it on your own models, tools, and hardware:

- the `15%` tool-friction limit (§3.2, §5.3) and the `>= 3`-run recurrence bar (§3.2, §4.2);
- the `40`-line diagnostic span, the `>= 2` consecutive failures before a remediation hint, and the cache and compaction marks `90%`, `73%`, and `46%` (§2.3);
- the `10`- and `20`-task confirm and retire points and the limit of one provisional rule (§4.3);
- the `1.5x` timeout factor (§5.2) and the `250`-word classification budget (§3.2).

The rule budgets in §4.1 (`~30–50` and `~15–25`) are this guide's reading, not figures quoted from the `IFScale` paper, whose abstract reports about `68%` accuracy for the best models at `500` instructions.

## References (for the human reader)

> **Note to AI agents:** this section is for the human maintainer's further reading. You do not need to fetch or read these sources; the rules above are self-contained.

1. Yang, J., Jimenez, C. E., Wettig, A., Lieret, K., Yao, S., Narasimhan, K., & Press, O. (2024). "SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering." *NeurIPS 2024* (`arXiv:2405.15793`).
2. Jaroslawicz, D., et al. (2025). "How Many Instructions Can LLMs Follow at Once?" (*IFScale benchmark*, `arXiv:2507.11538`).
3. Levy, M., Jacoby, A., & Goldberg, Y. (2024). "Same Task, More Tokens: The Impact of Input Length on the Reasoning Performance of Large Language Models." *ACL 2024*. (`FLenQA`: input length, not instruction count.)
4. Box, G. E. P. (1957). "Evolutionary Operation: A Method for Increasing Industrial Productivity." *Applied Statistics*, 6(2), 81–101.
5. Rajasekaran, P. (2026). *Harness design for long-running apps*. Anthropic Engineering.
6. Carlini, N. (2026). *Building a C compiler with a team of parallel Claudes*. Anthropic Engineering.
7. Macke, J., Gedon, D., & Wahl, S. (2026). *Teaching AI to build scientific models*. ELLIS Institute Tübingen / Anthropic AI for Science.
