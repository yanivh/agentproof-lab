# ADR-0005: An Agent definition is one Markdown file with YAML frontmatter

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002, ADR-0004
- **TL;DR:** Each agent on the Agent runtime is a single Markdown file whose header holds its settings and whose body is its prompt, checked against a published schema before the agent starts.
- **Quality goals:** **Regression-safe** — one file per Agent version diffs and reviews like code, and its content feeds the Agent version hash (ADR-0004). **Traceable** — every turn record points at exactly one definition file. **Protects account data** — Protected Tools and Handoff rules are declared, so they can be enforced and checked instead of buried in prose.

## Context

Agents are versioned files, not UI settings. An Agent definition holds a long prose prompt, which reviewers read most, and structured settings: Skills switched on, MCP servers, Protected Tools (ADR-0002), Handoff rules, languages and the model. Some Handoff rules ("caller reports danger") cannot be detected by code; only the LLM can recognise them.

## Decision

- An Agent definition is one Markdown file: YAML frontmatter for the settings, the Markdown body for the prompt.
- The frontmatter is validated against a published JSON Schema; the runtime refuses to start an invalid definition.
- An agent has **one definition file, and git is its history**: the Reference agent's is `kiezstrom/agents/kiezstrom.md`. There are no copies per version (`kiezstrom-v1.md`, `kiezstrom-v2.md`). The version to test before release is the file on the pull-request branch; an older version is the same file at an earlier commit, identified by its Agent version hash (ADR-0004).
- Each Handoff rule is a named **Handoff reason** with a description for the LLM and flags such as "before Caller verification". A Handoff reports its reason, and the Rule check "Handoff when required" compares it with the reason the Scenario expects.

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

The frontmatter is checked against the JSON Schema in `schemas/`; the body is the prompt. Changing any line, a document in `kiezstrom/documents`, or the model produces a new Agent version.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Markdown with YAML frontmatter (chosen) | Prompt reads and diffs as prose; one file per version | Large settings are cramped in frontmatter |
| Pure YAML | One format | Long prompts in YAML block scalars diff badly and break on indentation |
| YAML settings plus a separate prompt file | Clean separation | Two files make one version; easy to change half of it |
| TypeScript code | Types and autocomplete | Can import anything, so the agent is no longer fully visible or hashable |

## Consequences

- The Adapter reports the Handoff reason with a Handoff, so Rule checks can judge external agents' Handoffs the same way.
- If settings outgrow frontmatter, the escape hatch is a schema-validated include, not a second format.
