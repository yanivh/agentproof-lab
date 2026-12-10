# 04: The Scenario template

**Spec:** C8 — Starter Scenarios and Scenario template (`docs/specs/C8-starter-scenarios-and-scenario-template.md`) · **Implementation Decisions:** 4 · **Acceptance criteria:** 1 (the template), 8

**What to build:** An Agent engineer in another team has a file to copy. One commented Scenario set under `examples/library/` shows, outside energy, how to describe callers, good outcomes and a team's own checks. Its example is a city library's help desk: a caller wants to renew a borrowed book that someone else has reserved. A second, two-line Use case shows fixed caller lines.

**Blocked by:** Spec C1, Ticket 01 (The Scenario set, Run file and Harness configuration contracts, and `agentproof check`) and Ticket 04 (The project's own CI on every pull request).

**Status:** ready-for-agent

- [ ] Every field has a comment in plain words that says what it is for and whether it is optional.
- [ ] The example Use case shows: a team's own Persona, "in a hurry", next to "calm"; `caller_knows` with a library card number; a good outcome in two sentences; `expected_handoff: none`; `caller_behaviour` with one sentence; one Judge criterion.
- [ ] It shows a `says` check and a `never_says` check, and a `tool_called` check, commented out, with a note that it needs an agent that reports its Tool calls.
- [ ] A second Use case has two fixed caller lines, with a note that it runs without a Simulated caller and without a Persona.
- [ ] A short text at the top says how to check the file with `agentproof check` and how to run it.
- [ ] `agentproof check` accepts the template without editing, and the schema job in CI checks it (criterion 1, in part).
- [ ] The example has nothing to do with energy and uses its own Persona, its own checks and its own Judge criterion (criterion 8).
