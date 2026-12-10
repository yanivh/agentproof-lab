# 01: `agentproof report` writes a self-contained page with the Run's identity

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 1 (`agentproof report`), 2, 3, 4, 11 · **Acceptance criteria:** 2, 3, 6 (the version), 9, 10

**What to build:** A Quality reviewer opens one HTML file, from an email, with nothing installed, and knows at once which Run it describes. `agentproof report <Run file>` builds the Run report from a Run file and writes it next to that file. This Ticket delivers the page itself and its header: the Agent version with a "confirmed" or "unconfirmed" badge, the Scenario set, the models and the cost. The file is self-contained, has no JavaScript, and writes every piece of text from the Run as text, never as HTML. The page is put together from separate sections in a fixed order, so the later Tickets each add one.

**Blocked by:** Spec C6, Ticket 09 (The cost of a Run, and the cost ceiling).

**Status:** ready-for-agent

- [ ] `agentproof report` on a hand-made Run file writes the report next to it, with the same name and the ending `.html`, with no agent running and no LLM call (criterion 2).
- [ ] A Run file that fails its schema check gives a readable error and no report. The Run file is not changed when a report is written.
- [ ] The file contains no `<script>` element, no event-handler attribute and no address that loads something from the network. Its styles are inside the file (criterion 3).
- [ ] An agent message that contains `<script>alert(1)</script>` appears as those characters (criterion 9). The same holds for caller lines, Tool results, Passages, reasons and the Agent version.
- [ ] The header shows the Agent version, the agent's Base address, the Scenario set's name and version, the Judge model and prompt version, the Simulated caller model, the date and the time the Run took, the harness version, and the cost in total and by role (criterion 10).
- [ ] An unconfirmed version carries the badge "unconfirmed" and the sentence of decision 4 (criterion 6, in part). A role whose cost was not reported says "not reported".
- [ ] The cost by role is shown as the mockup's thin bar with the figures beside it.
- [ ] Light mode only. The page prints sensibly.
- [ ] The page is put together from separate sections in a fixed order, so that a further section can be added without changing the existing ones.
- [ ] The tests give the report small, synthetic, hand-made Run files kept with the tests, among them one with hostile text and one from an agent without details. They read the HTML as a document and do not compare the whole page with a stored copy.
