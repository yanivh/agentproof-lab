# 05: The MVP 1 demo: a Run report for each Kiezstrom agent

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 7 · **Acceptance criteria:** 4

**What to build:** Two stacks that serve the same company on the same data are compared on the same Scenarios. With real LLMs, the starter Scenarios are run once against the Kiezstrom agent and once against the Sample external agent through the Reference Adapter. The README shows a screenshot of the top section of each Run report, and the time and cost of each Run are written down as the first real figures for the target of MVP 2.

**Blocked by:** Spec C11, Ticket 06 (The starter Run report is attached, and every failure is understood); Spec C10, Ticket 09 (The criteria that wait for the harness: scored Runs, the chat and two Run reports).

**Status:** ready-for-human

- [ ] Both Kiezstrom agents have a Run report on the same starter Scenarios, with the same Scenario set version in the header of each (criterion 4).
- [ ] The two Run reports are kept for the demo and are not committed.
- [ ] The README shows a screenshot of each report's top section, made from these Runs. The screenshots hold synthetic data only.
- [ ] The time and cost of each Run are written into the adoption test note under `docs/`, which this Ticket starts.
- [ ] The rough cost in the README's prerequisites agrees with these figures.
