# 03: The sources of each answer are reported, and the Skill brings its guidance

**Spec:** C4 — Knowledge search (`docs/specs/C4-knowledge-search.md`) · **Implementation Decisions:** 8, 9 (`sources`) · **Acceptance criteria:** 9 (the sources half), 10, 14

**What to build:** An Agent engineer sees which Passages the agent was given, and a Caller gets answers that come from the documents. The Passages the LLM was given in a turn are reported as `details.sources` and stored in the Turn record. The Knowledge search Skill adds its guidance to the prompt, which tells the LLM to search before it states a fact and to name the document. An agent without Knowledge search behaves as before.

**Blocked by:** 02 (The agent searches the documents by keyword).

**Status:** ready-for-agent

- [ ] After a turn with a search, `details.sources` and the Turn record hold the Passages given to the LLM, without repeats, each with `document` (the file's path inside the documents folder), `title`, `passage`, `valid_from`, `subject`, `language` and `heading` (criterion 9, in part).
- [ ] A turn in which the LLM did not search reports empty source lists, not missing fields (criterion 10).
- [ ] The Skill's guidance of decision 8 stands in the prompt after the Fixed prompt text and before the body of the Agent definition. `--show-prompt` shows it.
- [ ] An Agent definition without Knowledge search behaves as before: its `/turn` tests pass unchanged, and its prompt holds no guidance of the Skill (criterion 14).
- [ ] No field is added to the Adapter schema.
- [ ] The tests send turns to `POST /turn` with the Fake LLM scripted to search, then read the answers and the Turn records.
