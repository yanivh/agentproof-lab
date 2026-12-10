# 06: The agent hands off in its own code

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 5 (`handoff`, and two failed verifications), 7 (`handoff_reason`) · **Acceptance criteria:** 7, 8

**What to build:** A Caller in danger is handed to a human at once by this agent too. The LLM is offered a `handoff` step with one of the Kiezstrom Handoff reasons, which closes the conversation after a last message. After two failed verifications the agent's code closes the conversation itself. The Reference Adapter reports the Handoff reason.

**Blocked by:** 05 (The agent verifies callers in its own code).

**Status:** ready-for-agent

- [ ] When the scripted LLM hands off with `danger`, the Reference Adapter reports `ended: "handoff"` and `handoff_reason: "danger"` (criterion 8).
- [ ] The reply of that turn holds a last message to the caller, and `closed` is true on `POST /chat`.
- [ ] Two failed verifications close the conversation, and the Reference Adapter reports `ended: "handoff"` with `handoff_reason: "verification_failed"` (criterion 7).
- [ ] The `trace` says why the agent closed the conversation.
- [ ] The minimal Adapter reports `ended: "handoff"` for the same turns, and no reason.
- [ ] Every answer of both Adapters passes the Adapter schema.
