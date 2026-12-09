# ADR-0003: Voice gateway on LiveKit Agents, with agentproof's own turn logic

- **Status:** Proposed
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0002
- **TL;DR:** Browser calls use LiveKit, an open-source system for live audio, to carry the sound, turn speech into text and text into speech, detect the End of turn and handle Barge-in. Every answer, though, comes from the same agentproof turn logic that serves text chat.
- **Quality goals:** **Responsive in voice**: LiveKit already provides streaming speech, End of turn detection and Barge-in, which would take months to build well. **Traceable**: the turn logic, and so the Turn record, is the same in text and voice. **Protects account data**: Skills and the blocking of Protected Tools (ADR-0002) stay in our own code in both channels.

## Context

MVP 2, the second minimum viable product, adds a voice channel in the browser (VG-1 … VG-6) to the TypeScript runtime (ADR-0001). The vision requires one runtime for text and voice, a measurement at every stage, and fast answers: half of all answers within 1.0 s (p50 < 1.0 s) and 95 % within 1.8 s (p95 < 1.8 s). The voice parts that are hardest to do well are WebRTC transport (the browser standard for live audio), End of turn detection and Barge-in.

## Decision

The Voice gateway is built on a LiveKit server that we run ourselves and on LiveKit Agents for Node.js, LiveKit's framework for voice agents. LiveKit handles the audio connection, streaming speech-to-text and text-to-speech, End of turn detection and Barge-in. LiveKit's own step that calls the LLM is replaced by a call into agentproof's turn logic, which streams the answer back piece by piece. The text Adapter is not built on LiveKit.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| LiveKit for the Voice gateway, our own turn logic (chosen) | One runtime for both channels; Skills and Turn records stay ours; proven voice handling | Depends on LiveKit's Node.js toolkit letting us replace the LLM step; the LiveKit server is one more service to run |
| The whole Agent runtime built on LiveKit Agents | Least code | The runtime becomes settings on top of LiveKit; text evaluation needs LiveKit; the glossary's concepts would follow LiveKit's model |
| LiveKit as the way the Adapter connects | Text and voice evaluation work the same way | Breaks "Easy to adopt" for text agents that offer a plain web endpoint |
| A thin WebRTC layer of our own | No framework to depend on | End of turn detection and Barge-in rebuilt from scratch |

## Consequences

- The runtime's turn logic must stream its answer from MVP 1 on, so that in voice the agent can start speaking before the whole answer is ready.
- A later Audio Adapter (AD-3) can let external voice agents join a LiveKit call room, since many of them already run on LiveKit.
- The time spent in each stage comes partly from LiveKit's measurements and partly from our own; both must be stored in the Turn record.

## Open questions

- [ ] Confirm that LiveKit Agents for Node.js lets us replace the LLM step with our own streaming turn logic (the Python version offers this as `llm_node`), and that Barge-in correctly cuts short the agent's turn.
