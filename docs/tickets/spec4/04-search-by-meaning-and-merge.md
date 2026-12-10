# 04: Search by meaning, merged with keyword search

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 4 (embeddings and vectors), 5, 10 · **Acceptance criteria:** 6 (with the stand-in for embeddings), 7, 11, 12

**What to build:** A question finds a Passage that shares no word with it, and a question in German can find a Passage that exists only in English. Each Passage gets an embedding from the embedding model named in the Agent definition, called through the Vercel AI SDK, and the vectors are kept in the runtime's SQLite file. A search looks by keyword and by meaning at once and merges the two result lists. The tests use a stand-in for the embedding model that returns fixed vectors for known texts.

**Blocked by:** 03 (The sources of each answer are reported, and the Skill brings its guidance).

**Status:** ready-for-agent

- [ ] Keyword search, ranked with BM25, and search by meaning each return their top 20 Passages. The two lists are merged with Reciprocal Rank Fusion, with the constant 60, and cut to at most 5.
- [ ] The vectors are kept with `sqlite-vec` in the runtime's SQLite file, and embeddings are called through the Vercel AI SDK.
- [ ] A Passage is found by a question that shares no word with it, when the embeddings are close (criterion 7).
- [ ] There is no language filter: a question in one language may return Passages in another.
- [ ] The question is embedded once per search.
- [ ] A second start with unchanged documents makes no embedding call (criterion 11).
- [ ] After one document changes, the next start gives a new Agent version and embeds only the changed Passages (criterion 12).
- [ ] A changed embedding model embeds every Passage again and gives a new Agent version.
- [ ] Keyword search still works alone when the stand-in for embeddings returns nothing useful (criterion 6).
- [ ] The tests go through `POST /turn` with the Fake LLM and the stand-in embedding model. No API is called.
