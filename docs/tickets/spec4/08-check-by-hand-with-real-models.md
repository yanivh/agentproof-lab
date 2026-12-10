# 08: The check by hand with real models

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 5 (no language filter), 6; Testing Decisions; Further Notes · **Acceptance criteria:** 8, 15 (both by hand)

**What to build:** Knowledge search is checked once with a real embedding model and a real LLM, before C4 is called done: a question in German finds an English Passage, and the agent states the current price and names the current sheet. This Ticket closes C4 and updates the documents that say so.

**Blocked by:** 06 (Subject warnings, and the check-only start), 07 (The time of every search stage is recorded); Spec C1, Ticket 10 (`docker compose up` and the first real Run).

**Status:** ready-for-agent

- [ ] By hand, with a real embedding model: a German question finds a Passage that exists only in English (criterion 8).
- [ ] By hand, with a real LLM, on test documents with a 2025 and a 2026 sheet: asked the price of "KiezStrom Basis", the agent states the 2026 price and names the 2026 sheet (criterion 15).
- [ ] Every test of Spec C1, and of Spec C3 if it is built, still passes.
- [ ] ADR-0008 gets a dated line: the header fields of a Knowledge document; a future-dated document is not returned in MVP 1; two documents that tie stop the runtime.
- [ ] `docs/roadmap.md` shows the Status of C4, and Spec C1 gets a dated line that the source fields are now filled.
