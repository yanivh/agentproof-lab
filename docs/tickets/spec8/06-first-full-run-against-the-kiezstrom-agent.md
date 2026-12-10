# 06: The first full Run of the starter set against the Kiezstrom agent

**Spec:** C8 — Starter Scenarios and Scenario template (`docs/specs/C8-starter-scenarios-and-scenario-template.md`) · **Implementation Decisions:** 1, 2, 3; Testing Decisions; Further Notes · **Acceptance criteria:** 3, 7 (by hand)

**What to build:** The 24 starter Scenarios are run once, with real LLMs, against the Kiezstrom agent, and every Scenario gets a result. A reviewer checks that each good outcome can be found in the documents or the mock CRM data. The cost and time of the Run are the first figures for the "< 10 min, < €2" target of MVP 2. This is the same Run as criterion 9 of Spec C11. This Ticket closes C8 and updates the roadmap.

**Blocked by:** 04 (The Scenario template), 05 (The starter set is checked against the mock CRM's facts and expands to 24 Scenarios); Spec C6, Ticket 10 (The check by hand with real LLMs); Spec C7, Ticket 08 (`agentproof run` writes the report, and a person reads it); Spec C11, Ticket 04 (The checks by hand in the text chat).

**Status:** ready-for-agent

- [ ] For every Use case, a reviewer finds each fact of the good outcome in the starter documents or in the mock CRM data for the named customer (criterion 3).
- [ ] By hand, with real LLMs: a full Run of the starter set against the Kiezstrom agent finishes, and every Scenario gets a result (criterion 7).
- [ ] The cost and the time of the Run are noted in the PR.
- [ ] The Run report is kept for Spec C11, Ticket 06. It is not committed.
- [ ] A Scenario that fails because of the Scenario, not the agent, such as a Persona that gives up too early or a `says` text the agent phrases differently, is fixed in the set, and each fix raises the set's version.
- [ ] A fault of the agent is left for Spec C11. The prompt is not tuned here.
- [ ] `docs/roadmap.md` shows the Status of C8.
