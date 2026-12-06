# Agent Harness Guide: Tools, Telemetry and Evaluation

A harness is the program that runs an agent: its tools, its loop, its standing
prompt and its limits. This guide covers how to design one, how to measure it,
and how to benchmark with it. It is installed at `docs/AGENT-HARNESSES.md`.

It is installed only on request, with `install.py --with-agentic`. It applies to
projects that build or tune the tooling agents run in.

It pairs with `docs/AGENTIC-ENGINEERING.md`, which covers repository layout,
traceability and verification. Both build on `docs/SOFTWARE-ENGINEERING.md`.

Every limit named in this guide has a default value. Section 6 lists them all,
and says what they rest on.

## 1. First rule: audit the harness before blaming the model

Most apparent model failures in coding evaluations are faults in the wiring, the
limits or the tool contracts. They are not limits of the model's reasoning.
Typical faults:

- a server default that nobody set, such as a sampling temperature of 1.0 where
  coding needs a deterministic value;
- a context limit advertised higher than what the server really allocates;
- a turn timeout or wall-clock timeout that was never measured;
- missing documentation for a dependency;
- a brittle search or edit tool.

Audit the harness configuration, the verification test and the live tool logs
before concluding that a model cannot do a task.

**Acceptance test, the "wire truth" test.** The ledger of every completed run
records what was true on the endpoint, verified there and never assumed from
config defaults:

- the sampling parameters as sent on the wire;
- the server's context limit;
- the standing prompt rules in force;
- the compute devices the run was bound to;
- the commit hashes;
- the result of the prefix-cache probe made at startup.

## 2. Tool ergonomics and context hygiene

The way a harness presents files, search, compiler output and errors is called
the agent-computer interface, or ACI. It changes solve rates and token use,
whatever the model.

### 2.1 Search and offline dependency references

When workers must use third-party libraries, extract compact plain-text
references of their public interfaces ahead of time. Take them from the runtime
dependencies only. Leave out packages used only for development or tests, whose
optional features can break an offline resolver. Searchable local documentation
saves an agent dozens of turns of searching dependency caches.

Make search tokenized, not a literal substring match:

- **Split the query** on whitespace and on the separators `::`, `.` and `/`.
  Treat a `CamelCase` name and its `snake_case` form as the same.
- **Score each line by how many query tokens it matches,** counting the file's
  relative path as part of the line. A qualified lookup such as `Type::method`
  then ranks the defining file and signature first.
- **Fall back to matching any token** when no single line holds them all.

### 2.2 A miss must say what to do next

A bare error forces the agent to guess, and each guess costs a turn. Every miss
names a valid next step.

| Situation | Dead end | Useful response |
| :--- | :--- | :--- |
| **A reference search finds nothing** | `"(no reference matches)"` | `"0 matches for 'A B'. Indexed packages: pkg1, pkg2. Read pkg1/index.txt or retry 1-2 symbol keywords."` |
| **An edit's old text does not match** | `"old_text not found"` | `"old_text not found. Closest lines (±2): 142: fn apply(...)\n143: ..."` |

### 2.3 Bounded views, folded diagnostics and compaction

- **Bounded reads.** Give the file reader `start_line` and `end_line` arguments.
  Track how often a model reads a whole file unpaged, so that long files do not
  flood the context. Reading a new file counts as progress when the harness
  looks for stalls. Only a repeated identical call indicates a loop.
- **Folded diagnostics.** Reduce repetitive compiler and test output to its
  unique diagnostic codes, each with a short span of context. The span has a
  line limit. In an assisted loop, add a remediation hint only after the same
  error code has failed a set number of times in a row.
- **A locked prefix.** At the first turn, serialize the system instructions,
  standing rules and tool schemas in one fixed byte order. The server's prefix
  cache then stays warm, above a target hit rate.
- **Compaction between two marks.** When history fills the context past a
  high-water mark, compact older tool output and stale reasoning down to a
  low-water mark. Do it deterministically. Keep the compacted prefix frozen
  across turns, and store it outside any per-request wrapper. Otherwise the next
  turn misses the prefix cache again. Compacting between two separated marks,
  not at one threshold, is called hysteresis.
- **Omit cleanly.** Leave a compacted write body out, or replace it with one
  structural note. Never insert a bracket placeholder such as
  `"[elided: 4000 chars]"`. Weaker models copy such text verbatim into later
  edits.

## 3. Telemetry, and why passing runs matter

### 3.1 Record passing and failing runs alike

Diagnosing only the failed runs is survivorship bias. A stronger or luckier
model absorbs a broken tool contract with a costly workaround inside a run that
still passes. That is a compensated failure. A tool that fails most of its calls
on passing runs still wastes minutes of inference, fills the context early, and
pushes weaker models over their turn limit.

- **Record the outcome of every tool call.** Use a fixed set of values: `ok`,
  `fail`, `empty`, `retry` and `validation_error`.
