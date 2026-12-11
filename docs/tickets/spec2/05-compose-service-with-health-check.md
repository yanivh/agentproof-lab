# 05: `docker compose up` starts the mock CRM

**Spec:** C2 — Kiezstrom mock CRM and Tools (`docs/specs/C2-kiezstrom-mock-crm-and-tools.md`) · **Implementation Decisions:** 1 (the Compose service and its addresses), 9 · **Acceptance criteria:** 11 (by hand)

**What to build:** An Agent engineer runs `docker compose up` and the Kiezstrom mock CRM starts with the other services. An agent inside Compose reaches it at `http://kiezstrom-crm:8080/mcp`, and the engineer reaches it at `http://localhost:8080/mcp`. The service has a health check, so that Compose starts the runtime and the Sample external agent only once the server answers. This Ticket closes C2 and updates the documents that say so.

**Blocked by:** 03 (`report_outage`, and nothing else changes), 04 (The full seed data, the Facts file and the Marker values); Spec C1, Ticket 10 (`docker compose up` and the first real Run), which creates the Compose file this Ticket adds a service to.

**Status:** done

The box that starts with "By hand" is checked by following [`docs/guides/start-the-mock-crm.md`](../../guides/start-the-mock-crm.md). _2026-12-11:_ the project owner made this check and asked for the box to be ticked. The Sample external agent does not exist yet: Spec C10 gives its Compose service the same `depends_on` as the runtime's.

- [x] The Compose file of Spec C1 gains a service named `kiezstrom-crm` that builds and starts the server with its seed data.
- [x] The server is reachable at `http://localhost:8080/mcp` from the engineer's own computer only, not from the network.
- [x] The service has a health check. Compose starts the runtime only once the server answers, and the same will hold for the Sample external agent (Spec C10).
- [x] By hand: `docker compose up` starts the server, and it answers at `http://localhost:8080/mcp` (criterion 11).
- [x] No agentproof contract is touched: the server speaks MCP only.
- [x] `docs/roadmap.md` shows the Status of C2, and `AGENTS.md` has the Go build and test commands.
