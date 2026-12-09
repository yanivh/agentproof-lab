# ADR-0004: The text Adapter is one stateful HTTP endpoint

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0002, ADR-0003
- **TL;DR:** An agent joins agentproof by answering one web request per caller turn. Each request names the conversation with an id that the harness chooses, and the answer may include the Tool calls and sources behind it.
- **Quality goals:** **Easy to adopt**: most text agents already offer a chat endpoint such as `POST /chat {session_id, message}`, so writing an Adapter is often just renaming fields; a sample in FastAPI (a Python web library) takes about 40 lines. **Protects account data**: the agent keeps the state of the conversation, including Caller verification, on its own side, so a caller cannot fake it. **Traceable**: the harness records every conversation it runs, for any agent.

## Context

The vision names the Adapter contract as the thing that is riskiest to change once other teams use it. It must be quick to build in any language. It must not let a Simulated caller fake verification. And when the agent can supply the detail, it must carry enough of it for Rule checks. Live voice is handled by the Voice gateway (ADR-0003), not by the Adapter.

An HTTP endpoint is one web address that a program sends requests to and gets replies from. "Stateful" means the agent remembers each conversation between requests, so the harness sends only the newest caller line.

## Decision

The text Adapter is a single endpoint:

```
POST /turn
{ "conversation_id": "<chosen by the harness>", "text": "<caller line>" }

→ { "messages": ["<agent line>", ...],
    "ended": null | "handoff" | "completed",
    "details": { "tool_calls": [...], "sources": [...], "timings": {...}, "usage": {...} } }
```

- A `conversation_id` the agent has not seen before starts a new conversation; the caller speaks first. The agent keeps all conversation state (verification, counters, language) for each id. A conversation ends when the agent returns `ended`, or when the agent drops it after it has been idle.
- `details` is optional, and so is each field in it. Each entry in `tool_calls` carries the name, arguments, result, `protected` and `refused`. Each entry in `sources` carries the document, the Passage text and its valid-from date. When `ended` is `handoff`, `handoff_reason` names the Handoff reason (ADR-0005). Field names follow the OpenTelemetry GenAI conventions where those exist; OpenTelemetry is a widely used standard for recording what software does, and GenAI is its part for AI models.
- **Absent means "not checked", never "passed"**: if the agent did not report the data a Rule check needs, the Run report shows that check as not checked.
- The harness records every turn it runs: the caller line, the agent's reply, the details, and the round-trip time it measured itself. So a Run report exists for any agent. The Agent runtime also writes its own Turn records.
- The Agent runtime and the text chat use this same contract.
- Each response carries `agent_version`. The Agent runtime builds it from the agent's name plus a short hash, a fingerprint computed from the Agent definition, the Knowledge documents and the model id. Any change to these gives a new Agent version. An external agent reports whatever version it has. If it reports none, the harness uses the label the engineer passes with `--agent-version`, and the Run report marks that version **unconfirmed**. If the version changes during a Run, the Run fails.
- The request may carry `as_of`, a date the agent should treat as today. This makes a Run repeatable whatever the real date is (ADR-0008). It is added in MVP 2 as an additive change, meaning one that adds an optional field and breaks nothing.
- *2026-12-09, amended after the blind-spot review:* `details` gains an optional `verified` flag, which is true once Caller verification has succeeded. With it, the Rule check "Caller verification before account data" can judge an external agent without guessing. The Agent runtime's hash also covers the runtime version (its Fixed prompt text, roadmap D8) and the Tools its MCP servers offer. Until the MVP 1 release the contract is version 0 and may still change in breaking ways; the rule of additive changes only, below, applies from the release on.
- **Versioning**: the harness sends the header `Agentproof-Adapter: 1` on every request. Within one major version, changes are additive only: new fields are optional, nothing is renamed or removed, and both sides ignore fields they do not know. A breaking change raises the major version, and the harness keeps supporting the previous one for at least one release. Agents may ignore the header.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One stateful endpoint, id chosen by the harness (chosen) | Smallest possible contract; matches existing chat endpoints; state kept safe on the agent's side | No streaming, so the time until the first word of a text answer cannot be measured |
| Separate start, turn and end endpoints | The start and end of a conversation are explicit; the agent can greet first | Three endpoints with no benefit for evaluation |
| No stored state, the full history sent with each call | Matches how LLM chat services work | Verification would be worked out again from a history sent by the caller's side, which can be faked |
| WebSocket session (a connection that stays open both ways) | Streaming; the agent can send messages unprompted | Much harder to adopt; not needed for text |
| Details sent as OpenTelemetry traces | A standard | Needs OpenTelemetry software and a collector service; traces arrive later and separately, so they are hard to match to turns |

## Consequences

- In a Run, text speed is measured as the round-trip time of each turn. Streaming (for example with server-sent events, a standard way for a server to send a reply in pieces) can be added later without breaking existing Adapters.
- A minimal Adapter gets Judge scores but shows "not checked" for Rule checks. This makes it visible what reporting `details` is worth.
- The Judge can score groundedness for external agents, because sources carry the Passage text.
- *2026-12-10, amended after the blind-spot pass on the Specs:*
  - While the contract is version 0, the header is `Agentproof-Adapter: 0`. It becomes `1` at the MVP 1 release. This replaces "sends the header `Agentproof-Adapter: 1` on every request" for the time before the release.
  - The agent is named by a Base address, and the harness sends `POST <base address>/turn`. A Base address must not carry a secret; secrets go into headers named in the Harness configuration.
  - `details` gains an optional `filtered_sources` list: Passages the agent's search removed before the agent saw them, with the reason and the document that replaced them. A source may also carry `title`, `subject`, `language` and `heading`.
  - Inside `details`, a missing field means "not reported" and an empty list means "reported, and there was none". For lack of data, only a missing field makes a check "not checked", never an empty list. A Judge score can also be "not checked" when the Judge could not score.
  - A minimal Adapter shows "not checked" only for the checks that need `details`. Whether a Handoff happened, and what the agent said, can always be checked.
