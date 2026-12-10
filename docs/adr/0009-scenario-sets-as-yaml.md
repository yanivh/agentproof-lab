# ADR-0009: A Scenario set is one YAML file, expanded by the harness

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0004, ADR-0005
- **TL;DR:** Teams describe their tests as a short list of Use cases in one YAML file. The harness turns each Use case into one Scenario per Persona and language, and ends each conversation by clear Stop rules.
- **Quality goals:** **Easy to adopt**: the same file is the Scenario template that other teams copy. **Regression-safe**: a Scenario set is a reviewed file, so its identity can be recorded with every Run and Baseline; and the Stop rules keep conversations from going round in circles and running past the cost limit.

## Context

YAML is a plain-text format for structured data that people can read and edit easily. Scenarios are the harness's main input and, like the Adapter, a format that other teams write. The MVP 1 starter set has 6 Use cases × 2 Personas × 2 languages = 24 Scenarios.

## Decision

- A Scenario set is one YAML file: the Personas, the languages, `max_turns`, and a list of Use cases. Each Use case has an id, the Intent, what the caller knows (for example customer number and postcode), what a good outcome must include, and the expected Handoff reason or `none`.
- The harness expands each Use case into one Scenario per Persona and language.
- A conversation ends at the first of these: the agent returns `ended`; the Simulated caller says its Intent has been met, or clearly will not be; or `max_turns` is reached, which counts as unresolved.

## Consequences

- The Scenario set file is versioned like the Adapter: from the MVP 1 release on, changes within a major version only add things (before the release, version 0 may still change in breaking ways).
- *2026-12-09:* ADR-0010 adds Personas with descriptions, and optional checks for each Use case, to the file.
- *2026-12-10, amended after the blind-spot pass on the Specs:* a Use case may carry a short `title` for the Run report, and `caller_lines`: a fixed list of caller lines that is sent as written, with no Simulated caller and no Persona. Ids and Persona names hold only small letters, digits and hyphens.
- *2026-12-10, second amendment:* a Use case may also carry `caller_behaviour`, plain sentences on how the caller acts in that Use case. A conversation of fixed caller lines ends when its last line has been sent and answered, which is one more Stop rule next to the three above.
