# 02: What the agent reported, under each answer

**Spec:** C9 — Text chat (`docs/specs/C9-text-chat.md`) · **Implementation Decisions:** 1 (`--plain`, `--results`), 2 · **Acceptance criteria:** 2, 3, 4

**What to build:** An Agent engineer sees what the agent did to produce an answer. Under each answer the chat shows what the agent reported: the verification state, Tool calls, sources, filtered Passages, the Handoff reason and the round-trip time. A refused Protected Tool call is shown as refused, so the engineer sees the blocking work. For an agent that reports no details, the chat says so once.

**Blocked by:** 01 (`agentproof chat` sends typed lines and prints the agent's answers).

**Status:** ready-for-agent

- [ ] Each item is shown only when the agent reported it, on its own indented line, in the order of decision 2.
- [ ] `verified` is shown once, in the turn in which verification first shows as true.
- [ ] `tool` shows one line per Tool call: its name, its arguments, and `refused` or the time it took. A Protected Tool is marked `protected` (criterion 2).
- [ ] `source` shows one line per source: the document, the heading and the valid-from date. `filtered` shows one line per Passage filtered out as superseded, with the document that replaced it (criterion 2).
- [ ] `handoff` shows the Handoff reason, and the round-trip time of the turn is shown (criterion 2).
- [ ] Tool results are not printed. With `--results`, each Tool call's result is printed too.
- [ ] Against an agent that reports no details, the answers are shown, the first followed once by `This agent reports no details, so sources and Tool calls cannot be shown.`, and nothing else (criterion 3).
- [ ] With `--plain`, only the agent's lines are shown (criterion 4).
- [ ] The tests run the command against the Scripted agent, told what to report.
