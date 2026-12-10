# 03: `docker compose up` starts the Kiezstrom agent by default

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 5 · **Acceptance criteria:** 1 (with the real services)

**What to build:** An Agent engineer who runs `docker compose up` gets the Kiezstrom agent, not the Skeleton agent. The Compose file's default Agent definition changes to the Kiezstrom one. The Skeleton agent's Agent definition stays as a test file.

**Blocked by:** 01 (The settings of the Kiezstrom Agent definition match the real Skills and Tools); Spec C2, Ticket 05 (`docker compose up` starts the mock CRM).

**Status:** ready-for-agent

- [ ] The default `AGENT_DEFINITION` is the Kiezstrom Agent definition.
- [ ] The Skeleton agent's Agent definition still exists and still passes the schema job, and the tests that use it still pass.
- [ ] By hand: `docker compose up` starts the mock CRM and then the runtime with the Kiezstrom agent, with no error and no notice about a missing Skill (criterion 1).
- [ ] By hand: the runtime reads in the 16 starter documents and lists the four Tools of the mock CRM at start.
- [ ] `.env.example` and the commands in `AGENTS.md` agree with the new default.
