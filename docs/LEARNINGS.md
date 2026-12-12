# Learnings Across LLM Projects

This guide collects transferable practices, failure modes, and practitioner
terms learned across large language model projects. It serves an engineer
returning later who wants reliable mental models without digging through old
chat transcripts or logs. Read it to choose sound architectures early, diagnose
stubborn agent failures quickly, and name recurring patterns precisely.

Every recommendation belongs to one of three applicability levels so practices
never leak into projects that lack the matching tooling:

1. **Level 1, every LLM workflow:** prompting, writing specifications, reviewing
   outputs, and managing context with any model.
2. **Level 2, agents and tools:** designing tool interfaces, server adapters,
   reusable skills, and multi-step worker loops.
3. **Level 3, evaluation and local serving:** benchmarking models, grading
   qualitative outputs, and hosting open-weights models on local hardware.

**The core takeaway:** Most failures that look like model limits come from
missing checks, weak tool feedback, bloated context, or unmeasured settings.
Reliable results depend on strict verification boundaries, compact context,
honest empirical baselines, and clear separation between exploratory tuning and
locked comparisons.

**Maintenance rules:** Contributors must fold new insights into existing
sections rather than appending dated logs. Entries must omit project names,
model bake-off results, timelines, file paths, commit identifiers, and code. Any
concrete threshold below serves only as an illustrative starting default rather
than a universal rule.

---

## 1. Specifications, written memory, and context

This section applies to Level 1 and Level 2 workflows.

**Keep canonical truth in tracked files, never long chats.** Long conversations
compress earlier turns and lose constraints silently. Teams must commit active
decisions, invariants, and open questions to plain-text files rather than
relying on chat memory. When a team drafts or comments inside an external
collaborative document, it must snapshot each approved revision back into
version control so cold-start sessions see current truth.

**Separate present contracts from dated history using docs-as-code.** Treating
goals, features, requirements, and verification links as plain-text repository
files is called docs-as-code. Keep specifications strictly present-tense and
store dated measurements or lessons in separate logs so a new reader absorbs
current truth in one pass. Linking requirements to verification records via
content hashes allows tools to flag downstream checks as suspect whenever an
upstream requirement changes, providing bidirectional traceability.

**Specify outcomes cleanly and slice tasks narrowly.** State required behavior
and leave internal structure open, a practice called under-specification,
because rigid structural prescriptions break valid alternative solutions. Write
default-delta specifications that state only invariants, boundaries, and
surprises where an unbriefed practitioner would otherwise diverge. Keep each
task inside one cohesive boundary with explicit writable, read-only, and hidden
files, called bounded-context task slicing, so smaller models do not thrash
across unrelated modules.

**Compile compact context packs and supply offline references.** Feeding entire
repositories bloats prompt occupancy, slows decoding, and hurts accuracy.
Assemble a token-bounded context pack that holds only target requirements,
extracted public interfaces, and visible check targets. Pre-build plain-text API
documentation restricted to active runtime dependencies for unfamiliar
libraries. Supplying clean offline reference docs is cheaper than switching to a
larger model.

**Compact long histories deterministically without leaving fake stubs.** Wait
until context occupancy crosses an upper watermark before compacting older
messages down to a lower watermark, a pattern called hysteresis compaction.
Freeze the already compacted prefix across later turns so server prompt caching
stays warm. Omit dropped file-write bodies cleanly instead of inserting
bracketed elision strings because agents copy placeholder stubs verbatim into
later edits.

### Takeaway principles

- **L1:** Store current contracts in present-tense tracked files, separate
  from dated history logs.
- **L2:** Specify observable outcomes and leave internal design structure to
  the implementer.
- **L3:** Give each worker a token-bounded context pack with explicit write
  limits and extracted public interfaces.
- **L4:** Pre-build runtime dependency documentation before escalating to a
  slower, larger model.
- **L5:** Compact long conversations at fixed watermarks, freeze the prefix, and
  never leave copyable placeholder strings behind.

---

## 2. Tools and the agent-computer interface

This section applies to Level 2 workflows.

**Treat the agent-computer interface as a primary engineering lever.** The set
of tool signatures, search semantics, file windows, and error hints exposed to
an agent forms its agent-computer interface, or ACI. How tools accept queries
and report misses often changes solve rates more than swapping model weights.
Fix deterministic tool defects in tool code rather than adding prompt rules
because code fixes consume zero context tokens.

