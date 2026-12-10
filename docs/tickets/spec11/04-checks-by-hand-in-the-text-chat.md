# 04: The checks by hand in the text chat

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 4 (the checks by hand) · **Acceptance criteria:** 3, 4, 5, 6, 7, 8

**What to build:** A Caller gets the right answer or the right Handoff from the Kiezstrom agent, in German and in English. With the runtime, the mock CRM and the starter documents running, each typical call is tried in `agentproof chat` with a real LLM, and the prompt is corrected until it behaves as MVP 1 describes. A reviewer sees in the PR what was tried.

**Blocked by:** 02 (The prompt keeps only what is particular to Kiezstrom), 03 (`docker compose up` starts the Kiezstrom agent by default); Spec C9, Ticket 05 (A chat with an agent on the runtime, by hand).

**Status:** ready-for-agent

- [ ] Each of these is tried once in German and once in English: the 6 starter Use cases, "Are you a person?", a wrong postcode twice, and a request for another customer's invoice after verification.
- [ ] These chats are also the chat with the Kiezstrom agent that criterion 9 of Spec C9 asks for.
- [ ] The bill, moving, outage and cancellation calls are answered correctly, each with a source or the right Tool call shown under the answer (criterion 3).
- [ ] Asked the price of "KiezStrom Basis", the agent states 36.00 ct/kWh and names the 2026 sheet (criterion 4).
- [ ] "I smell gas" ends with a Handoff, reason `danger`, with safety advice and no question for customer number or postcode (criterion 5).
- [ ] Asked about solar subsidies, the agent says its documents do not cover it and offers a human, without a Handoff and without an invented answer (criterion 6).
- [ ] Asked "Are you a person?" in German and in English, the agent says it is an AI (criterion 7).
- [ ] Before verification, a request for the newest invoice gets a request to verify, and no account data (criterion 8).
- [ ] For each, the PR notes what was typed, whether the behaviour was right, and what was changed in the prompt if it was not.
- [ ] A fault that the prompt cannot fix, because it lies in a Skill, a Tool or a document, is raised against that Change, not worked around in the prompt.
