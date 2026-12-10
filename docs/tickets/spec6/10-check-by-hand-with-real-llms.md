# 10: The check by hand with real LLMs

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 2, 9; Testing Decisions; Further Notes · **Acceptance criteria:** 16 (by hand)

**What to build:** Simulated callers and the Judge are tried once with real LLMs, before C6 is called done: a small Scenario set is run against the Skeleton agent, and a person reads whether the callers stay in character and the Judge's reasons make sense. This Ticket closes C6 and updates the documents that say so.

**Blocked by:** 09 (The cost of a Run, and the cost ceiling); Spec C1, Ticket 10 (`docker compose up` and the first real Run).

**Status:** ready-for-human

- [ ] By hand, with real LLMs, against the Skeleton agent: a Run of a small Scenario set finishes (criterion 16).
- [ ] The callers write in the right language and in character, and the Judge's reasons read sensibly (criterion 16).
- [ ] The cost of this Run is noted in the PR.
- [ ] Every test of Spec C1 still passes.
- [ ] The Adapter, the runtime and the Scenario set schema are unchanged.
- [ ] ADR-0010 gets a dated line: how `says` and `never_says` compare text, that a refused call does not count as called, and that D7 is covered by `never_says`.
- [ ] ADR-0007 gets a dated line: a check has four states, and a Scenario has an overall result.
- [ ] ADR-0009 gets a dated line: the names of the Stop rules.
- [ ] `docs/roadmap.md` shows the Status of C6, and Spec C1 gets a dated line that the Run file's score fields are now filled.
- [ ] The Run report mockup's README is corrected if a rule of Spec C6 differs from a proposal there.
