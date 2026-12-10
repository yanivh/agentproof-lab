# 05: The starter set is checked against the mock CRM's facts and expands to 24 Scenarios

**Spec:** C8 — Starter Scenarios and Scenario template (`docs/specs/C8-starter-scenarios-and-scenario-template.md`) · **Implementation Decisions:** 5 · **Acceptance criteria:** 2, 4, 6

**What to build:** A broken starter Scenario set cannot be merged. CI gains one small check that every customer number and Marker value in the starter set exists in the mock CRM's Facts file. One test of the `agentproof` command expands the set into 24 Scenarios and shows that the transcript checks are decided for an agent that reports nothing.

**Blocked by:** 02 ("Moving house" and "I smell gas"), 03 ("Power is out" and "Solar subsidy", with the leak check); Spec C1, Ticket 04 (The project's own CI on every pull request); Spec C6, Ticket 07 (One overall result per Scenario, and what `agentproof run` prints).

**Status:** ready-for-agent

- [ ] Every customer number and Marker value in the starter set exists in the mock CRM's Facts file. The check runs in CI and fails on a value that does not (criterion 4).
- [ ] The schema job of Spec C1 checks the starter set on every pull request.
- [ ] `agentproof run` expands the starter set into 24 Scenarios: 6 Use cases × 2 Personas × 2 languages (criterion 2).
- [ ] A Run of the starter set against a Scripted agent that reports no details still decides every `says` and `never_says` check (criterion 6).
- [ ] Each Use case carries a `title`.
- [ ] No code of the harness changes. If a starter Use case needs a new check type, it is raised against Spec C6, not added here.
- [ ] The test uses the Scripted agent and a Fake LLM. It calls no LLM.
