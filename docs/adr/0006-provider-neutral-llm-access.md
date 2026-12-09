# ADR-0006: Provider-neutral LLM access, with the Judge fixed by the harness

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0004, ADR-0005
- **TL;DR:** The runtime and the harness each reach LLMs through a library that speaks to many providers, so a model is just a name in a file; the Judge's model is chosen by the harness and a score is only compared with a Baseline scored by the same Judge.
- **Quality goals:** **Regression-safe** — changing the model is a one-line diff in the Agent definition, so models can be compared like any other change; comparisons across different Judges are flagged instead of trusted. **Traceable** — every turn and Run records which model produced or scored it. **Regression-safe (cost)** — cost per Run is computed from recorded token usage.

## Context

Three LLM roles exist: the agent's model (TypeScript runtime), the Simulated caller and the Judge (Python harness). The vision makes the model part of the Agent version and requires every stage to be measurable and replaceable. Judge scores move when the Judge model moves.

## Decision

- The runtime uses the Vercel AI SDK; the harness uses LiteLLM. Models are named as `provider:model` strings, in the Agent definition for the agent and in the harness configuration for the Simulated caller and the Judge.
- The Judge's model is set only in the harness configuration and is recorded in every Run report. A comparison with a Baseline scored by a different Judge model is marked not comparable.
- Where possible, the Judge comes from a different model family than the agent under test, to reduce self-preference bias. This is guidance, not a check.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Provider-neutral library on each side (chosen) | Model swaps are configuration; streaming and tool calls handled | Two libraries; provider-specific features one layer down |
| One provider's SDKs directly | Simplest; full feature access | Model comparison needs new code; contradicts "replaceable" |
| One LLM gateway service | Central keys, cost logging, caching | One more service; OpenAI-shaped lowest common denominator |
