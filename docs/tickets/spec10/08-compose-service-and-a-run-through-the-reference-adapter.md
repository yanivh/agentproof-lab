# 08: `docker compose up` starts the agent, and `agentproof run` works against it

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 1 (Compose), 3 (the documents folder), 9 · **Acceptance criteria:** 1, 2

**What to build:** An Agent engineer runs `docker compose up` and the Sample external agent starts with the other services, reachable at `http://localhost:8001`. `agentproof run` with a Scenario set works against its Reference Adapter as with any agent.

**Blocked by:** 06 (The agent hands off in its own code), 07 (A place for a reader's own Adapter); Spec C1, Ticket 10 (`docker compose up` and the first real Run); Spec C2, Ticket 05 (`docker compose up` starts the mock CRM).

**Status:** ready-for-agent

- [ ] The Compose file has a service for the agent, reachable at `http://localhost:8001` from the engineer's own computer only, not from the network.
- [ ] Compose gives its container the Kiezstrom documents folder to read, and the reader's Adapter folder so that a change is picked up without a new build.
- [ ] Compose starts the agent only once the mock CRM answers.
- [ ] `.env.example` gains one line for each new variable, if one is needed.
- [ ] By hand: `docker compose up` starts the agent, and `POST /chat` answers a message (criterion 1).
- [ ] By hand: `agentproof run` with a Scenario set of fixed caller lines against `http://localhost:8001/adapter` finishes, and every Adapter answer passes the schema check (criterion 2).
- [ ] No test of the harness, the runtime or the mock CRM depends on this agent.
- [ ] `AGENTS.md` has its test and run commands.
