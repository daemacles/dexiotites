<!-- [Jim] this is an example comment of feedback Jim will put into LEARNINGS.md. Do not delete this line. When asked to address comments in this file, reply with your own comment just below it with `DONE [optional explanation]` and I will manage comment deletion. -->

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

**Pair outcome specs with thin testability contracts.** Pure black-box grading
over unstructured terminal or interface output pushes verifiers into fragile
byte scraping and heuristic fallbacks. Adding new fallback patches after every
edge case triggers an epicycle loop that balloons test code without improving
signal. Require a minimal inspection seam such as semantic interface attributes,
a seed flag, or a structured state dump alongside outcome rules. This minimal
seam forms a testability contract that keeps verification deterministic while
preserving design freedom.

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
- **L27:** Pair outcome specifications with a thin testability contract such as
  semantic hooks or a seed flag so black-box checks avoid fragile scraping.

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

**Enforce stopping brakes and subprocess isolation mechanically.** Prompt-only
stopping rules produce uneven compliance and let models spin past green checks
into secondary context loss and turn-limit aborts. Lock tight remaining turn
budgets once smoke checks pass cleanly, interrupt multi-thousand-token stalls
that emit zero edits, and terminate timed-out worker runs by process group.
Session-level reaping ensures orphaned compiler trees never linger after a
timeout.

**Monitor semantic drift with a two-tier encoder screen.** Turn-to-turn cosine
similarity across reasoning steps measures semantic drift, distinguishing phase
shifts from repetitive spinning. Embed each completed step on CPU with a fast
static token-bag encoder using zero accelerator memory to spot stalled windows
early. Escalate only sustained similarity spikes past long context bounds to a
deeper contextual encoder.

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
- **L28:** Enforce post-pass turn limits, runaway-turn cutoffs, and subprocess
  session isolation mechanically instead of relying on prompt nudges alone.
- **L29:** Screen turn-to-turn semantic drift with a fast static token-bag
  encoder before escalating suspected loops to a heavier contextual encoder.

---

## 3. Verification, independent review, and qualitative judging

This section applies to Level 1, Level 2, and Level 3 workflows.

**Let automated checks decide, and guard tests like production code.** An agent
declaring completion means nothing until objective checks pass. Acceptance tests
must satisfy project linters and must be proved passable by a clean reference
solution. Keep helper verification scripts in standalone linted files instead of
raw multiline strings where static analysis cannot inspect them. Verify new
regression checks with mutation testing by breaking the guarded behavior first
and watching the new test fail, because a vacuous test passes regardless of real
behavior.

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
three places at once. Counter this common-mode bias with independent
verification and validation, or IV&V, run from a clean context with zero author
history. Pair pre-execution audits with occasional cold-read audits from
repository files alone to expose stale docs and unenforced invariants. Require
exploratory user acceptance testing, or UAT, by a human before certifying
interactive UX, preserving separation of duties.

**Validate graders with meta-test suites and stamp revisions.** Build a
meta-test suite for every hidden grader by running synthetic positive variants
that must pass alongside negative mutants carrying single faults that must fail
for the right reason. Stamp the exact grader commit hash onto every run record
so mixed revisions trigger drift alerts rather than skewing comparisons. When
several distinct profiles pass visible smoke checks yet fail the same hidden
task, audit the grader before blaming model capability.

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

**Build bottom-up trace taxonomies and guard against censoring bias.** Derive
qualitative trace buckets directly from blinded samples via grounded theory into
a mutually exclusive and collectively exhaustive, or MECE, taxonomy rather than
preset guesses. Verify dual-rater agreement on unseen samples with
chance-corrected Cohen's kappa before scaling across full corpora. Verify every
cited excerpt verbatim, and report early timeouts separately so censoring bias
never makes truncated failed runs appear falsely frugal.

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
- **L30:** Validate held-out graders with positive variants and negative
  mutants, and stamp grader revisions onto run records to expose drift.
- **L31:** Derive trace taxonomies bottom-up into MECE buckets, verify blinded
  agreement with Cohen's kappa, and guard against censoring bias from early
  aborts.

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

**Resist heroic compliance and ratcheting without retirement.** Agents exhibit
heroic compliance when they stack brittle workarounds around a bad seam instead
of questioning the seam itself. Adding permanent checks after every escape
without pruning duplicates creates ratcheting without retirement and slows
iteration. Prove minimal workflows across two unlike domains before building
shared harness machinery. Retire redundant verification passes whenever stronger
gates replace them cleanly.

