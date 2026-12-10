# 09: The cost of a Run, and the cost ceiling

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 11, 12 (the cost line), 13 (per Run) · **Acceptance criteria:** 12, 14

**What to build:** A mistake does not run up a large bill. The harness records the cost of every Simulated caller and Judge call in US dollars, and the agent's cost when the agent reports it. The Run file holds the cost by role and in total. An optional cost ceiling in the Harness configuration stops a Run that gets too expensive.

**Blocked by:** 08 (Conversations in parallel, and LLM calls tried again).

**Status:** ready-for-agent

- [ ] The cost of every Simulated caller and Judge call is recorded as LiteLLM reports it, in US dollars.
- [ ] The agent's cost is added when the agent reports `usage.cost`. Otherwise it is recorded as not reported, never as zero.
- [ ] The Run file records the Judge model, the Judge prompt version, the temperatures, the Simulated caller model and instruction version, the harness version and the cost by role and in total (criterion 12).
- [ ] At the end, `agentproof run` prints the cost.
- [ ] The cost ceiling is off by default.
- [ ] With a cost ceiling that the first conversations pass, no new conversation starts; the running ones finish and are scored; the rest are "not run" (criterion 14).
- [ ] The Run file says the Run was stopped by the cost ceiling, and the exit code is 1 (criterion 14).
- [ ] If a field is missing in the Run file schema, the schema is changed first, in the same PR.
- [ ] The tests run `agentproof run` against the Scripted agent with a Fake LLM that reports a cost per call.
