# 07: One overall result per Scenario, and what `agentproof run` prints

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 10, 12 · **Acceptance criteria:** 1, 2, 10, 11, 15

**What to build:** An Agent engineer can count passes and go straight to a failure. Each Scenario gets one overall result from its Rule checks and Judge scores: pass, fail, partly checked, error or not run. `agentproof run` prints one line per finished Scenario and the counts at the end. A Scenario where a check was "not checked" is never a pass.

**Blocked by:** 04 (The built-in check on Handoff when required), 05 (The checks a team declares), 06 (The Judge scores resolution, groundedness, tone and the team's criteria).

**Status:** ready-for-agent

- [ ] **fail**: a Rule check failed; or resolved is not "yes"; or grounded is "no"; or tone is below 3; or one of the team's criteria is not met.
- [ ] A Scenario with every Rule check passed, resolved "yes", grounded "yes" and tone 2 has the result "fail" (criterion 11).
- [ ] A Scenario where nothing failed and grounded is "not checked" has the result "partly checked" (criterion 10).
- [ ] **pass**: every check and score that applies passed. **error**: the conversation could not be finished.
- [ ] A Scenario set with 2 Use cases, 2 Personas and 2 languages gives a Run file with 8 scored Scenarios (criterion 1).
- [ ] Against an agent that reports no `details`, every check that needs details is "not checked", and no Scenario's result is "pass" (criterion 2).
- [ ] A Use case with fixed caller lines is run as in C1 and scored like any other (criterion 15).
- [ ] While running, `agentproof run` prints one line per finished Scenario with its id and result.
- [ ] At the end it prints the counts per result, the Agent version (and "unconfirmed" when it is) and the path of the Run file.
- [ ] The exit code stays as in Spec C1: scores do not change it.
- [ ] The overall result gets unit tests on fixed sets of states.
