# 02: A Stop rule ends every conversation, and the Run file records which

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 2 (the instructions' version), 3 · **Acceptance criteria:** 9 (the Stop rule)

**What to build:** Every conversation ends for a clear reason that an Agent engineer can read afterwards. A conversation ends at the first of six Stop rules, and the Run file records which one. A caller that never gets what it wants cannot run on for ever: `max_turns` stops it.

**Blocked by:** 01 (A Simulated caller plays each expanded Scenario); Spec C1, Ticket 08 (A wrong or late answer is reported with its cause, and the Agent version is checked).

**Status:** ready-for-agent

- [ ] `agent_ended`: the agent returned `ended`.
- [ ] `lines_sent`: for a Use case with fixed caller lines, the last line was sent and answered.
- [ ] `caller_met` or `caller_gave_up`: the Simulated caller said its Intent was met, or clearly will not be. Its last line is still sent only if it has not been sent yet; nothing further follows.
- [ ] `max_turns`: the number of caller lines reached `max_turns`. The conversation stops and records `max_turns` (criterion 9, in part).
- [ ] `error`: an Adapter answer was invalid or late, as in Spec C1.
- [ ] A conversation ends at the first rule that holds, and the Run file records which for every Scenario.
- [ ] The Simulated caller's instructions are one text with a version, and the Run file records the version. Other instructions can be put in its place.
- [ ] If a field is missing in the Run file schema, the schema is changed first, in the same PR.
- [ ] The tests run `agentproof run` against the Scripted agent with a Fake LLM, one test per Stop rule, and read the Run file.