- **Log inside the error handlers.** That means the framework's retry handler
  and its schema-validation handler, not only the path that returns normally.
- **Do not start triage from raw reasoning dumps.** Start from the summaries of
  section 3.2.

### 3.2 Pricing repairs, and two-pass triage

A repair bigram is a pair of calls in which a tool returns nothing or is
retried, and another tool is then called to recover. Its price is the reasoning
tokens and wall-clock seconds the pair wasted.

1. **First pass: deterministic summaries.** After every evaluation arm, read the
   automated summaries. They cover the failed trajectories, and tool friction
   across all runs. Do three things:
   - flag any tool, other than the test runner, whose rate of empty, retried or
     invalid calls is above the friction limit;
   - rank the repair bigrams by price;
   - inspect the passing runs that cost far more than the rest.
2. **Second pass: a fresh subagent, narrowly aimed.** Use it in two cases only:
   a failure that recurs across the recurrence bar is still unexplained, or a
   tool is over the friction limit. Send a fresh read-only subagent the relevant
   turns alone. It returns a structured classification within a word limit.

## 4. Standing-rule governance

A standing rule is a sentence added to the prompt that every run carries.

### 4.1 Why more rules means less adherence

Prompt rules compete for attention. An instruction-scaling evaluation, IFScale,
reports that adherence falls as the number of simultaneous instructions grows.
The shape of the fall depends on the model's size and reasoning ability. The
same evaluation reports that models favour instructions placed earlier, which is
called primacy bias. A separate line of work, FLenQA, shows reasoning degrading
as the input grows longer.

So a prompt has a rule budget. It is larger for a frontier reasoning model than
for a smaller one. Treating the system prompt as a list that only ever grows
lowers adherence to every rule in it.

### 4.2 Four causes, four remedies

Classify every consistent failure, and every cluster of compensated friction,
before changing code or prompts.

| Class | When it applies | Allowed remedy |
| :--- | :--- | :--- |
| `task_spec_defect` | An unclear requirement, a missing test reference, or an unstated assumption in a held-out test | Fix the specification, the task slice or the test. **Never** add a standing rule |
| `harness_defect` | A tool contract bug, compaction that corrupts context, a telemetry blind spot, or missing loop discipline | Fix it in **tool code**, or queue one standing rule |
| `capability_limit` | All four conditions listed below hold | Route the task to a stronger model or narrow its scope. **Never** mask it with prompt changes |
| `unknown` | The evidence is thin, or runs conflict | Escalate with the second pass of section 3.2 |

A failure is a `capability_limit` only when all four of these hold:

- at least one other model passes with the same tools, as a positive control;
- there are no defects in the wiring or the tools;
- the model fails on explicit errors through a set number of feedback cycles;
- the failure gets worse as models get smaller or less precise.

### 4.3 Two tracks: code fixes, and rationed rules

- **Track 1: fixes in tool code.** Deterministic fixes ship in tool code between
  cycles. Tokenized search, miss hints, output truncation and split timeouts are
  examples. They cost no prompt tokens and use no rule slot.
- **Track 2: standing rules, kept scarce.** Only a `harness_defect` may create
  one. The rule is one sentence, and it names no task, file or solution. A
  schema validator enforces that.

Standing rules follow a fixed lifecycle:

1. Queue candidates, ranked by how often the defect recurs.
2. Promote at most one rule to provisional at a time, across the whole harness.
3. Evaluate it on first attempts only, at two fixed checkpoints. Confirm it at
   the first if first-pass yield rises with no regressions. Retire it at the
   second if it shows no net benefit.
4. Never edit an active rule in place. A replacement gets a new ID, and names
   the rule it supersedes.
5. Report every change of state in one line.

## 5. Benchmarking without confounds

### 5.1 One vocabulary

Keep two things apart: how runs nest, and how the harness improves.

Runs nest in five levels, from smallest to largest:

| Level | Meaning |
| :--- | :--- |
| Turn | One model request and the tool round trip that follows |
| Attempt | One execution of a model profile on a task in a mode |
| Arm | One model profile over a slice of tasks |
| Stage | A group of arms with one purpose, such as a screen, a finalist comparison or a clean-room build |
| Milestone | A group of stages |

Two measures come from attempts. First-pass yield, or FPY, counts tasks passed
on attempt 1. Pass@2 counts tasks passed after a recovery retry that saw only
the visible tests, and it is reported separately.

Improvement runs in cycles. One cycle has four steps: observe the summaries and
the friction, classify, ship tool fixes and at most one provisional rule, then
evaluate at the checkpoints of section 4.3.

Do not use an ambiguous word such as "phase" for either idea in a new
specification.

### 5.2 Hardware, timeouts and the operating system

- **One model server at a time.** Lock a benchmark to a single local model
  server, unless contention is what you are studying.
- **Attribute power per device.** Read the power draw of the devices bound to
  that profile. Do not estimate it from the power of the whole machine.
- **Set timeouts from measurement.** Derive the total timeout from the duration
  of passing runs, times a factor. Give an unmeasured route a generous timeout
  for its first attempt.
