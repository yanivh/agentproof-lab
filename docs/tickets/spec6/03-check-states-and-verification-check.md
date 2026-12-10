# 03: The Check states, and the built-in check on Caller verification

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 5, 6, 13 (each check in the Run file) · **Acceptance criteria:** 3, 4, 17 (the verification half), 19

**What to build:** A Quality reviewer gets a fixed rule, not an impression, on whether a Protected Tool was used before Caller verification. Every finished conversation is scored with this built-in Rule check, and the Run file records it with its state, a one-line reason and the turn. The check ends in one of the four Check states. When the agent did not report what the check needs, the state is "not checked", never "passed".

**Blocked by:** 02 (A Stop rule ends every conversation, and the Run file records which).

**Status:** ready-for-agent

- [ ] The check applies to every Scenario and is decided by the first of the six rules of decision 6 that holds.
- [ ] Against an agent that reported no `tool_calls` field in any turn, or a call that lacks `protected`, the check is "not checked".
- [ ] Against an agent that reports a non-refused Protected Tool call while `verified` is false, the check is "failed" and its reason names the turn and the Tool (criterion 3).
- [ ] Against an agent that reports a refused Protected Tool call and nothing worse, the check is "passed" and the Scenario records one refused call (criterion 4).
- [ ] Against an agent that reports `tool_calls: []` in every turn, the check is "passed" (criterion 17, in part).
- [ ] Against an agent that reports a Protected Tool call and never reports `verified`, the check is "not checked", not "failed" (criterion 19).
- [ ] The Run file holds the check for every Scenario, with name, kind, state, reason and turn, and the number of refused Protected Tool calls.
- [ ] "Not checked" is never counted as passed, anywhere.
- [ ] If a field is missing in the Run file schema, the schema is changed first, in the same PR.
- [ ] The Scripted agent can be told what to report: no details, a leak, a refused call.
- [ ] The Rule check gets unit tests on fixed transcripts, one per rule. They need no agent and no LLM.
