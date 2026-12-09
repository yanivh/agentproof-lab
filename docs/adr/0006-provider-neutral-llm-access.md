# ADR-0006: Provider-neutral LLM access, with the Judge fixed by the harness

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0004, ADR-0005
- **TL;DR:** The runtime and the harness each reach LLMs through a library that works with many AI providers, so a model is just a name in a file. The harness chooses the Judge's model, and a score is compared only with a Baseline scored by the same Judge.
- **Quality goals:** **Regression-safe**: changing the model is a one-line change in the Agent definition, so models can be compared like any other change, and comparisons across different Judges are flagged instead of trusted. **Traceable**: every turn and every Run records which model produced or scored it. **Regression-safe (cost)**: the cost of each Run is calculated from the recorded token usage, tokens being the units of text that providers charge for.

## Context

LLMs play three roles: the agent's model (in the TypeScript runtime), and the Simulated caller and the Judge (in the Python harness). The vision makes the model part of the Agent version, and requires every stage to be measurable and replaceable. Judge scores change when the Judge model changes.

## Decision

- The runtime uses the Vercel AI SDK and the harness uses LiteLLM; both are libraries that offer one way of calling the models of many providers. Models are named as `provider:model` strings: in the Agent definition for the agent, and in the harness configuration for the Simulated caller and the Judge.
- The Judge's model is set only in the harness configuration, and every Run report records it. A comparison with a Baseline scored by a different Judge model is marked not comparable.
- Where possible, the Judge comes from a different model family than the Agent under test. This reduces self-preference bias, the tendency of a model to rate answers like its own more highly. This is guidance, not a check.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| A provider-neutral library on each side (chosen) | Changing models is a setting; streaming and tool calls handled | Two libraries; features specific to one provider are harder to reach |
| Each provider's own libraries, used directly | Simplest; every feature available | Comparing models needs new code; contradicts "replaceable" |
| One separate service that passes all LLM calls through | Keys, cost records and caching in one place | One more service to run; offers only what every provider has in common, in OpenAI's format |
