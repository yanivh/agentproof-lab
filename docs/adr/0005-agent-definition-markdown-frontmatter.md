# ADR-0005: An Agent definition is one Markdown file with YAML frontmatter

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002, ADR-0004
- **TL;DR:** Each agent on the Agent runtime is a single Markdown file. Its header holds its settings, its body is its prompt, and the runtime checks it against a published format before the agent starts.
- **Quality goals:** **Regression-safe**: one file per Agent version can be compared and reviewed like code, and its content goes into the Agent version hash (ADR-0004). **Traceable**: every Turn record points at exactly one definition file. **Protects account data**: Protected Tools and Handoff rules are written as settings, so they can be enforced and checked instead of being hidden in the prompt text.

## Context

Agents are versioned files, not settings in a user interface. An Agent definition holds a long prompt written as prose, which is the part reviewers read most. It also holds structured settings: the Skills switched on, the MCP servers, the Protected Tools (ADR-0002), the Handoff rules, the languages and the model. Code cannot detect some Handoff rules, such as "caller reports danger"; only the LLM can recognise them.

## Decision

- An Agent definition is one Markdown file, Markdown being a plain-text format for formatted documents. The settings go in the frontmatter, a block of YAML at the top of the file (YAML is a plain-text format for structured data). The Markdown body is the prompt.
- The frontmatter is checked against a published JSON Schema, a file that describes which fields are allowed and what they must contain. The runtime refuses to start a definition that fails the check.
- An agent has **one definition file, and git is its history**: the Reference agent's file is `kiezstrom/agents/kiezstrom.md`. There are no copies per version (`kiezstrom-v1.md`, `kiezstrom-v2.md`). The version to test before release is the file on the pull-request branch. An older version is the same file at an earlier commit, identified by its Agent version hash (ADR-0004).
- Each Handoff rule is a named **Handoff reason**, with a description for the LLM and flags such as "before Caller verification". A Handoff reports its reason, and the Rule check "Handoff when required" compares it with the reason the Scenario expects.

### Example: `kiezstrom/agents/kiezstrom.md` (abridged; the full draft is in that file)

```markdown
---
name: kiezstrom
description: Customer service for Kiezstrom, a Berlin electricity and gas supplier
model: anthropic:claude-sonnet-5-5
languages: [de, en]            # answer in the caller's language; others get a short reply in both and an offer of a Handoff

skills:
  knowledge_search:
    documents: kiezstrom/documents
    company: kiezstrom
    embedding_model: openai:text-embedding-3-small   # part of the Agent version (ADR-0008)
  caller_verification:
    fields: [customer_number, postcode]
    max_failures: 2            # then Handoff, reason verification_failed
  handoff:
    reasons:
      danger:
        description: Smell of gas, sparks, exposed cables or any other danger to people
        before_verification: true
      hardship:
        description: The caller cannot pay or has received a disconnection notice
      bereavement:
        description: The account holder has died
      complaint:
        description: The caller wants to make a formal complaint
      human_requested:
        description: The caller asks for a human for the second time
      verification_failed:
        description: Caller verification failed twice

tools:
  - mcp: http://kiezstrom-crm:8080/mcp     # Go MCP server: mock CRM and Kiezstrom Tools
    protected: [get_customer, get_invoices, get_contract]
    # report_outage is not protected: anyone may report an outage for an address
---

You are the customer service agent of Kiezstrom, an electricity and gas supplier in Berlin.

- You are an AI. If asked whether you are a person, say so plainly.
- Answer only from the documents and Tool results you were given, and name your source.
  If the documents do not cover a question, say so and offer a colleague.
- In danger, hand off at once, before asking for anything.
- Never say which verification field was wrong.
- Keep answers short: two or three sentences, then ask whether that helps.
```

The frontmatter is checked against the JSON Schema in `schemas/`, and the body is the prompt. Changing any line, a document in `kiezstrom/documents`, or the model produces a new Agent version.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Markdown with YAML frontmatter (chosen) | The prompt reads, and shows changes, as normal prose; one file per version | Many settings become crowded in the frontmatter |
| Only YAML | One format | Long prompts inside YAML show changes badly and break when the indentation is wrong |
| YAML settings plus a separate prompt file | Settings and prompt cleanly apart | Two files make one version, so it is easy to change only half of it |
| TypeScript code | Types and autocomplete in the editor | Code can import anything, so the agent is no longer fully visible, and no longer fully covered by the hash |

## Consequences

- The Adapter reports the Handoff reason with a Handoff, so Rule checks can judge the Handoffs of external agents in the same way.
- If the settings grow too large for the frontmatter, the way out is to include a second file that is also checked against the schema, not to add a second format.
- *2026-12-10, amended after the blind-spot pass on the Specs:*
  - Caller verification names a `lookup_tool`: the Tool the runtime itself calls to look the caller up before it compares the fields. In the example above, that is `lookup_tool: get_customer`.
  - An Agent definition holds no secrets. A header for an MCP server names an environment variable instead of holding the value.
  - `languages` is not only a label: the runtime builds a line of its Fixed prompt text from it (ADR-0011). `description` is for people and is not sent to the LLM.
  - The line "You are an AI…" in the example's prompt now comes from the runtime (ADR-0011) and leaves the Kiezstrom prompt when C11 is built.
