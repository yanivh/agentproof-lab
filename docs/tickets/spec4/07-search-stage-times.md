# 07: The time of every search stage is recorded

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 9 (`timings`, and what the Turn record stores for every search) · **Acceptance criteria:** 9 (the stage times)

**What to build:** An Agent engineer can explain an answer afterwards and judge what a search costs in time. For every search the Turn record stores the question and the time of each stage. `details.timings` gains the total search time. No time limit is enforced in MVP 1; the figures are there so that the 300 ms budget for voice can be judged before MVP 2.

**Blocked by:** 05 (Recency is enforced in code, by Subject).

**Status:** ready-for-agent

- [ ] After a turn with a search, the Turn record holds, for every search of the turn: the question, and the time of embedding the question, of keyword search, of search by meaning, of merging and of filtering (criterion 9).
- [ ] `details.timings` carries the total search time of the turn, next to `total_ms`.
- [ ] A turn with two searches stores both.
- [ ] A turn without a search stores no search.
- [ ] Timings are stored by stage name, as in Spec C1, with no new table for a new stage.
- [ ] The tests send turns to `POST /turn` with the Fake LLM and the stand-in embedding model, then read the answers and the Turn records.
