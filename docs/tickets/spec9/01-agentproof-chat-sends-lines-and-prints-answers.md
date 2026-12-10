# 01: `agentproof chat` sends typed lines and prints the agent's answers

**Spec:** C9 — Text chat (`docs/specs/C9-text-chat.md`) · **Implementation Decisions:** 1, 4 (leaving), 6 · **Acceptance criteria:** 1, 8

**What to build:** A person can talk to any agent from the terminal. `agentproof chat <base address>` opens one conversation through the Adapter: the person types a line at `you> `, and the agent's lines are printed after `agent> `. The command reuses the harness's Adapter client, unchanged. A chat is not saved and not scored.

**Blocked by:** Spec C1, Ticket 08 (A wrong or late answer is reported with its cause, and the Agent version is checked) and Ticket 09 (Headers reach the agent and secrets stay out of the Run file).

**Status:** ready-for-agent

- [ ] `agentproof chat` against the Scripted agent sends each typed line and prints the agent's lines (criterion 1).
- [ ] Each chat is one conversation with a new `conversation_id`. The person speaks first.
- [ ] The prompt is `you> ` and the agent's lines start with `agent> `.
- [ ] The request, the `Agentproof-Adapter` header, the schema check and the time limit per turn are those of `agentproof run`.
- [ ] With `--config <file>`, a header named in the Harness configuration is sent with every turn (criterion 8).
- [ ] An empty line is not sent.
- [ ] The person leaves with `/quit`, or with the end-of-input key. Exit code 0.
- [ ] A chat writes no Run file and no transcript.
- [ ] The tests run the command with typed lines fed in, against the Scripted agent, and read what is printed and the exit code. They check which facts are shown, not the exact layout.
