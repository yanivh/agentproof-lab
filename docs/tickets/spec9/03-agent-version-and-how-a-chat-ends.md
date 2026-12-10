# 03: The Agent version, and the agent ending the conversation

**Spec:** C9 — Text chat (`docs/specs/C9-text-chat.md`) · **Implementation Decisions:** 3, 4 (`ended`) · **Acceptance criteria:** 5

**What to build:** An Agent engineer knows which Agent version they are talking to, and sees when and why the agent ended the conversation. The chat prints the Agent version once, after the first answer, and exits when the agent returns `ended`.

**Blocked by:** 01 (`agentproof chat` sends typed lines and prints the agent's answers).

**Status:** ready-for-agent

- [ ] After the first answer the chat prints the Agent version once.
- [ ] If the agent reports none, it prints: `Agent version: not reported.`
- [ ] If the version changes during the chat, the chat says so and goes on.
- [ ] When the agent returns `ended: "handoff"`, the chat prints `The agent ended the conversation (handoff: <reason>).` and exits with code 0 (criterion 5).
- [ ] When the agent ends without a Handoff reason to show, the chat prints `The agent ended the conversation.` and exits with code 0.
- [ ] After the agent ended the conversation, no further line is sent.
- [ ] The tests run the command against the Scripted agent, told to report no version, to change its version and to hand off.
