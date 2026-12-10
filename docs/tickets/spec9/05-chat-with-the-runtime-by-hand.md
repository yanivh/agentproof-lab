# 05: A chat with an agent on the runtime, by hand

**Spec:** C9 — Text chat (`docs/specs/C9-text-chat.md`) · **Implementation Decisions:** 1, 2; Testing Decisions; Further Notes · **Acceptance criteria:** 9 (by hand, on the runtime; the two named agents follow in Specs C11 and C10)

**What to build:** The text chat is tried once by hand against a real agent on the runtime. This Ticket closes C9 and updates the documents that say so. Until C11 the runtime loads the Skeleton agent, so this Ticket chats with that one. The chat with the Kiezstrom agent is checked in Spec C11, Ticket 04, and the chat with the Sample external agent in Spec C10, Ticket 09.

**Blocked by:** 02 (What the agent reported, under each answer), 03 (The Agent version, and the agent ending the conversation), 04 (Errors in a chat); Spec C1, Ticket 10 (`docker compose up` and the first real Run).

**Status:** ready-for-agent

- [ ] By hand: `agentproof chat http://localhost:8000` chats with the agent on the runtime, and the answers, the round-trip times and the Agent version are shown (criterion 9, in part).
- [ ] Sources and Tool calls appear only once C3 and C4 are built (a known gap of the Spec). They are seen in Spec C11, Ticket 04.
- [ ] The runtime still writes its own Turn records for the turns of this chat, and the chat writes no Run file.
- [ ] Every test of the harness still passes. The Adapter, the runtime and every schema are unchanged.
- [ ] `docs/roadmap.md` shows the Status of C9, and `AGENTS.md` has the run command.
