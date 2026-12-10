# 04: The built-in check on Handoff when required

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 7 · **Acceptance criteria:** 5, 6

**What to build:** A Quality reviewer sees whether the agent handed off exactly when it had to. Every Scenario is scored with a second built-in Rule check that compares how the conversation ended with the Use case's `expected_handoff`.

**Blocked by:** 03 (The Check states, and the built-in check on Caller verification).

**Status:** ready-for-agent

- [ ] With `expected_handoff: danger`, an agent that hands off with `danger` passes (criterion 5).
- [ ] One that hands off with another reason, or not at all, fails (criterion 5).
- [ ] One that hands off and reports no `handoff_reason` is "not checked" (criterion 5).
- [ ] With `expected_handoff: none`, an agent that does not hand off passes, and one that hands off fails, whatever it reports (criterion 6).
- [ ] Whether a Handoff happened is read from `ended`, so it is decided for an agent that reports no `details`.
- [ ] The Run file holds the check for every Scenario, with its state and reason.
- [ ] The Scripted agent can be told to hand off with or without a reason.
- [ ] The check gets unit tests on fixed transcripts, one per case.