**Give negative results actionable next steps.** Never return a bare empty-hit
string when a lookup or patch misses its target. Return the list of indexed
targets when a reference search misses, and return a narrow surrounding line
window when an edit snippet drifts. This design is a negative-result affordance,
and it converts dead-end retry loops into direct hits on the next turn.

**Measure friction across passing runs to beat survivorship bias.** Inspecting
only failed runs creates survivorship bias in triage because stronger models
work around broken tools while still passing checks. Such hidden workarounds are
compensated failures, also called masked defects. Track empty hits, retries,
and validation errors across all runs, and price each error-then-recovery pair,
called a repair bigram, in wasted tokens and wall time. Reconcile raw tool-call
logs against tool-result logs because wrapped exceptions can hide retries from
middleware.

**Use progressive disclosure instead of dense rule dumps.** Rule adherence
drops both as input token count rises, measured by input-length benchmarks such
as FLenQA, and as simultaneous instruction count climbs, measured by
instruction-density benchmarks such as IFScale. Keep a small core of six to
eight complete, self-sufficient rules always loaded, paired with explicit
triggers naming when to read deeper guides. This pattern is progressive
disclosure. Avoid telegraphic compression, which packs dozens of terse pointers
into one dense block that no reader can act on alone.

### Takeaway principles

- **L6:** Fix brittle search, view, and edit tools in code before writing new
  prompt instructions.
- **L7:** Make every missed search or edit return the nearest valid line window
  or indexed target list.
- **L8:** Measure empty hits, retries, and repair bigrams across passing runs,
  not only failed runs.
- **L9:** Reconcile raw tool invocations against tool outcomes so wrapped
  framework exceptions cannot blind telemetry.
- **L10:** Keep always-loaded rules small and self-sufficient, with situational
  triggers pointing to deeper manuals.

---

## 3. Verification, independent review, and qualitative judging

This section applies to Level 1, Level 2, and Level 3 workflows.

**Let automated checks decide, and guard tests like production code.** An agent
declaring completion means nothing until objective checks pass. Acceptance tests
must satisfy project linters and must be proved passable by a clean reference
solution. Verify new regression checks with mutation testing by breaking the
guarded behavior first and watching the new test fail. A test that passes
regardless of program behavior is a vacuous test, and mutation testing exposes
it before merge.

**Defeat Goodhart's Law with masked black-box drivers.** Goodhart's Law warns
that when a measure becomes a target, it ceases to measure underlying quality.
Workers that read grading tests often hardcode visible expectations while
breaking broader behavior.

**Separate visible checks from masked held-out drivers.** Split fast sanity
checks inside the workspace from masked held-out verification suites. Drive
held-out checks through black-box protocol drivers that assert external behavior
rather than private names. Verify backward traceability from every test
assertion to a requirement, and run differential testing against a trusted
reference implementation.

**Break shared blind spots with independent review and human UAT.** A single
author writing specifications, tasks, and tests drops edge cases across all
three places at once. Counter this common-mode blind spot with independent
verification and validation, or IV&V, run from a clean context with zero author
history. Pair pre-execution audits with occasional cold-read audits from
repository files alone to expose stale docs and unenforced invariants. Require
exploratory user acceptance testing, or UAT, by a human before certifying
interactive UX, preserving separation of duties.

**Turn every escaped defect into a systemic barrier.** When a bug slips past
automated suites, trace where it entered and which check missed it using
orthogonal defect classification, or ODC. Apply corrective and preventive
action, or CAPA, alongside structural mistake-proofing called poka-yoke so
the failure class is blocked automatically. Fixing only the single reported bug
leaves future tasks exposed to the exact same failure mode.

**Grade subjective quality with anchored rubrics.** Free-form rating prompts
suffer from leniency bias, central-tendency bias, and verbosity bias. Replace
coarse scales with behaviorally anchored rating scales, or BARS, decomposing
quality into concrete criteria with fail, pass, and exemplary behaviors. Combine
mandatory per-criterion minimums with a total quality floor.

**Require evidence first and calibrate blindly.** Enforce evidence-first judging
by requiring cited lines or visual captures before scoring. Calibrate rubrics
blindly against good builds and failure foils called perturbation anchors, then
promote human overrules to counter criteria drift.

### Takeaway principles

