## Agent-Run Engineering (Specs, Verification, Harnesses)
This project is built or evaluated by agents working from written specs. Two
more guides apply. Read **`docs/AGENTIC-ENGINEERING.md`** before changing a
spec, requirement, task definition, held-out test, judging rubric or the
project's layout. Read **`docs/AGENT-HARNESSES.md`** before changing an agent
tool, the worker loop, a standing prompt rule, run telemetry or a benchmark.
Core rules:
- **Trace everything:** each requirement links up to a goal and down to the
  check that verifies it. Editing a requirement makes everything derived from it
  suspect until it is verified again (`docs/AGENTIC-ENGINEERING.md` §2).
- **Audit before code:** before implementation starts, a fresh context with no
  author history checks the tasks and tests against the spec, quoting the spec
  clause for each verdict (§2.3).
- **Held-out tests stay hidden:** the worker sees only the smoke tests. Every
  held-out assertion traces to a spec clause and can be met by an honest
  implementation (§4.1).
- **Judged criteria:** score on an anchored 0/1/2 scale, with the cited evidence
  written before the score. Never use an unanchored 1 to 10 rating (§4.2).
- **One task, one seam:** a worker task names the files it may write, the
  interfaces it may read and the tests hidden from it (§2.4).
- **Audit the harness first:** before concluding that a model cannot do a task,
  check the sampling settings on the wire, the context limit, the timeouts and
  the tool logs (`docs/AGENT-HARNESSES.md` §1).
- **Fix tools in code:** repair a misleading tool response in the tool, not with
  a new prompt rule. Record the outcome of every tool call, on passing runs as
  well as failing ones (`docs/AGENT-HARNESSES.md` §2, §3).
- **Ration standing rules:** only a harness defect may add a standing prompt
  rule, one provisional rule at a time, confirmed or retired on a fixed number
  of tasks (`docs/AGENT-HARNESSES.md` §4).