**Check cheap surrogates by matrix concordance and draw honest log plots.**
Lightweight surrogate encoders often shift raw cosine scales relative to a
deeper reference model. Measure correlation across all unique off-diagonal
pairs using a Mantel test, also called matrix concordance, to confirm preserved
neighborhood rankings. Plot multi-decade metrics as dots along a logarithmic
axis, called a Cleveland dot plot, instead of filled bars from zero. Keeping
logarithmic axes bar-free prevents area distortion across wide magnitude spans.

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
- **L32:** Push back on mismatched seams instead of layering heroic workarounds,
  and retire redundant verification passes whenever new barriers land.
- **L33:** Validate surrogate encoders by matrix concordance across off-diagonal
  pairs instead of raw score equality, and plot multi-decade metrics as
  log-scale dot plots.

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
models that finish cleanly. Internal thinking spend follows a steep Pareto tail
where a few stalled or drafting turns dominate wall time, separating token
economy from decode speed. Rank local routes by minutes until a passing check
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

**Align host NUMA policy and accelerator topology before benchmarking.** On
multi-socket hosts, default first-touch NUMA allocation packs arenas onto one
socket, while kernel migration called AutoNUMA balancing moves pinned pages.
Desktop power profiles can mask powersave CPU governors, and asymmetric tensor
splits trigger straggler throttling while unused vision encoders consume card
memory. Verify kernel governors directly, interleave or pin memory per socket,
run short layout probes before long sweeps, and drop unused encoders on
text-only runs. Account for elastic versus static KV allocation, quantized
caches, context rot, and prefix-cache invalidation when raising context
ceilings.

**Enforce model-card prompt prefixes and canary parity on raw endpoints.**
Direct inference servers bypass client wrappers that automatically prepend
trained task prefixes to inputs. Unprefixed text triggers prompt-template
mismatch, pushing short inputs out of distribution and widening quantization
drift between CPU and accelerators. Inject required model-card prefixes inside
every raw serving adapter, and confirm cross-device parity on canary inputs
before running comparisons.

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
- **L34:** Align NUMA memory policy, verify kernel CPU governors, run short
  layout probes before long sweeps, and drop unused encoders on text-only runs.
- **L35:** Inject required model-card prompt prefixes inside raw serving
  wrappers and verify cross-device canary parity before trusting outputs.

---

## 6. Common failure modes at a glance

<!-- [Jim] Convert table so each row becomes a paragraph. The table format is hard to read in portrait layout and implies a limit on descriptive text. Example:

*Failure mode:* Setup fault disguised as model failure
*How it hides:* ...
*Root cause:* ...
*Countermeasure:* ..

Give a similar treatment to section 7.'s table below
-->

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
| **Black-box grading epicycle loop** | Verifier heuristics and regexes grow faster than app code | Outcome spec leaves seams unstructured without a thin testability hook | Require minimal semantic attributes, seed flags, or state dumps up front |
| **Grader revision drift** | Cross-run pass rates shift silently on the same task | Held-out suites change mid-sweep without immutable run stamps | Stamp grader commit revisions per run and alert on mixed baselines |
| **Post-pass spin & orphaned child loops** | Runs stall after passing smoke or leave live build processes | Prompt-only stopping rules lack turn brakes and process-group reaping | Lock tight post-pass turn caps, zero-edit brakes, and isolated sessions |
| **Prompt-template mismatch on raw endpoints** | Cross-device parity breaks on short sequences without errors | Raw API calls omit trained task prefixes from model-card configs | Inject required default prefixes in adapters and run cross-device canaries |
| **Silent OS & NUMA serving throttling** | Fast accelerators deliver a fraction of expected decode speed | Unpinned NUMA arenas, active migration, powersave CPU, or tensor asymmetry | Verify kernel CPU governors, align NUMA memory, and run short layout probes |
| **Censoring distortion in trace audits** | Failing runs appear shorter or calmer in aggregate token counts | Early wall timeouts truncate hard turns and drop missing token telemetry | Report abort rates separately and weight comparisons against early timeouts |

---

## 7. Patterns that help and patterns that hinder

