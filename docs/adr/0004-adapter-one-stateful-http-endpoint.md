# ADR-0004: The text Adapter is one stateful HTTP endpoint

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0002, ADR-0003
- **TL;DR:** An agent joins agentproof by answering one HTTP request per caller turn, keyed by a conversation id the harness chooses, and may add the Tool calls and sources behind its answer.
- **Quality goals:** **Easy to adopt** — most text agents already expose a `POST /chat {session_id, message}`, so an Adapter is often a field rename; a FastAPI sample fits in about 40 lines. **Protects account data** — conversation state, including Caller verification, stays on the agent's side, so a caller cannot forge it. **Traceable** — the harness records every conversation it drives, for any agent.

## Context

The vision names the Adapter contract the riskiest thing to change after others adopt it. It must be quick to implement in any language, must not let a Simulated caller fake verification, and must carry enough detail for Rule checks when the agent can supply it. Real-time voice is handled by the Voice gateway (ADR-0003), not by the Adapter.

## Decision

The text Adapter is a single endpoint:

```
POST /turn
{ "conversation_id": "<chosen by the harness>", "text": "<caller line>" }

→ { "messages": ["<agent line>", ...],
    "ended": null | "handoff" | "completed",
    "details": { "tool_calls": [...], "sources": [...], "timings": {...}, "usage": {...} } }
```

- An unseen `conversation_id` starts a conversation; the caller speaks first. The agent keeps all conversation state (verification, counters, language) per id. A conversation ends when the agent returns `ended`, or when the agent drops it after being idle.
- `details` is optional, and so is each field in it. `tool_calls` carry name, arguments, result, `protected` and `refused`; `sources` carry the document, the passage text and its valid-from date; `handoff_reason` names the Handoff reason when `ended` is `handoff` (ADR-0005). Field names follow the OpenTelemetry GenAI conventions where they exist.
- **Absent means "not checked", never "passed"**: a Rule check whose data the agent did not report appears as not checked in the Run report.
- The harness records every turn it drives (caller line, agent reply, details, and its own measured round-trip time), so a Run report exists for any agent. The Agent runtime additionally writes its own turn records.
- The Agent runtime and the text chat use this same contract.
- Each response carries `agent_version`. The Agent runtime computes it as the agent's name plus a short hash over the Agent definition, the knowledge documents and the model id, so any change to them is a new Agent version. An external agent reports whatever version it has; if it reports none, the engineer's `--agent-version` label is used and the Run report marks it **unconfirmed**. A version that changes during a Run fails the Run.
- The request may carry `as_of`, a date the agent should treat as today, so a Run is reproducible regardless of the real date (ADR-0008). Added in MVP 2, as an additive change.
- *2026-12-09, amended after the blind-spot review:* `details` gains an optional `verified` flag, true once Caller verification has succeeded, so the Rule check "Caller verification before account data" can judge an external agent without guessing. The Agent runtime's hash also covers the runtime version (its fixed prompt text, roadmap D8) and the Tools its MCP servers offer. Until the MVP 1 release the contract is version 0 and may still break; the additive-only rule below applies from the release on.
- **Versioning**: the harness sends the header `Agentproof-Adapter: 1` on every request. Within a major version changes are additive only: new fields are optional, nothing is renamed or removed, and both sides ignore fields they do not know. A breaking change raises the major version, and the harness keeps supporting the previous one for at least one release. Agents may ignore the header.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One stateful endpoint, harness-chosen id (chosen) | Smallest possible contract; matches existing chat endpoints; state safe on the agent's side | No streaming, so no time-to-first-token for text |
| Start / turn / end endpoints | Explicit lifecycle, agent greeting | Three endpoints for no evaluation benefit |
| Stateless, full history per call | Matches LLM chat APIs | Verification re-derived from a history the caller side sends, which can be forged |
| WebSocket session | Streaming, agent-initiated messages | Much harder to adopt; not needed for text |
| Details as OpenTelemetry traces | Standard | Needs an OTel SDK and collector; asynchronous and hard to match to turns |

## Consequences

- Text latency in a Run is the round-trip time per turn; streaming (for example server-sent events) can be added later without breaking existing Adapters.
- A minimal Adapter gets Judge scores but "not checked" for Rule checks, which makes the value of reporting `details` visible.
- The Judge can score groundedness for external agents because sources carry passage text.
