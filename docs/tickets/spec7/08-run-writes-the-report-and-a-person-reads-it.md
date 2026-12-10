# 08: `agentproof run` writes the report, and a person reads it

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 1 (`agentproof run`), 12 (the mockup README); Testing Decisions; Further Notes · **Acceptance criteria:** 1, 3 (network switched off, by hand), 12 (by hand), 14 (by hand)

**What to build:** Every Run ends with a Run report next to its Run file. The finished page is then checked once by hand: with the network switched off, with an accessibility checker and a screen reader, and by a person who has not seen the code. This Ticket closes C7 and updates the documents that say so.

**Blocked by:** 02 (The finding at the top of the page), 05 (The Scenario matrix), 06 (What to look at first), 07 (How each check went).

**Status:** ready-for-agent

- [ ] After `agentproof run`, an HTML file with the Run file's name stands next to it (criterion 1). It is also written when the Run stopped early.
- [ ] The sections stand in this order: the finding and the header, the Scenario matrix, what to look at first, how each check went, all Scenarios as a table, the transcripts.
- [ ] One test runs `agentproof run` against the Scripted agent and finds the report, and `agentproof report` on that Run file writes the same page (criterion 2, in part). Every test of Specs C1 and C6 still passes.
- [ ] `runs/` is git-ignored, so reports are too.
- [ ] The Run file schema, the Adapter and the runtime are unchanged.
- [ ] By hand: the report opens from a local folder with the network switched off and looks the same (criterion 3).
- [ ] By hand: the page is checked once with an accessibility checker in the browser and with a screen reader (criterion 12).
- [ ] By hand: a person who has not seen the code is given the report for a Run with failures and one for an agent without details. From the top of each page they say what went wrong, or what could not be checked, and whether they would let the version ship. The answers are noted in the PR (criterion 14).
- [ ] The Run report mockup's README marks its proposals 1 to 8 and open points as decided, with a pointer to Specs C6 and C7, and notes that the mockup's tooltip script is not in the real report.
- [ ] `docs/roadmap.md` shows the Status of C7.