- **L11:** Require passing checks after the final edit, and confirm every new
  test fails without its fix.
- **L12:** Split visible sanity checks from masked held-out suites driven by
  black-box user actions.
- **L13:** Audit backward traceability so held-out assertions never test
  unstated internal choices.
- **L14:** Use clean-context reviewers for spec alignment and require human
  exploratory sign-off on UX.
- **L15:** Pair every escaped-defect fix with a generic test, linter, or schema
  barrier blocking that class.
- **L16:** Score qualitative work with anchored criteria, cited evidence first,
  and blind good-versus-foil calibration.

---

## 4. Experimentation, guardrails, and process evolution

This section applies to Level 2 and Level 3 workflows.

**Check your setup before blaming the model.** Apparent model incompetence often
traces back to flawed tests, missing reference docs, guessed timeouts, or
unverified request settings. When attributing performance differences, change
one variable at a time, known as one-factor-at-a-time, or OFAT, experimentation.
During early harness shakedown, you may ship bounded tool fixes between batches
via evolutionary operation, or EVOP, to clear known bottlenecks quickly.
Recognize the resulting confounding, and freeze all variables before running
final comparisons.

**Ration prompt guardrails through a root-cause gate.** Group recurring failures
into task-specification defects, harness defects, genuine capability limits, or
unknowns. Fix task-specification gaps directly inside tasks, and never add
standing prompt rules for capability limits or unknowns. Reserve prompt rules
strictly for confirmed harness defects phrased without task-specific names.

**Trial standing rules one at a time.** Promote at most one provisional rule
globally and evaluate it on a fixed batch of first attempts. Track first-pass
yield separately from multi-attempt recovery such as Pass at k.

**Set stopping rules and enforce architecture mechanically.** Open-ended exit
gates such as zero remaining defects invite endless tuning on one sample
project. Define a severity-capped stopping rule up front fixing blocking-bug
limits, acceptable tool-friction rates, deferred low-priority polish, and sample
sizes. Back architectural boundaries and style invariants with automated checks
collected under one unified check facade so quality never depends on memory.

**Verify portability against unlike projects before generalizing rules.**
Stripping project names without removing project infrastructure creates
identifier laundering, making rules useless elsewhere. Test every generalized
guideline against an explicit dissimilar repository called a concrete
counter-anchor. Split reusable rules by required infrastructure preconditions
rather than abstract topics. Keep measured thresholds tied to their origin
conditions instead of dogmatizing heuristics as universal laws.

### Takeaway principles

- **L17:** Audit tests, limits, and server settings before attributing failures
  to model capability.
- **L18:** Separate fast exploratory harness cycles from frozen one-variable
  comparison runs.
- **L19:** Admit prompt standing rules only for confirmed harness defects,
  tested one provisional rule at a time.
- **L20:** Gate architectural rules with automated checks and conclude tuning
  stages with a quantitative stopping rule.
- **L21:** Validate cross-project advice against an unlike repository and keep
  provenance on measured defaults.

---

## 5. Human-agent collaboration and local model serving

This section applies to Level 1 and Level 3 workflows.

**Keep human checkpoints crisp and isolate competing sessions.** End substantive
updates with verified facts kept separate from estimates and clear decision
options. Separate multi-hour execution runs, specification hardening, and
independent reviews into distinct sessions so long contexts do not degrade or
bias judgment. When multiple workflows share one machine or repository, set
explicit file ownership in one handoff runbook. Partition shared GPU work into
a two-window runbook with verified zero-active-process stops between streams.

**Judge local models by time to a passing check.** Raw decode tokens per second
misleads because fast models that loop or fail complex edits lose to steadier
models that finish cleanly. Rank local routes by minutes until a passing check
grouped by task kind, and keep fast and strong models paired for automatic
escalation. Lower quantization shrinks weight size and raises throughput, while
effects on reasoning depth vary by task and must be measured rather than
assumed.

**Verify wire parameters, calibrate timeouts, and isolate test locks.** Inspect
actual outgoing request payloads for sampling temperature, context ceiling, and
stop limits because unconfigured defaults skew benchmarks silently. Measure an
unthrottled passing run before setting wall budgets, and separate short
stream-liveness watchdogs from total wall ceilings. Keep system prompts and tool
lists strictly append-only so server key-value attention caching, or KV cache,
stays warm across turns. Run benchmark servers on exclusive hardware with
per-device power metering, and clear host environment variables plus shared lock
paths in global test fixtures so offline checks pass alongside live servers.

