# 05: The Agent definition template

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 6 · **Acceptance criteria:** 10

**What to build:** An Agent engineer in another team has an Agent definition to start from that is short and not tied to energy. One commented Markdown file under `examples/library/`, next to the Scenario template, defines a city library's help desk, with two small documents in a folder beside it. As it stands it needs no MCP server and runs on the runtime with the same keys as Kiezstrom.

**Blocked by:** Spec C3, Ticket 04 (Handoff with a Handoff reason); Spec C4, Ticket 08 (The check by hand with real models).

**Status:** ready-for-agent

- [ ] Every field of the frontmatter has a comment in plain words: what it does, whether it is optional, and what happens when it is left out.
- [ ] The example agent has Knowledge search on two documents, opening hours and the borrowing and renewing rules, written in the Knowledge document format.
- [ ] It has Handoff with two reasons of its own, `complaint` and `human_requested`, and a prompt of about ten lines.
- [ ] Caller verification and an MCP server are shown as commented-out blocks, with a note on what to fill in: the server's address, the header that names an environment variable, the Protected Tools, the verification fields and the lookup Tool.
- [ ] A short text at the top says how to check the file with `agentproof check`, how to start the runtime with it, and that an Agent definition holds no secrets.
- [ ] `agentproof check` accepts the template as it stands, and the schema job in CI checks it (criterion 10, in part).
- [ ] The two documents pass the runtime's check-only start.
- [ ] By hand: the runtime starts with the template and answers a question about opening hours with a source (criterion 10).
