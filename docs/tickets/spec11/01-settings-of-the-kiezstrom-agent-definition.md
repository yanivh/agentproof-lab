# 01: The settings of the Kiezstrom Agent definition match the real Skills and Tools

**Spec:** C11 — Kiezstrom agent and Agent definition template (`docs/specs/C11-kiezstrom-agent-and-agent-definition-template.md`) · **Implementation Decisions:** 1 · **Acceptance criteria:** 1, 11

**What to build:** The Kiezstrom agent starts on the runtime with every Skill switched on and its real Tools. The frontmatter of the Kiezstrom Agent definition is finished: Knowledge search on the starter documents, Caller verification, the Handoff reasons, the mock CRM's Tools with the Protected Tools named, and the languages. The file stays one file, and its history is its git history.

**Blocked by:** Spec C3, Ticket 06 (Proof against the real mock CRM, and the check by hand); Spec C4, Ticket 08 (The check by hand with real models); Spec C5, Ticket 05 (CI reads all 16 documents in, and the set is reviewed).

**Status:** ready-for-agent

- [ ] The header comment that calls the file a draft is removed, and `description` drops "voice (MVP 2)".
- [ ] `skills.knowledge_search` keeps the documents folder, `company: kiezstrom` and the embedding model.
- [ ] `skills.caller_verification` has `fields: [customer_number, postcode]`, `lookup_tool: get_customer` and `max_failures: 2`.
- [ ] `skills.handoff.reasons` holds `danger` (with `before_verification: true`), `hardship`, `bereavement`, `complaint`, `human_requested`, `verification_failed` and `unsupported_language`, each with its description.
- [ ] `tools` names the Kiezstrom mock CRM's MCP address, with `protected: [get_customer, get_invoices, get_contract]`. `report_outage` is not protected.
- [ ] `languages` is `[de, en]`.
- [ ] `agentproof check` accepts the file, in CI (criterion 1, in part).
- [ ] A test starts the runtime on the definition, with stand-ins for the LLM, the embeddings and the MCP server: it starts with no error and no notice about a missing Skill (criterion 1).
- [ ] `git log` shows one Kiezstrom Agent definition file; no copy per version exists (criterion 11).
- [ ] No test depends on the wording of the Kiezstrom prompt.
