# 02: The agent searches the documents by keyword

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 3, 4 (Passages and the keyword index in the SQLite file; the one interface), 5 (keyword search), 7 · **Acceptance criteria:** 6 (in part), 17

**What to build:** The agent can read the team's documents. The runtime splits each document into Passages at every heading and keeps them, with a keyword index, in its one SQLite file. With Knowledge search switched on, the LLM is offered one extra step, `search_knowledge`, decides when to search, and is given the Passages that match. This Ticket makes the path work with keyword search alone; reporting the sources, search by meaning and the recency rule follow.

**Blocked by:** 01 (The Knowledge document format, and a wrong document stops the runtime); Spec C1, Ticket 06 (Turn records and the details the runtime reports). It needs the loop of LLM calls with steps of Spec C3, decision 1: it reuses the loop when Spec C3, Ticket 01 (The runtime offers Tools to the LLM and calls them) is built, and builds it as that decision describes when it is not.

**Status:** ready-for-agent

- [ ] A document is split at every Markdown heading, of any level. Each Passage keeps the headings above it. Text before the first heading is a Passage of its own, under the document's title. A Passage with a heading and no text is dropped.
- [ ] Each Passage is tagged with its document, Subject, type, language, valid-from date and company.
- [ ] Nothing is taken out of a document's text: a Passage whose file holds an HTML comment gives the LLM the comment's text (criterion 17).
- [ ] Passages and the keyword index (FTS5) are kept in the runtime's one SQLite file, next to the Turn records.
- [ ] Passages of documents that were deleted from the folder are removed at the next start.
- [ ] Knowledge search sits behind one small interface: read documents in, and search. The turn logic knows only that interface.
- [ ] With the Skill switched on, the LLM is offered `search_knowledge` with one argument, the question, in any language. It may search more than once in a turn, within the round and time limits of Spec C3, decision 1.
- [ ] A search returns at most 5 Passages. Punctuation in the question that the keyword index would read as commands is removed first.
- [ ] A Passage that holds an exact product name is found by that name, with keyword search alone (criterion 6, in part).
- [ ] The step gives the LLM each Passage with its text, document title, document type, language and valid-from date. When no Passage is found, the LLM gets: `No passage found. The documents do not cover this.`
- [ ] The start-up notice that Knowledge search is not built yet is gone.
- [ ] The tests send turns to `POST /turn` with the Fake LLM scripted to search, and read what the Fake LLM was given. They do not look at the SQLite tables. The Passage splitter gets unit tests of its own.
