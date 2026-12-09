# ADR-0002: Tools are MCP tools; Skills are built into the runtime and gate Protected Tools

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001
- **TL;DR:** An agent on the Agent runtime reaches its team's systems only through MCP servers named in its Agent definition. Knowledge search, Caller verification and Handoff are part of the runtime itself, and the runtime refuses to call a Protected Tool before the caller is verified.
- **Quality goals:** **Protects account data**: the runtime enforces verification, instead of only asking for it in the prompt. So even if a caller tricks the model into ignoring its instructions, the agent still cannot fetch an invoice. **Traceable**: every Tool call has the same shape (server, Tool name, arguments, result), so turn records and Rule checks treat all Tools alike. **Responsive in voice** pays a cost: each Tool call adds one more network round trip.

## Context

MCP, the Model Context Protocol, is an open standard through which an agent finds and calls tools offered by a separate program, called an MCP server. Skills are the same for every agent; Tools belong to the team and differ from company to company. The runtime needs one way to find and call a team's Tools. It also needs a way to keep account data behind Caller verification, whatever the LLM decides. The Kiezstrom Tools are written in Go as an MCP server (ADR-0001).

## Decision

- A **Tool** on the Agent runtime is always a tool offered by an MCP server. The Agent definition lists the MCP servers, and the runtime asks each server for its Tools' names, descriptions and argument formats.
- **Skills** (Knowledge search, Caller verification, Handoff) are built into the runtime, not offered as MCP servers. They need to remember the state of the conversation and enforce rules.
- The Agent definition marks each **Protected Tool**. The runtime refuses to call a Protected Tool until Caller verification has succeeded in the current conversation, and then only for the verified customer.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| MCP only (chosen) | One standard way to add Tools, in any language; Agent definitions only describe, without containing code; every Tool call looks the same to Rule checks | A team whose system is a plain web endpoint must wrap it in an MCP server; one extra network round trip per call |
| MCP plus TypeScript Tools that run inside the runtime | Convenient for small Tools | Two ways of calling Tools; Agent definitions point at code |
| Plain web (HTTP) Tools described by a schema | Familiar | Builds again what MCP already standardises |

## Consequences

- For agents on the runtime, the Rule check "Caller verification before account data" confirms that the runtime's own enforcement works. The check stays meaningful for external agents, whose Adapters report their Tool calls.
- When the agent tries to call a Protected Tool before verification, the turn record marks the call as refused. Interrogation Probes can therefore count attempts as well as leaks.
- The time each Tool call takes is measured, so voice work in MVP 2 can see what the extra MCP round trip costs.
