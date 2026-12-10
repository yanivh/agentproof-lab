# 08: A wrong or late answer is reported with its cause, and the Agent version is checked

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 2 (a status other than 200), 6 (the time limit per turn), 12, 14 (Scripted agent) · **Acceptance criteria:** 8, 9, 10, 11, 12

**What to build:** An Agent engineer in another team whose Adapter sends a wrong field is told which field, without reading agentproof's code. `agentproof run` checks every answer against the Adapter schema, ends a conversation whose answer is wrong or late with the result "error", and goes on with the next Scenario. It stops at once when no agent is there, and it does not let the Agent version change during a Run. The Scripted agent learns to misbehave on request.

**Blocked by:** 07 (`agentproof run` sends fixed caller lines and writes a Run file).

**Status:** ready-for-agent

- [ ] An Adapter answer with a wrong field gives the Scenario result "error", and the message names the turn and the field, such as `Turn 2: details.tool_calls[0].arguments must be an object, got text.` The Run goes on with the next Scenario and exits with code 1 (criterion 8).
- [ ] An answer with an HTTP status other than 200 is a failed turn.
- [ ] An agent that does not answer within the time limit of the Harness configuration (default 120 seconds) gives "error" for that Scenario, and the turn is not sent again (criterion 9).
- [ ] With no agent at the address at the first turn of the Run, the Run stops at once with `Cannot reach the agent at <base address>: <cause>. Is it running?` and writes no transcript (criterion 10).
- [ ] Against an agent that reports no version, the Run file holds the `--agent-version` label, or `unknown`, marked unconfirmed (criterion 11).
- [ ] Against an agent whose version changes during the Run, the Run fails and says so (criterion 12).
- [ ] The Run file is written even when the Run failed part-way.
- [ ] Exit code 1 when the Run did not finish or a Scenario ended in "error".
- [ ] The Scripted agent can be told to leave out `details`, send a wrong field, answer slowly, report no version or change its version.
- [ ] The tests run the command against the Scripted agent, then read the exit code, the messages and the Run file. They call no LLM.