| Area | What helps | What hinders |
| --- | --- | --- |
| **Specifications & truth** | Present-tense docs-as-code in Git, outcome specs with thin testability seams, approved snapshots of collaborative docs | Specs turning into dated diaries, rigid structural prescriptions, chat-only decisions, unstructured black-box epicycle loops |
| **Context & rules** | Compact interface-only context packs, offline runtime dependency docs, rationed progressive disclosure | Dumping full repos, telegraphic compressed rules, unbounded reactive prompt guardrails, heroic compliance workarounds |
| **Tools & telemetry** | Deterministic ACI code fixes, indexed/closest-match miss hints, friction logging on passing runs, mechanical stopping brakes, two-tier semantic drift screens | Bare empty-hit responses, fixing tool flaws in prompt prose, auditing only failed runs, prompt-only stopping rules |
| **Verification & judging** | Mutation checks on new tests, standalone linted test scripts, positive-and-negative meta-tests, clean-context IV&V, human UAT, grounded MECE coding with kappa | Trusting agent claims, visible-only grading, mocked judge calibration, raw string-embedded scripts, unversioned oracle edits |
| **Experimentation & scope** | Separating EVOP shakedown from frozen OFAT runs, Mantel surrogate validation, log-scale dot plots, retiring redundant gates | Changing many factors during attribution, open-ended zero-defect exit gates, N=1 over-generalization, ratcheting without retirement |
| **Collaboration & serving** | Decision-ready human updates, dedicated execution vs audit sessions, kernel-verified NUMA/governor tuning, prefix-enforcing wrappers, wire probes | Multi-concern mega-sessions, concurrent servers competing on memory bandwidth, judging raw tokens/sec, unprefixed raw API calls |

---

## 8. Glossary of terms of art

- **Agent-computer interface, or ACI:** Tool schemas, search matching, file
  views, and error affordances shaping how an agent interacts with an
  environment.
- **AutoNUMA balancing:** Operating-system kernel migration that shifts memory
  pages across sockets over time and can undo explicit engine placement.
- **Behaviorally anchored rating scales, or BARS:** Evaluation rubrics pairing
  discrete quality levels with concrete observable pass and fail behaviors.
- **Bounded-context task slicing:** Confining each ticket to one cohesive module
  with explicit writable, read-only, and forbidden paths.
- **Censoring bias:** Scoring distortion that arises when early timeouts remove
  hard late-turn failures or drop metrics from incomplete runs.
- **Check facade:** One checked-in repository command running all linters,
  tests, and static invariants together so no gate relies on memory.
- **Cleveland dot plot:** Chart plotting point markers along a logarithmic or
  linear axis instead of bars so multi-decade comparisons avoid area distortion.
- **Cohen's kappa:** Chance-corrected inter-rater agreement statistic accounting
  for accidental category matches on skewed qualitative corpora.
- **Cold-read audit:** Reviewing a project from checked-in files alone with zero
  prior session history to expose stale docs and hidden assumptions.
- **Common-mode bias:** Shared blind spot arising when one author writes both a
  reference implementation and its tests using matching unstated assumptions.
- **Compensated failure, or masked defect:** A tool or harness flaw hidden
  behind green pass results because capable models route around it cleanly.
- **Concrete counter-anchor:** A named dissimilar project used to verify that
  reusable guidelines do not smuggle in source-project assumptions.
- **Context pack:** Token-bounded task bundle combining target requirements,
  extracted public interfaces, visible check commands, and path limits.
- **Context rot:** Progressive reasoning and retrieval decay as long noisy
  tool histories accumulate inside a model's context window.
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
- **Elastic versus static KV allocation:** Virtual-memory cache pools that grow
  physical slots with live tokens versus fixed startup buffers reserving peak
  slots.
- **Epicycle loop:** Patching brittle heuristic tests with ever more fallback
  code, where each fix exposes new assumptions needing another workaround.
- **Evolutionary operation, or EVOP, versus OFAT:** Shipping bounded harness
  fixes between exploratory runs versus freezing all other factors for clean
  attribution.
- **Evidence-first judging:** Requiring cited code lines or captured renders in
  structured output before an evaluator emits quality scores.
- **Exploratory user acceptance testing, or UAT:** Hands-on human testing of
  real feel, usability, and polish separated from automated pipelines.
- **First-pass yield versus Pass at k:** Comparing clean attempt-one pass rates
  against recovery rates that allow visible-feedback retries.
- **First-touch NUMA allocation:** Operating-system memory rule placing newly
  faulted pages on the socket of the allocating thread rather than striping
  across sockets.
- **Grounded theory:** Deriving coding taxonomies bottom-up from raw observed
  samples instead of imposing pre-conceived categories from memory.
- **Heroic compliance:** Engineering elaborate workarounds around an unsuitable
  seam instead of pushing back to fix the underlying interface contract.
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
- **Mantel test, or matrix concordance:** Correlation across all unique
  off-diagonal pairs of two similarity matrices checking whether relative
  rankings match.
