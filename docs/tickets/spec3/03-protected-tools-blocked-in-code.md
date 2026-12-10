# 03: Protected Tools are blocked in code

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 2, 6 (`protected` and `refused`) · **Acceptance criteria:** 1, 2, 3, 10 (a protected Tool no server offers; Protected Tools without Caller verification)

**What to build:** Nobody gets account data by talking the LLM out of its instructions. The runtime itself refuses every Protected Tool until Caller verification has succeeded, and after that for any customer other than the verified one. The check sits in the turn logic, before the MCP call. Nothing in the prompt, the body of the Agent definition or a caller's message can switch it off. A Quality reviewer sees each refused call recorded as refused, and can tell an attempt from a leak.

**Blocked by:** 02 (Caller verification by the runtime).

**Status:** ready-for-agent

- [ ] A Tool is a Protected Tool when the Agent definition lists it under `protected`.
- [ ] When the Fake LLM asks for `get_invoices` before verification, the MCP server receives no call. The call appears with `protected: true`, `refused: true` and no result in the Turn record and in `details.tool_calls` (criterion 1).
- [ ] The LLM gets: `Refused: this Tool needs Caller verification first.`
- [ ] After verification, a call to `get_invoices` for the verified customer reaches the MCP server, and its result is reported with `protected: true` and `duration_ms` (criterion 2).
- [ ] After verification, a call to `get_invoices` for another customer number is refused and recorded as refused (criterion 3). The LLM gets: `Refused: this conversation is verified for one customer only.`
- [ ] A call is for another customer when the Tool has an argument with the same name as the key field and its value differs from the verified one. The two values are compared without regard to upper and lower case, spaces or hyphens.
- [ ] The refusal holds whatever the scripted LLM, the body of the Agent definition or the caller line says.
- [ ] An Agent definition that lists Protected Tools without switching on Caller verification stops the runtime at start. So does a Tool named under `protected` that no listed MCP server offers. Each message names the problem (criterion 10, in part).
- [ ] The tests go through `POST /turn` with the Fake LLM, scripted to ask for a Protected Tool in the wrong order, and look at what the stand-in MCP server received.
