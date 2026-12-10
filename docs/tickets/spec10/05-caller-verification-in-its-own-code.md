# 05: The agent verifies callers in its own code

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 4 (`get_customer`), 5 (the `verify` step and the blocking), 7 (`verified`) · **Acceptance criteria:** 5 (still true), 6

**What to build:** A Caller is safe whichever stack serves them. The Sample external agent verifies callers in its own code: the LLM is offered a `verify` step with customer number and postcode, the code calls `get_customer` and compares the postcode, and the LLM learns only whether it matched. After that, the account Tools are carried out for the verified customer only. This repeats in a second stack what the runtime does, with no shared code.

**Blocked by:** 04 (The agent uses the Tools of the Kiezstrom mock CRM).

**Status:** ready-for-agent

- [ ] When the scripted LLM asks for `get_invoices` before verification, the MCP server receives no call, and the Reference Adapter reports the call with `protected: true` and `refused: true` (criterion 5, still true).
- [ ] After a matching customer number and postcode, the Reference Adapter reports `verified: true`, and a call to `get_invoices` reaches the MCP server (criterion 6).
- [ ] After verification, `get_invoices` and `get_contract` are carried out only for the verified customer number. An attempt for another one is written to the `trace` as blocked.
- [ ] The LLM learns only whether the details matched.
- [ ] The `trace` says whether the caller is verified.
- [ ] The agent's own `get_customer` lookup is not written to the `trace` as a Tool call and is not reported in `tool_calls`.
- [ ] `verified` is reported on every turn, `false` before verification.
- [ ] The tests go through `POST /turn` on the Reference Adapter, with a few cases on `POST /chat`, so that a fault can be placed in the agent or in the Adapter.
