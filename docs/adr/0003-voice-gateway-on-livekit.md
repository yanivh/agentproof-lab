# ADR-0003: Voice gateway on LiveKit Agents, with agentproof's own turn logic

- **Status:** Proposed
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0002
- **TL;DR:** Browser calls run on LiveKit (its server plus its Node.js agent framework) for audio, speech-to-text, text-to-speech, end-of-turn detection and barge-in, but every answer is produced by the same agentproof turn logic that serves text chat.
- **Quality goals:** **Responsive in voice** — LiveKit provides streaming speech, end-of-turn detection and barge-in that would take months to build well. **Traceable** — the turn logic, and so the turn record, is the same in text and voice. **Protects account data** — Skills and Protected Tool gating (ADR-0002) stay in our code in both channels.

## Context

MVP 2 adds a browser voice channel (VG-1 … VG-6) to the TypeScript runtime (ADR-0001). The vision requires one runtime for text and voice, every stage measurable, and a latency of p50 < 1.0 s, p95 < 1.8 s. The voice parts that are hardest to do well are WebRTC transport, end-of-turn detection and barge-in.

## Decision

The Voice gateway is built on a self-hosted LiveKit server and LiveKit Agents for Node.js. LiveKit handles audio transport, streaming speech-to-text and text-to-speech, end-of-turn detection and barge-in; its LLM step is replaced by a call into agentproof's own turn logic, which streams the answer. The text Adapter is not built on LiveKit.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| LiveKit for the Voice gateway, our own turn logic (chosen) | One runtime for both channels; Skills and turn records stay ours; mature voice handling | Depends on the Node SDK allowing the LLM step to be replaced; LiveKit server is one more service |
| The whole Agent runtime built on LiveKit Agents | Least code | Runtime becomes configuration over LiveKit; text evaluation needs LiveKit; glossary concepts follow LiveKit's model |
| LiveKit as the Adapter transport | Text and voice evaluation unified | Breaks "Easy to adopt" for HTTP text agents |
| A thin custom WebRTC layer | No framework dependency | End-of-turn detection and barge-in rebuilt from scratch |

## Consequences

- The runtime's turn logic must stream its answer from MVP 1 on, so that voice can start speaking before the answer is complete.
- A later Audio Adapter (AD-3) can let external voice agents join a LiveKit room, since many already run on LiveKit.
- Per-stage latency comes partly from LiveKit's metrics and partly from our own; both must land in the turn record.

## Open questions

- [ ] Confirm that LiveKit Agents for Node.js lets the LLM step be replaced by our own streaming turn logic (Python offers this as `llm_node`), with barge-in truncating the agent's turn correctly.
