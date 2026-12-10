# 02: The Adapter and Agent definition contracts

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 1, 2, 3, 13 (Agent definitions) · **Acceptance criteria:** 14 (for these two contracts)

**What to build:** The two contracts an agent is built against exist as JSON Schemas, version 0: the Adapter, with every field the later Changes need, and the Agent definition. Each has at least one valid and one invalid example file next to it. An Agent engineer runs `agentproof check` on an Agent definition and is told the wrong field. The draft Kiezstrom Agent definition is edited only as far as needed to pass its schema.

**Blocked by:** 01 (The Scenario set, Run file and Harness configuration contracts, and `agentproof check`).

**Status:** ready-for-agent

- [ ] The two schemas are JSON Schema files (draft 2020-12) in `schemas/`. Each carries version 0 and has at least one valid and one invalid example file next to it.
- [ ] The Adapter schema holds the request, with `conversation_id` and `text`, and every answer field of decision 2: `messages`, `ended`, `agent_version` and `details` with `tool_calls`, `sources`, `filtered_sources`, `handoff_reason`, `verified`, `timings` and `usage`.
- [ ] `messages` and `ended` are required. `messages` may be empty only when `ended` is set. `ended` is `null`, `"handoff"` or `"completed"`. `details` and every field in it are optional.
- [ ] Nothing in the Adapter schema forbids `as_of` in the request, a field it does not know, or a stage name other than `total_ms` in `timings`.
- [ ] The Agent definition schema holds the fields of decision 3. `name` may hold only small letters, digits and hyphens. A header's value in `tools` names an environment variable.
- [ ] Every valid example of the two contracts passes and every invalid one fails, with the field named (criterion 14, in part). Decision 15 runs `agentproof check` on every schema's example files, the Adapter's included.
- [ ] For an Agent definition, `agentproof check` checks the frontmatter and that the body is not empty. It does not contact MCP servers.
- [ ] `kiezstrom/agents/kiezstrom.md` passes `agentproof check`. Its only edits: `lookup_tool: get_customer` is added and `one_customer_per_conversation` is removed.
- [ ] The harness package's copy of the schema files holds these two as well.
- [ ] The tests run the `agentproof` command and read its exit code and messages. They call no LLM.