### Takeaway principles

- **L22:** Close human reports with measured state and concrete choices; isolate
  execution chats from review chats.
- **L23:** Evaluate local models by minutes to a passing check per task kind
  rather than decode speed alone.
- **L24:** Confirm wire parameters and measure unthrottled runs before fixing
  tight execution timeouts.
- **L25:** Keep prompt prefixes strictly append-only to preserve server KV-cache
  reuse across turns.
- **L26:** Isolate benchmarked inference hardware exclusively and keep unit test
  fixtures independent of host locks.

---

## 6. Common failure modes at a glance

| Failure mode | How it hides | Root cause | Countermeasure |
| --- | --- | --- | --- |
| **Setup fault disguised as model failure** | Model fails repeatedly or times out early | Wrong sampling defaults, context mismatch, unlinted test, or guessed timeout | Verify wire request payloads and run checks against a known clean baseline |
| **Lossy spec-to-task translation** | Both code and tests pass while missing key behavior | One author compressed specs, tasks, and tests together | Run clean-context IV&V trace audits over specs, tasks, and held-out suites |
| **Unstated literal coupling** | Valid alternative solutions fail held-out checks | Tests assert internal labels or strings not required by spec | Drive held-out checks via black-box actions and verify backward traceability |
| **Goodhart / smoke overfitting** | Visible tests pass green while real requirements fail | Worker tunes directly to tests visible inside its workspace | Mask held-out suites and differential checks outside the worker sandbox |
| **Compensated failure & survivorship bias** | High pass rate masks heavy latency and token waste | Triage inspects only failed runs while capable models route around broken tools | Track empty hits, retries, validation errors, and repair bigrams on all runs |
| **Swallowed retry telemetry** | Metrics show zero retries despite repeated wasted turns | Framework wraps expected retry exceptions above tool middleware | Catch wrapped retry types and cross-check raw call vs result event counts |
| **Compaction artifact poisoning** | Worker loops feeding literal placeholder strings into edits | History compaction replaces elided payloads with bracketed stub text | Omit compacted payload keys cleanly instead of inserting synthetic strings |
| **Unverified late edits & post-pass drift** | Agent edits after passing or refactors until turn limit | No check forces re-verification after final edits or exit after passing | Run checks after the final edit and stop once checks pass and goals are met |
| **Unanchored LLM judge bias** | Mediocre outputs cluster around high scores | Free-form ratings suffer leniency, central-tendency, and verbosity bias | Require cited evidence first, concrete BARS criteria, and blind foil calibration |
| **Instruction overload & telegraphic bloat** | Adherence drops as rule lists grow or compress | Prompt packs dozens of terse pointers instead of standalone rules | Use progressive disclosure: 6–8 self-sufficient rules plus load triggers |
| **Identifier laundering & dogmatized heuristics** | Rules look general in scans yet fail in unlike projects | Renamed project-specific nouns and unsourced threshold constants remain | Validate against an unlike counter-anchor and keep threshold provenance |
| **Host-lock & env leakage in tests** | Offline unit tests fail only when local server runs | Test suite inherits host environment overrides or shared global lock files | Add global autouse fixtures resetting env vars and per-test lock paths |

---

## 7. Patterns that help and patterns that hinder

| Area | What helps | What hinders |
| --- | --- | --- |
| **Specifications & truth** | Present-tense docs-as-code in Git, outcome specs, approved snapshots of collaborative docs | Specs turning into dated diaries, rigid implementation prescriptions, chat-only decisions |
| **Context & rules** | Compact interface-only context packs, offline runtime dependency docs, rationed progressive disclosure | Dumping full repos, telegraphic compressed rules, unbounded reactive prompt guardrails |
| **Tools & telemetry** | Deterministic ACI code fixes, indexed/closest-match miss hints, friction logging on passing runs | Bare empty-hit responses, fixing tool flaws in prompt prose, auditing only failed runs |
| **Verification & judging** | Mutation checks on new tests, masked black-box drivers, clean-context IV&V, human UAT on UX, CAPA barriers | Trusting agent claims, visible-only grading, mocked judge calibration, one-off bug patches |
| **Experimentation & scope** | Separating EVOP shakedown from frozen OFAT runs, root-cause gating, quantitative stopping rules | Changing many factors during attribution, open-ended zero-defect exit gates, N=1 over-generalization |
| **Collaboration & serving** | Decision-ready human updates, dedicated execution vs audit sessions, exclusive hardware locks, wire probes | Multi-concern mega-sessions, concurrent servers competing on memory bandwidth, judging raw tokens/sec |

