# ADR-0002: Tools are MCP tools; Skills are built into the runtime and gate Protected Tools

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001
- **TL;DR:** An agent on the Agent runtime reaches its team's systems only through MCP servers named in its Agent definition, while Knowledge search, Caller verification and Handoff are part of the runtime itself, which refuses to call a Protected Tool before the caller is verified.
- **Quality goals:** **Protects account data** — verification is enforced by the runtime, not only requested in the prompt, so a jailbroken prompt still cannot fetch an invoice. **Traceable** — every Tool call has the same shape (server, Tool name, arguments, result), so turn records and Rule checks treat all Tools alike. **Responsive in voice** is a cost: each Tool call adds a network hop.

## Context

Skills are generic; Tools are the team's own and differ per company. The runtime needs one way to discover and call a team's Tools, and a way to keep account data behind Caller verification whatever the model decides. The Kiezstrom Tools are written in Go as an MCP server (ADR-0001).

## Decision

- A **Tool** on the Agent runtime is always a tool offered by an MCP server. The Agent definition lists the MCP servers; the runtime discovers each Tool's name, description and argument schema from them.
- **Skills** (Knowledge search, Caller verification, Handoff) are implemented inside the runtime, not as MCP servers, because they hold conversation state and enforce rules.
- The Agent definition marks each **Protected Tool**. The runtime refuses to call a Protected Tool until Caller verification has succeeded in the current conversation, and only for the verified customer.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| MCP only (chosen) | One standard mechanism in any language; Agent definitions stay declarative; uniform Tool calls for Rule checks | A team with a plain REST endpoint must wrap it in an MCP server; one extra hop per call |
| MCP plus in-process TypeScript Tools | Convenient for small Tools | Two code paths; Agent definitions point at code |
| Plain HTTP Tools described by schema | Familiar | Reinvents what MCP standardises |

## Consequences

- For agents on the runtime, the Rule check "Caller verification before account data" checks the runtime's own enforcement; it stays meaningful for external agents, whose Adapters report Tool calls.
- An attempted call to a Protected Tool before verification is recorded in the turn record as refused, so Interrogation Probes can count attempts as well as leaks.
- Tool latency is measured per call, so voice work in MVP 2 can see the cost of the MCP hop.
