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
- Each Handoff rule is a named **Handoff reason** with a description for the LLM and flags such as "before Caller verification". A Handoff reports its reason, and the Rule check "Handoff when required" compares it with the reason the Scenario expects.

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
