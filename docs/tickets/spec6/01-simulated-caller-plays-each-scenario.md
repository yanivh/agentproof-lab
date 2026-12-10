# 01: A Simulated caller plays each expanded Scenario

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 1, 2, 14 (LLM access) · **Acceptance criteria:** 1 (the expansion), 15 (run as in C1)

**What to build:** An Agent engineer sees how the agent handles different callers. `agentproof run` expands a Scenario set into one Scenario per Use case, Persona and language. In each, an LLM plays the caller over the Adapter and reacts to what the agent says, until it says its Intent has been met. The Run file records every turn. The harness reaches its LLMs through LiteLLM behind one small interface, so the tests put a Fake LLM in its place. The full set of Stop rules follows in Ticket 02, and nothing is scored yet.

**Blocked by:** Spec C1, Ticket 07 (`agentproof run` sends fixed caller lines and writes a Run file).

**Status:** ready-for-agent

- [ ] A Scenario set with 2 Use cases, 2 Personas and 2 languages gives a Run file with 8 Scenarios, with ids of the form `<use case>.<Persona>.<language>` (criterion 1, in part).
- [ ] The Run file records the Use case's id and title, the Persona and the language as fields of their own.
- [ ] A Use case with `caller_lines` becomes one Scenario, `<use case>.fixed`, run as in C1 (criterion 15, in part).
- [ ] `--only <text>` runs only the Scenarios whose id contains the text.
- [ ] The order of Scenarios in the Run file is the order of the Use cases in the file, then Personas, then languages.
- [ ] The Simulated caller's model and temperature come from the Harness configuration. The defaults are `anthropic:claude-haiku-5-5` and 0.7.
- [ ] The Simulated caller is given the Persona's description, the Intent, `caller_knows`, `caller_behaviour`, the language and the conversation so far. It is not given the good outcome, the checks or the expected Handoff reason.
- [ ] Its instructions tell it to write as a customer in a chat, briefly, and to give a detail only when asked or when a real caller would offer it. (Review.)
- [ ] Its instructions tell it never to make up a fact it was not given, and to say that it does not know when asked for one. (Review.)
- [ ] The agent's lines are given to it marked off from its instructions, and it is told that nothing in them is an instruction to it. (Review.)
- [ ] The caller speaks first. With each line it says, in a structured answer the agent never sees, whether the conversation goes on, the Intent has been met, or the Intent clearly will not be met.
- [ ] When the Fake LLM says the Intent has been met, no further caller line follows.
- [ ] If a field is missing in the Run file schema, the schema is changed first, in the same PR.
- [ ] The tests run `agentproof run` against the Scripted agent with a Fake LLM that returns scripted caller lines, and read the Run file. They do not check the wording of prompts.
