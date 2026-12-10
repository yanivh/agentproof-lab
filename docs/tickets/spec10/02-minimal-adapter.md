# 02: The minimal Adapter

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 7 (the minimal Adapter) · **Acceptance criteria:** 4 (what the Adapter reports)

**What to build:** An Agent engineer in another team sees the least an Adapter must do. One small file of about 15 lines adds `POST /adapter-minimal/turn` to the same program, calls the agent's own chat function and maps the answer to the Adapter contract. It passes on only the messages and whether the conversation ended. It does not change the agent.

**Blocked by:** 01 (A second Kiezstrom agent answers on its own chat endpoint); Spec C1, Ticket 02 (The Adapter and Agent definition contracts).

**Status:** ready-for-agent

- [ ] The Adapter is one small file, at the Base address `/adapter-minimal`.
- [ ] It maps `conversation_id` to `session_id`, `text` to `message`, `reply` to `messages`, and `closed` to `ended`: `"handoff"` when the agent closed the conversation, otherwise `null`.
- [ ] It reports no `details` and no `agent_version`.
- [ ] Every answer passes the Adapter schema. The test checks it against the Adapter schema file from `schemas/`, read as data.
- [ ] The agent's own files are unchanged by the Adapter, and `POST /chat` still answers as before.
- [ ] The tests send requests to `POST /turn` on the Adapter, with the stand-in LLM.
