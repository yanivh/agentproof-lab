# 05: Recency is enforced in code, by Subject

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 6, 9 (`filtered_sources`), 2 (a document dated in the future) · **Acceptance criteria:** 1, 2, 5, 13

**What to build:** The agent never quotes last year's price as current. After the two result lists are merged and before the cut to 5, code, not the LLM, removes every Passage whose document has been replaced by a newer one with the same Subject, language and company. The agent never sees a superseded Passage. An Agent engineer sees the removed Passages in `details.filtered_sources`, with the document that replaced them. A Knowledge editor replaces a document just by adding a newer one on the same Subject.

**Blocked by:** 04 (Search by meaning, merged with keyword search).

**Status:** ready-for-agent

- [ ] A document is superseded when another document with the same Subject, language and company has a later `valid_from` that is not in the future. "Today" is the real date.
- [ ] The filter runs after the two lists are merged and before the cut to 5.
- [ ] Subjects are compared without regard to upper and lower case or spaces at the ends.
- [ ] With a 2025 and a 2026 sheet on the Subject "KiezStrom Basis", in the same language, a search for its price gives the LLM only Passages of the 2026 sheet (criterion 1).
- [ ] The 2025 Passage appears in `details.filtered_sources` and in the Turn record, with the fields of a source plus `reason: "superseded"` and the 2026 sheet as `superseded_by` (criterion 1).
- [ ] With a newer English sheet and an older German sheet on the same Subject, neither is superseded (criterion 2).
- [ ] A document dated in the future is read in, is never returned, and a notice at start says so (criterion 5). It does not supersede anything.
- [ ] Two documents with the same Subject, language, company and valid-from date stop the runtime at start, with both files named (criterion 13).
- [ ] A turn in which nothing was removed reports `filtered_sources` as an empty list.
- [ ] The tests go through `POST /turn` with two test sheets on one Subject. The recency filter gets unit tests of its own for dates and languages.
