# ADR-0009: A Scenario set is one YAML file, expanded by the harness

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0004, ADR-0005
- **TL;DR:** Teams describe their tests as a short list of use cases in one YAML file, and the harness turns each use case into one Scenario per Persona and language, ending each conversation by clear stop rules.
- **Quality goals:** **Easy to adopt** — the same file is the Scenario template other teams copy. **Regression-safe** — a Scenario set is a reviewed file, so its identity can be recorded with every Run and Baseline, and conversations cannot loop and blow the cost limit.

## Context

Scenarios are the harness's main input and, like the Adapter, a format other teams write. The MVP 1 starter set has 6 use cases × 2 Personas × 2 languages = 24 Scenarios.

## Decision

- A Scenario set is one YAML file: the Personas, the languages, `max_turns`, and a list of use cases. Each use case has an id, the Intent, what the caller knows (for example customer number and postcode), what a good outcome must include, and the expected Handoff reason or `none`.
- The harness expands each use case into one Scenario per Persona and language.
- A conversation ends at the first of: the agent returns `ended`; the Simulated caller says its Intent is met or clearly will not be; `max_turns` is reached, which counts as unresolved.

## Consequences

- The Scenario set file is versioned like the Adapter: additive changes only within a major version, from the MVP 1 release on (version 0 may still break before it).
- *2026-12-09:* ADR-0010 adds Personas with descriptions and optional checks per use case to the file.