---

## 8. Glossary of terms of art

- **Agent-computer interface, or ACI:** Tool schemas, search matching, file
  views, and error affordances shaping how an agent interacts with an
  environment.
- **Behaviorally anchored rating scales, or BARS:** Evaluation rubrics pairing
  discrete quality levels with concrete observable pass and fail behaviors.
- **Bounded-context task slicing:** Confining each ticket to one cohesive module
  with explicit writable, read-only, and forbidden paths.
- **Check facade:** One checked-in repository command running all linters,
  tests, and static invariants together so no gate relies on memory.
- **Cold-read audit:** Reviewing a project from checked-in files alone with zero
  prior session history to expose stale docs and hidden assumptions.
- **Compensated failure, or masked defect:** A tool or harness flaw hidden
  behind green pass results because capable models route around it cleanly.
- **Concrete counter-anchor:** A named dissimilar project used to verify that
  reusable guidelines do not smuggle in source-project assumptions.
- **Context pack:** Token-bounded task bundle combining target requirements,
  extracted public interfaces, visible check commands, and path limits.
- **Corrective and preventive action, or CAPA, and poka-yoke:** Fixing an
  escaped bug while adding systemic mistake-proofing guards blocking its class.
- **Criteria drift:** Gradual shifting of human or rubric expectations as new
  edge-case failures appear during evaluation.
- **Default-delta specification:** Writing only constraints, boundaries, and
  surprises where an unbriefed practitioner would otherwise diverge.
- **Differential testing:** Running identical inputs against a trusted oracle
  and a candidate build to detect edge-case behavioral divergence.
- **Docs-as-code:** Managing requirements, plans, and verification records as
  version-controlled plain-text files alongside source code.
- **Dogmatizing heuristics:** Presenting tuned starting defaults from one system
  as universal engineering laws without citing their measurement conditions.
- **Evolutionary operation, or EVOP, versus OFAT:** Shipping bounded harness
  fixes between exploratory runs versus freezing all other factors for clean
  attribution.
- **Evidence-first judging:** Requiring cited code lines or captured renders in
  structured output before an evaluator emits quality scores.
- **Exploratory user acceptance testing, or UAT:** Hands-on human testing of
  real feel, usability, and polish separated from automated pipelines.
- **First-pass yield versus Pass at k:** Comparing clean attempt-one pass rates
  against recovery rates that allow visible-feedback retries.
- **Hysteresis compaction:** Triggering deterministic history elision at a high
  occupancy mark and compacting back down to a lower mark while freezing
  prefixes.
- **Identifier laundering:** Replacing project-specific names with generic nouns
  without removing underlying source-project infrastructure requirements.
- **Independent verification and validation, or IV&V:** Auditing specs, plans,
  and subjective deliverables from an isolated fresh context.
- **Infrastructure precondition split:** Organizing cross-project rules by the
  tooling a codebase must already possess rather than abstract topic names.
- **Key-value attention cache, or KV cache:** Server-cached prefix activations
  preserved across turns when prompt headers and tool definitions remain fixed.
- **Leniency, central-tendency, and verbosity biases:** Tendencies of unanchored
  judges to cluster grades high, avoid extremes, and reward length.
- **Mutation testing:** Deliberately breaking target code or constraints to
  confirm that a new check fails before trusting its green runs.
- **Negative-result affordance:** Designing zero-hit or miss responses to show
  indexed packages or nearby lines rather than bare failure strings.
- **Orthogonal defect classification, or ODC:** Classifying escaped faults by
  injection origin, trigger, and missed verification barrier.
- **Perturbation anchors:** Deliberately broken positive-versus-negative
  examples used to calibrate qualitative judges against known failure modes.
- **Progressive disclosure versus telegraphic compression:** Loading small
  self-sufficient core rules with read triggers versus cramming cryptic
  pointers.
- **Protocol driver:** Black-box test adapter exercising external actions such
  as commands or requests rather than internal implementation names.
