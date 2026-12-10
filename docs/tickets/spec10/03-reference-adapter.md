# 03: The Reference Adapter reports the version, the sources and the usage

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 7 (the Reference Adapter) · **Acceptance criteria:** 9, 11 (one short file)

**What to build:** An Agent engineer in another team sees what reporting details adds, in about 40 lines. The Reference Adapter is one small file at the Base address `/adapter`. It does what the minimal Adapter does, and from the agent's `trace` it also reports the Agent version and the `details`. It is the answer key for the README quick start, so it carries comments that say, field by field, which check each reported field makes possible. This Ticket reports what the agent can already do: its version, its sources, timings and usage. The later Tickets fill Tool calls, the verification state and the Handoff reason as the agent gains them.

**Blocked by:** 02 (The minimal Adapter).

**Status:** ready-for-agent

- [ ] The Adapter is one file, at the Base address `/adapter`, and does not change the agent.
- [ ] It reports `agent_version` from the `trace`.
- [ ] The documents the LLM cited appear in `details.sources` with their file path, their full text as the Passage and their valid-from date (criterion 9).
- [ ] It reports `timings`, and `usage` with the token counts, when the provider's library gives them.
- [ ] It reports `sources` on every turn, as an empty list when no document was cited. `tool_calls` and `verified` follow in Tickets 04 and 05, when the agent has them.
- [ ] It carries comments that say, field by field, which check each reported field makes possible.
- [ ] Every answer passes the Adapter schema, checked against the schema file from `schemas/`.
- [ ] A line count in CI fails when the file has more than 50 lines, comments not counted (criterion 11, in part).