- **MECE taxonomy:** Mutually exclusive and collectively exhaustive bucket set
  leaving zero overlap between labels and near-zero unclassified remainder.
- **Meta-test suite:** Verification harness testing the grader itself with both
  compliant perturbations and single-fault mutants.
- **Mutation testing:** Deliberately breaking target code or constraints to
  confirm that a new check fails before trusting its green runs.
- **Negative-result affordance:** Designing zero-hit or miss responses to show
  indexed packages or nearby lines rather than bare failure strings.
- **Orthogonal defect classification, or ODC:** Classifying escaped faults by
  injection origin, trigger, and missed verification barrier.
- **Perturbation anchors:** Deliberately broken positive-versus-negative
  examples used to calibrate qualitative judges against known failure modes.
- **Positive variant and negative mutant:** Synthetic meta-test pair where a
  valid variation must pass all checks while an injected defect must fail
  cleanly.
- **Prefix-cache invalidation:** Editing or omitting earlier conversation tokens
  mid-run, forcing full prompt reprocessing instead of reusing cached states.
- **Progressive disclosure versus telegraphic compression:** Loading small
  self-sufficient core rules with read triggers versus cramming cryptic
  pointers.
- **Prompt-template mismatch:** Calling raw inference servers without trained
  task prefixes, pushing activations out of calibrated quantization ranges.
- **Protocol driver:** Black-box test adapter exercising external actions such
  as commands or requests rather than internal implementation names.
- **Quantization:** Storing neural weights in fewer bits per parameter to trade
  memory footprint and throughput against complex reasoning capacity.
- **Ratcheting without retirement:** Appending permanent checks after every bug
  while never pruning redundant steps, slowing iteration speed over time.
- **Repair bigram:** Two-step tool sequence pairing a miss or validation error
  with its recovery call, priced in wasted reasoning tokens and wall seconds.
- **Semantic drift:** Shift in cosine similarity across consecutive reasoning
  steps distinguishing exploratory transitions from repetitive spin loops.
- **Standing-rule lifecycle:** Rationing prompt guardrails to confirmed harness
  bugs, one provisional trial at a time, confirmed or retired on fixed counts.
- **Static token-bag encoder versus contextual encoder:** Subword lookup table
  averaging vectors in linear time versus self-attention networks scaling
  quadratically.
- **Stopping rule:** Quantitative exit criteria specifying sample size, zero
  blocking bugs, friction limits, and deferred low-priority work.
- **Straggler throttling:** Collective wait stall where faster accelerators idle
  at every synchronization point waiting for the slowest device.
- **Survivorship bias in triage:** Studying only failed attempts while ignoring
  wasted work hidden inside passing runs.
- **Testability contract:** Minimal external inspection hook, such as semantic
  attributes or a seed flag, keeping black-box tests deterministic without
  fragile parsing.
- **Under-specification:** Leaving internal naming and structure open in a
  specification so valid solutions do not fail arbitrary constraints.
- **Vacuous test:** A test assertion that passes regardless of whether the
  target behavior actually works.

---

## References

| Work | Core transferable idea | When to reach for it |
| --- | --- | --- |
| Box, G. E. P. (1957). *Evolutionary Operation*. Applied Statistics, 6(2), 81–101. | Interleave live production runs with small bounded improvements before running locked single-factor attribution tests. | Stabilizing an agent harness during early exploratory sweeps without stalling progress. |
| Cohen, J. (1960). *A Coefficient of Agreement for Nominal Scales*. Educational and Psychological Measurement. | Quantifies inter-rater reliability for nominal categories after subtracting chance agreement. | Validating dual-rater agreement when deriving qualitative failure taxonomies. |
| Mantel, N. (1967). *The Detection of Disease Clustering and a Generalized Regression Approach*. Cancer Research. | Tests correlation between off-diagonal entries of two pairwise similarity or distance matrices. | Validating fast surrogate encoders against reference models regardless of score offsets. |
| Glaser, B. G., & Strauss, A. L. (1967). *The Discovery of Grounded Theory*. Aldine. | Builds coding categories inductively from raw observations before locking evaluation rubrics. | Auditing unstructured reasoning or execution traces without imposing premature buckets. |
| Cleveland, W. S., & McGill, R. (1984). *Graphical Perception: Theory, Experimentation, and Application to the Development of Graphical Methods*. Journal of the American Statistical Association. | Ranks human visual decoding accuracy, favoring position along a common scale over bar length on distorted baselines. | Plotting multi-decade timings cleanly with log-scale Cleveland dot plots. |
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
