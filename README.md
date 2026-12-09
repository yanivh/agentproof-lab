# agentproof-lab

**agentproof** makes customer-service agents measurable: every change to a prompt, a document or a model is tested against simulated callers and scored before it ships.

It is an open-source tool (Apache 2.0) with three parts:

- **Agent runtime** — build grounded customer-service agents for text and voice, with Knowledge search, Caller verification and Handoff built in.
- **Evaluation harness** — run Scenarios with simulated callers, score them with rule checks and an LLM judge, compare agent versions, gate CI, and pressure-test agents with the Voight-Kampff suite.
- **Adapter** — a documented connection so agents built on any stack can be evaluated too.

**Kiezstrom**, a fictional Berlin electricity and gas supplier with synthetic documents and a mock CRM, is the reference agent that shows every check working end to end.

> **Status:** project start. The vision is written; no code yet. Next stage: Architecture.

## Planned MVPs

| MVP | What it delivers |
|---|---|
| 1 — Grounded agent, evaluated through the Adapter | The Kiezstrom agent answers over text with sources; `agentproof run` scores it, or any text agent, and writes a Run report |
| 2 — Regression protection, pressure tests and voice | Version comparison, baselines, a CI gate, knowledge metrics, the Voight-Kampff suite over text, and browser voice calls |
| 3 — Voice evaluation and observability | Simulated voice callers, the Voight-Kampff suite over voice, a text-vs-voice report, traces and a runs dashboard |

## Documents

- [`docs/vision.md`](docs/vision.md) — the product, its components, quality goals and the MVPs
- [`CONTEXT.md`](CONTEXT.md) — the glossary: one agreed word per concept
- [`docs/templates/`](docs/templates/) — templates for the vision, ADRs, roadmap, Specs, coding standards and PR descriptions

## Naming

The repository is `agentproof-lab`; the command-line tool and package are `agentproof` (for example `agentproof run`, `agentproof vk`, `agentproof baseline`).
