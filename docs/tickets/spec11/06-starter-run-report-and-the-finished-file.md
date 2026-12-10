# 06: The starter Run report is attached, and every failure is understood

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 4 (the Run of the starter Scenarios); Further Notes · **Acceptance criteria:** 9

**What to build:** The starter Scenarios are the lasting check on the Kiezstrom agent. After the checks by hand, the Run report of the starter Scenarios against the Kiezstrom agent is attached to the PR, and every failure in it is understood and noted. It is the same Run as criterion 7 of Spec C8. C11 does not require every Scenario to pass. This Ticket closes C11 and updates the documents that say so.

**Blocked by:** 04 (The checks by hand in the text chat), 05 (The Agent definition template); Spec C8, Ticket 06 (The first full Run of the starter set against the Kiezstrom agent).

**Status:** ready-for-human

- [ ] The PR holds the notes of the checks by hand and a Run report of the starter Scenarios (criterion 9).
- [ ] Every failed Scenario of that Run is noted with its cause: the prompt, a Skill, a Tool, a document or the Scenario.
- [ ] A failure with a cause outside the prompt is raised against its own Change, not worked around in the prompt. C11 does not require every Scenario to pass.
- [ ] ADR-0005's example is brought in line with the finished file, with a dated line.
- [ ] `docs/roadmap.md` shows the Status of C11, and `README.md` is corrected if it quotes the definition.
