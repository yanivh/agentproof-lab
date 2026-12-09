# ADR-0010: Teams declare their own checks, Personas and Judge criteria in the Scenario set

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0004, ADR-0009; roadmap D7, D8
- **TL;DR:** A team adds the checks its own field of business needs by writing them in its Scenario set file, choosing from a short fixed list of check types and writing plain sentences for the Judge. It does not need to write code or change agentproof.
- **Quality goals:** **Easy to adopt**: a team in another field gets checks that fit its own calls by editing one YAML file. **Regression-safe**: the checks are part of a reviewed file, whose version is recorded with every Run. **Protects account data**: "never says" checks can catch account data in a transcript, even when an agent reports no details.

## Context

agentproof must be easy for engineers to use with their own agents and their own checks. Until now the plan had four fixed Rule checks and a Judge with three fixed criteria (resolution, groundedness, tone). Two of the four Rule checks had no data to work from. A use case in the Scenario set (ADR-0009) did not say which Tool should be called or with which arguments. And the Adapter did not say when Caller verification had succeeded. A team outside the energy business could change only free text.

## Decision

- **Personas** are described in the Scenario set: each has a name and a short description of how the caller behaves. The starter set describes "calm" and "confused", and a team adds its own in the same way.
- **Each use case may list its own checks**, chosen from a short fixed list of check types:
  - *Tool called*: a named Tool was called, optionally with given argument values.
  - *Tool not called*: a named Tool was never called.
  - *Says*: a given text appears in the agent's messages.
  - *Never says*: a given text never appears in the agent's messages.
- **Each use case may add Judge criteria** as plain sentences, such as "The agent names the earliest cancellation date." The Judge scores each one as met or not met, next to its three standard criteria.
- **Built-in Rule checks stay**: "Caller verification before account data" and "Handoff when required" run wherever they apply. The first one uses the Adapter's optional `verified` flag (ADR-0004).
- **Absent means "not checked"** here as well: a Tool check against an agent that reports no Tool calls is "not checked", never "passed".
- Checks written as code are left for later, in case this list proves too short.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Checks declared in the Scenario set (chosen) | No code to write; one file to review; works the same for every agent, in any language | Limited to the check types on the list |
| Checks as Python functions that the harness loads | Any check is possible | Teams must write and maintain Python; checks can no longer be understood at a glance; the harness has to run code written by others |
| Judge criteria only, no new Rule checks | Simplest | An LLM would judge things that a fixed check could decide exactly and at no cost |

## Consequences

- The Scenario set schema in C1 includes Personas and the checks; C6 runs them; the starter set (C8) and the Scenario template use them.
- A new check type is an additive change to the Scenario set format: it adds something and breaks nothing. So once the format is past version 0, the list can grow without breaking existing files.
- Roadmap decision D7 (marker values in the mock CRM data) can be written as "never says" checks.
