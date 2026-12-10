# 07: `agentproof run` sends fixed caller lines and writes a Run file

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 2, 5, 12, 14 (Scripted agent) · **Acceptance criteria:** 1 (harness half)

**What to build:** An Agent engineer runs `agentproof run <Scenario set> --agent <base address>`. The harness sends the fixed caller lines of each Use case to the agent through the Adapter and writes a Run file with the transcript and the Agent version, so the engineer knows exactly what was run. The harness's tests run the command against a Scripted agent that speaks the Adapter and answers from a script. This Ticket covers the Run that goes well; wrong and late answers follow in Ticket 08.

**Blocked by:** 01 (The Scenario set, Run file and Harness configuration contracts, and `agentproof check`), 02 (The Adapter and Agent definition contracts).

**Status:** ready-for-agent

- [ ] `agentproof run` takes the options `--config <file>`, `--agent-version <label>` and `--out <folder>` (default `runs/`). It checks the Scenario set against the schema first and stops on failure.
- [ ] Each request goes to `POST <base address>/turn` with `conversation_id`, `text` and the header `Agentproof-Adapter: 0`.
- [ ] Against the Scripted agent, a Run on a Scenario set with fixed caller lines writes a Run file that passes `agentproof check` and holds every caller line, every agent line and a confirmed Agent version (criterion 1, harness half).
- [ ] For each Use case with `caller_lines`, the lines are sent in order under a new `conversation_id`, and sending stops early when the agent returns `ended`. The Scenario's id is `<use case>.fixed`.
- [ ] A Use case without `caller_lines` is listed as not run, with the note that Simulated callers arrive with C6.
- [ ] The Run file records the Run fields of decision 5 that C1 can fill: the Run file version, a Run id, start and end time, the harness version, the agent's Base address, the Agent version and whether it is confirmed, the Scenario set's name, version and content hash, and whether the Run was stopped early and why.
- [ ] For each Scenario it records its id, the Use case's id and title and the language as fields of their own, its result, why the conversation stopped and the time taken.
- [ ] For each turn it records the caller line, the agent's lines, `ended`, the `details` as reported, and the round-trip time the harness measured. A field that is missing in `details` stays missing, and an empty list stays an empty list.
- [ ] The fields for checks, Judge scores and cost stay empty.
- [ ] The Run file is named `<start time in UTC>-<label>-<first 6 characters of the Run id>.json`, with the label as decision 12 describes.
- [ ] DuckDB reads the Run file without a conversion step.
- [ ] Exit code: 0 when the Run finished and no Scenario ended in "error"; 2 for a wrong command line or an invalid input file.
- [ ] The tests run the command against the Scripted agent, then read the exit code, the messages and the Run file. They call no LLM.
