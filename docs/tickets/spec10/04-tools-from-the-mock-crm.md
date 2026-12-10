# 04: The agent uses the Tools of the Kiezstrom mock CRM

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 4, 5 (the blocking before verification), 7 (`tool_calls`) · **Acceptance criteria:** 5

**What to build:** Both Kiezstrom agents answer from the same customer records. The Sample external agent connects to the Kiezstrom mock CRM over MCP and offers `get_invoices`, `get_contract` and `report_outage` to its LLM, in its own loop of LLM calls. The Reference Adapter reports each call. In this Ticket only `report_outage` is carried out for the LLM: the two account Tools stay blocked until the agent can verify a caller, in Ticket 05.

**Blocked by:** 03 (The Reference Adapter reports the version, the sources and the usage); Spec C2, Ticket 03 (`report_outage`, and nothing else changes).

**Status:** ready-for-agent

- [ ] The agent connects to the MCP server at the address in an environment variable.
- [ ] Its LLM is offered `get_invoices`, `get_contract` and `report_outage`. `get_customer` is not offered to the LLM.
- [ ] When the scripted LLM asks for `report_outage`, the stand-in MCP server receives the call, and its result is given to the LLM.
- [ ] The agent's code does not carry out `get_invoices` or `get_contract`: the stand-in MCP server receives no call, and the attempt is written to the `trace` as blocked.
- [ ] The `trace` holds the Tools the agent called, with arguments and results.
- [ ] The Reference Adapter reports each call in `details.tool_calls`. A Tool is reported as `protected` when it is one of `get_invoices` and `get_contract`, and a blocked attempt as `refused` (criterion 5). `tool_calls` is reported on every turn, as an empty list when there was none.
- [ ] Every answer of both Adapters still passes the Adapter schema.
- [ ] The tests use a stand-in MCP server that records the calls it receives. They do not look inside the agent's loop.