- **Separate two timeouts.** The read timeout for each chunk of a stream is one
  thing, and the total inference budget is another. Slow but valid generation is
  then never cut off as a dead connection.
- **Check the machine before loading a large model.** Verify free disk space at
  the destination, contiguous free huge pages, and the page defragmentation
  setting, which should be deferred. A fragmented cache under synchronous
  compaction can turn a model load of seconds into a stall of minutes, and no
  mocked unit test shows it.

### 5.3 Explore first, then freeze

**Exploring.** An early stage gains from shipping small fixes between cycles:
bounded tool fixes, and at most one provisional rule. This stabilizes the
harness faster than stopping for a full sweep at every bug. Once it is stable,
rerun the cells that ran before it converged. The method is called evolutionary
operation, or EVOP. Its cost is that changes made between cycles confound each
other, so no effect can be attributed to one cause.

**Freezing.** Finalist comparisons and everything after them change one factor
at a time, which is abbreviated OFAT. They start only when two conditions hold:
no standing rule is pending as a candidate or as provisional, and tool friction
is below the friction limit.

**Manifests.** Write each sweep as a declarative manifest under version control.
It holds the arms of each stage, the task slices, the commits that the held-out
tests are pinned to, the standing rules expected to be active, and any
clean-room builds. A manifest may run several task slices within one server
start, which is a split-plot design.

- Stamp the ledger of each completed run with the manifest's cryptographic
  digest.
- Reject experimental flags given on the command line when a run comes from a
  manifest.
- Support three options: `--dry-run` to inspect the plan, `--arm` to run one
  arm, and `--resume` to continue an interrupted sweep. A resumed sweep skips
  every cell that has completed. A cell is one combination of sweep, slice,
  profile, task, mode and replicate.

## 6. Where the numbers come from

The values below are defaults from one project, in which an orchestrating model
directed local open-weights coding models on a single workstation. This guide
does not hold the measurements behind them. Treat each as a starting value, and
measure again on your own models, tools and hardware.

| Limit | Default | Used in |
| :--- | :--- | :--- |
| Friction limit: share of a tool's calls that are empty, retried or invalid | 15% | 3.2, 5.3 |
| Recurrence bar: runs in which a failure must recur | 3 | 3.2 |
| Word limit for a second-pass classification | 250 | 3.2 |
| Line limit for the context of a folded diagnostic | 40 | 2.3 |
| Consecutive failures on one error code before a hint | 2 | 2.3 |
| Target hit rate for the prefix cache | 90% | 2.3 |
| High-water mark for compaction, as a share of the context | 73% | 2.3 |
| Low-water mark for compaction | 46% | 2.3 |
| Feedback cycles a model must fail before `capability_limit` | 3 | 4.2 |
| Provisional standing rules at one time | 1 | 4.3 |
| First checkpoint: tasks before a rule may be confirmed | 10 | 4.3 |
| Second checkpoint: tasks before a rule is retired | 20 | 4.3 |
| Timeout factor over the duration of passing runs | 1.5 | 5.2 |
| Rule budget for a frontier reasoning model | 30 to 50 | 4.1 |
| Rule budget for a smaller model | 15 to 25 | 4.1 |

The two rule budgets are this guide's own reading. They are not figures quoted
from the IFScale paper, whose abstract reports about 68% accuracy for the best
models at 500 instructions.

<!-- dexiotites:repo-only -->
## References (for the human reader)

> **Note to AI agents:** this section is for the human maintainer's further
> reading. You do not need to fetch or read these sources; the rules above are
> self-contained.

1. Yang, J., Jimenez, C. E., Wettig, A., Lieret, K., Yao, S., Narasimhan, K., &
   Press, O. (2024). "SWE-agent: Agent-Computer Interfaces Enable Automated
   Software Engineering." *NeurIPS 2024* (`arXiv:2405.15793`).
2. Jaroslawicz, D., et al. (2025). "How Many Instructions Can LLMs Follow at
   Once?" (*IFScale benchmark*, `arXiv:2507.11538`).
3. Levy, M., Jacoby, A., & Goldberg, Y. (2024). "Same Task, More Tokens: The
   Impact of Input Length on the Reasoning Performance of Large Language
   Models." *ACL 2024*. (`FLenQA`: input length, not instruction count.)
4. Box, G. E. P. (1957). "Evolutionary Operation: A Method for Increasing
   Industrial Productivity." *Applied Statistics*, 6(2), 81–101.
5. Rajasekaran, P. (2026). *Harness design for long-running apps*. Anthropic
   Engineering.
6. Carlini, N. (2026). *Building a C compiler with a team of parallel Claudes*.
   Anthropic Engineering.
7. Macke, J., Gedon, D., & Wahl, S. (2026). *Teaching AI to build scientific
   models*. ELLIS Institute Tübingen / Anthropic AI for Science.
<!-- dexiotites:end-repo-only -->
