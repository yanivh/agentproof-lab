# 04: The project's own CI on every pull request

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 1 (the check on the schema copies), 15 · **Acceptance criteria:** 15, 19

**What to build:** A reviewer can approve a change without running it: GitHub Actions run the runtime's tests, the harness's tests and a schema job on every pull request. The schema job runs `agentproof check` on every Agent definition, every Scenario set and every schema's example files, and fails when a copy of the schema files differs from `schemas/`.

**Blocked by:** 01 (The Scenario set, Run file and Harness configuration contracts, and `agentproof check`), 02 (The Adapter and Agent definition contracts), 03 (The runtime loads one Agent definition and answers a turn).

**Status:** ready-for-agent

- [ ] On every pull request, GitHub Actions run: the runtime's tests, the harness's tests, and a schema job.
- [ ] The schema job runs `agentproof check` on every Agent definition: each `.md` file in a folder named `agents`, and the one under `examples/`.
- [ ] It runs `agentproof check` on every Scenario set: each `.yaml` file in a folder named `scenarios`, and the one under `examples/`.
- [ ] It runs `agentproof check` on every schema's example files. A valid example must pass and an invalid one must fail.
- [ ] A pull request that breaks `kiezstrom/agents/kiezstrom.md` or a Scenario set fails CI (criterion 15).
- [ ] The job fails when the copy of the schema files in the harness package or in the runtime differs from `schemas/` (criterion 19).
- [ ] No job calls an LLM or needs an API key. CI passes with no API key set.
