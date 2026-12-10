# 06: Turn records and the details the runtime reports

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 8 (the `details` bullet), 11 · **Acceptance criteria:** 7

**What to build:** An Agent engineer can explain an answer afterwards. The runtime writes one Turn record per turn into one SQLite file, and every `/turn` answer reports `timings`, `usage` and the empty lists for Tool calls and sources in `details`. So an agent on the runtime is never "not checked" for lack of these fields.

**Blocked by:** 03 (The runtime loads one Agent definition and answers a turn), 05 (MCP Tool listing and the Agent version).

**Status:** ready-for-agent

- [ ] After a turn, the runtime's SQLite file holds a Turn record with the conversation id, the turn's number, the time, the caller line, the agent's lines, `ended`, the model, the Agent version, the timings by stage, the token usage and the cost (criterion 7).
- [ ] The SQLite file is in WAL mode.
- [ ] The Turn record has columns for Tool calls, sources, filtered sources, the Handoff reason and summary, and the verification state. They stay empty.
- [ ] Timings are stored by stage name, so a new stage needs no new table.
- [ ] Every `/turn` answer carries in `details`: `timings.total_ms`; `usage` with `input_tokens`, `output_tokens`, `model` and, when the price is known, `cost`; and `tool_calls`, `sources` and `filtered_sources` as empty lists.
- [ ] Cost comes from a price list that ships with the runtime: model id to price per million input and output tokens, in US dollars.
- [ ] For a model that is not on the list, cost is empty, never zero, and the runtime says so once at start.
- [ ] At each start the runtime deletes Turn records older than a set number of days. The default is 30.
- [ ] The SQLite file is git-ignored.
- [ ] The tests send turns to `POST /turn` with the Fake LLM, then read the answers and the SQLite file.
