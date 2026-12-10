# 01: The runtime offers Tools to the LLM and calls them

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 1, 2 (a Protected Tool is refused), 5 (Tools), 6 (`tool_calls` and `timings`) · **Acceptance criteria:** 1 (the refusal), 9, 10 (two servers offering the same Tool name), 11

**What to build:** A runtime agent can look things up. The runtime offers the LLM the Tools of the MCP servers named in the Agent definition and calls them when the LLM asks, several times within one turn if needed. An Agent engineer sees every call in the Turn record and in the Adapter's `details.tool_calls`. An agent without Tools behaves as in C1.

**Blocked by:** Spec C1, Ticket 05 (MCP Tool listing and the Agent version) and Ticket 06 (Turn records and the details the runtime reports).

**Status:** ready-for-agent

- [ ] The Tools listed at start are offered to the LLM with their names, descriptions and argument schemas.
- [ ] When the Fake LLM asks for a Tool that is not protected, such as `report_outage`, the stand-in MCP server receives the call, and its result is given to the LLM and reported (criterion 9).
- [ ] A Tool listed under `protected` is not called in this Ticket: the MCP server receives no call, the call is recorded with `protected: true`, `refused: true` and no result, and the LLM gets `Refused: this Tool needs Caller verification first.` Ticket 03 adds the calls after verification.
- [ ] Within one turn the LLM may ask for Tools and Skill steps several times before it answers. After 8 rounds, or 90 seconds for the whole turn, the runtime asks the LLM for a final answer without Tools.
- [ ] This Ticket builds the loop of LLM calls with steps. Spec C4, Ticket 02 waits for it and reuses it, so the loop is built once.
- [ ] A Tool call that fails or takes longer than 10 seconds is given back to the LLM as an error, and recorded with the error as its result.
- [ ] Two MCP servers that offer a Tool with the same name stop the runtime at start with a readable error (criterion 10, in part).
- [ ] `details.tool_calls` lists every Tool call of the turn, in order, with `name`, `arguments`, `result`, `protected`, `refused` and `duration_ms`. It is an empty list when there was none.
- [ ] The Turn record stores the same, plus the server of each call. `details.timings` gains the time spent in Tool calls.
- [ ] The turn logic still streams its answer.
- [ ] Tools get no extra guidance in the prompt beyond their own descriptions from the MCP server.
- [ ] An Agent definition with no Skills and no Tools behaves as in C1: the `/turn` tests of Spec C1 pass unchanged (criterion 11).
- [ ] No field is added to the Adapter schema.
- [ ] The tests send turns to `POST /turn` with the Fake LLM, scripted to ask for Tools, and a stand-in MCP server that records the calls it receives.
