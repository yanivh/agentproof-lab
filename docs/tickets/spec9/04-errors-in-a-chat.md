# 04: Errors in a chat

**Spec:** C9 — Text chat (`docs/specs/C9-text-chat.md`) · **Implementation Decisions:** 5 · **Acceptance criteria:** 6, 7

**What to build:** An Agent engineer in another team can test their Adapter before a Run. When the Adapter's answer has a wrong field, the chat names the field and goes on, so the person can try another line. When the agent cannot be reached or does not answer in time, the chat says so and ends.

**Blocked by:** 01 (`agentproof chat` sends typed lines and prints the agent's answers); Spec C1, Ticket 08 (A wrong or late answer is reported with its cause, and the Agent version is checked).

**Status:** ready-for-agent

- [ ] With no agent at the address, the chat prints `Cannot reach the agent at <base address>: <cause>. Is it running?` and exits with code 1 (criterion 6).
- [ ] An answer that fails the Adapter schema is reported with the field named, as in `agentproof run`, and the chat goes on (criterion 7).
- [ ] A turn that passes the time limit: the chat says so and ends with exit code 1, because the conversation's state at the agent is unknown.
- [ ] A turn is never sent twice.
- [ ] The tests run the command against the Scripted agent, told to send a wrong field and to answer slowly.
