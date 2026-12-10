# 08: Conversations in parallel, and LLM calls tried again

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 4 · **Acceptance criteria:** 13

**What to build:** A Run of many Scenarios finishes in reasonable time and survives a provider that limits requests. Up to 4 conversations run at the same time, or the number in the Harness configuration. A failed call to the Simulated caller's or the Judge's LLM is tried again. A turn to the agent is never sent twice.

**Blocked by:** 07 (One overall result per Scenario, and what `agentproof run` prints).

**Status:** ready-for-agent

- [ ] Up to 4 conversations run at the same time, or the number in the Harness configuration.
- [ ] The order of Scenarios in the Run file stays the order of the Scenario set, whatever order they finished in.
- [ ] A call to the Simulated caller's or the Judge's LLM that fails because the provider limits requests, is overloaded or times out is tried again, up to 5 times, waiting longer each time.
- [ ] When the Fake LLM answers "too many requests" twice and then normally, the Run finishes and the agent received each turn once (criterion 13).
- [ ] When an LLM call fails for good during a conversation, the Scenario's result is "error" and its Stop rule is `error`.
- [ ] When the Judge fails for good, the Judge's scores are "not checked" with a reason that says the Judge could not score, and the Rule checks still count.
- [ ] The tests run `agentproof run` against the Scripted agent, which counts the turns it received.