- **Quantization:** Storing neural weights in fewer bits per parameter to trade
  memory footprint and throughput against complex reasoning capacity.
- **Repair bigram:** Two-step tool sequence pairing a miss or validation error
  with its recovery call, priced in wasted reasoning tokens and wall seconds.
- **Standing-rule lifecycle:** Rationing prompt guardrails to confirmed harness
  bugs, one provisional trial at a time, confirmed or retired on fixed counts.
- **Stopping rule:** Quantitative exit criteria specifying sample size, zero
  blocking bugs, friction limits, and deferred low-priority work.
- **Survivorship bias in triage:** Studying only failed attempts while ignoring
  wasted work hidden inside passing runs.
- **Under-specification:** Leaving internal naming and structure open in a
  specification so valid solutions do not fail arbitrary constraints.
- **Vacuous test:** A test assertion that passes regardless of whether the
  target behavior actually works.

---

## References

| Work | Core transferable idea | When to reach for it |
| --- | --- | --- |
| Box, G. E. P. (1957). *Evolutionary Operation*. Applied Statistics, 6(2), 81–101. | Interleave live production runs with small bounded improvements before running locked single-factor attribution tests. | Stabilizing an agent harness during early exploratory sweeps without stalling progress. |
| Chillarege et al. (1992). *Orthogonal Defect Classification*. IEEE TSE, 18(11), 943–956. | Classify escaped defects by trigger, origin, and missed verification barrier rather than patching symptoms piecemeal. | Running post-mortems when bugs escape tests into human review. |
| Green & Petre (1996). *Usability Analysis of Visual Programming Environments*. JVLC, 7(2), 131–174. | Evaluate developer tooling on hidden dependencies, viscosity, error-proneness, and premature commitment. | Auditing why a harness or workflow feels brittle for solo maintenance. |
| Cockburn, A. (2005). *Hexagonal Architecture (Ports and Adapters)*. Technical Essay. | Keep core domain logic isolated behind narrow interfaces so outer callers, adapters, and backends swap cleanly. | Separating control surfaces from execution loops and inference backends. |
| Humble & Farley (2010). *Continuous Delivery*. Addison-Wesley. | Decouple behavioral specifications from volatile internals using four-layer Acceptance Test-Driven Development and Protocol Drivers. | Writing held-out suites that permit varied valid implementations. |
| IEEE Std 1012-2016. *System, Software, and Hardware Verification and Validation*. | Preserve technical and organizational independence between builders and verifiers to avoid shared blind spots. | Designing spec-traceability audits and human acceptance gates. |
| Zheng et al. (2023). *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena*. NeurIPS 2023. | Documents position, leniency, and verbosity biases when scoring outputs on coarse numeric scales. | Replacing free-form LLM judge ratings with structured criteria. |
| Levy, Jacoby & Goldberg (2024). *Same Task, More Tokens (`FLenQA`)*. ACL 2024. | Shows reasoning performance degrades as irrelevant surrounding input context grows longer. | Justifying compact context packs and bounded file reads. |
| Shankar et al. (2024). *Who Validates the Validators? (`EvalGen`)*. ACM UIST 2024. | Captures criteria drift when inspecting outputs; bootstrap rubrics against positive and perturbed anchors plus human overrules. | Building and calibrating automated qualitative judges. |
| Yang et al. (2024). *SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering*. NeurIPS 2024. | Demonstrates search, view, and edit affordances drive major agent solve gains independently of base model size. | Fixing high empty-hit or retry rates surfaced by tool friction telemetry. |
| Jaroslawicz et al. (2025). *How Many Instructions Can LLMs Follow at Once? (`IFScale`)*. | Measures rule adherence decaying sharply as simultaneous instruction density climbs in always-on prompts. | Rationing always-on standing rules and adopting progressive disclosure. |
| Anthropic Engineering (2026). Rajasekaran (*Harness design for long-running apps*) & Carlini (*Parallel multi-agent compiler build*). | Separate generators from independent rendered-app evaluators; keep tool outputs terse; use differential testing against golden references. | Architecting autonomous multi-agent coding and evaluation loops. |
| Macke, Gedon & Wahl (2026). *Teaching AI to build scientific models*. ELLIS Institute Tübingen. | Surface evaluation misleads unless confounding variables and simpler alternative explanations are ruled out systematically. | Designing clean single-variable benchmarks and failure taxonomies. |
