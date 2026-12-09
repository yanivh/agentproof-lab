# agentproof-lab

**agentproof** makes customer-service agents measurable: every change to a prompt, a document or a model is tested against simulated callers and scored before it ships.

It is an open-source tool (Apache 2.0) with three parts:

- **Agent runtime** — build grounded customer-service agents for text and voice, with Knowledge search, Caller verification and Handoff built in.
- **Evaluation harness** — run Scenarios with simulated callers, score them with rule checks and an LLM judge, compare agent versions, gate CI, and pressure-test agents with the Voight-Kampff suite.
- **Adapter** — a documented connection so agents built on any stack can be evaluated too.

**Kiezstrom**, a fictional Berlin electricity and gas supplier with synthetic documents and a mock CRM, is the reference agent that shows every check working end to end.

> **Status:** architecture settled (ADRs 0001–0010); no code yet. MVP 1 is cut into 12 Changes in [`docs/roadmap.md`](docs/roadmap.md); next stage: the Spec of C1, the Walking skeleton.

## Planned MVPs

| MVP | What it delivers |
|---|---|
| 1 — Grounded agent, evaluated through the Adapter | The Kiezstrom agent answers over text with sources; `agentproof run` scores it, or any text agent, and writes a Run report |
| 2 — Regression protection, pressure tests and voice | Version comparison, baselines, a CI gate, knowledge metrics, the Voight-Kampff suite over text, and browser voice calls |
| 3 — Voice evaluation and observability | Simulated voice callers, the Voight-Kampff suite over voice, a text-vs-voice report, traces and a runs dashboard |

## Where things will live

One monorepo, one folder per component:

| Folder | What | Language |
|---|---|---|
| `harness/` | Evaluation harness and the `agentproof` command | Python |
| `runtime/` | Agent runtime: Knowledge search, Caller verification, Handoff | TypeScript |
| `kiezstrom/` | The Reference agent: `agents/kiezstrom.md` (its Agent definition), `documents/`, `scenarios/`, and the mock CRM with its Tools as an MCP server | Markdown, YAML, Go |
| `sample-agent/` | The Sample external agent, a second Kiezstrom agent on another stack | Python (FastAPI) |
| `schemas/` | JSON Schemas for the Adapter, Agent definitions, Scenario sets and Run files | JSON |

**Agent definitions** are Markdown files kept in git. The one to test before release is the file on your pull-request branch: `kiezstrom/agents/kiezstrom.md` for the Reference agent. Its earlier versions are its git history. There is an example in [ADR-0005](docs/adr/0005-agent-definition-markdown-frontmatter.md).

## Documents

- [`docs/vision.md`](docs/vision.md) — the product, its components, quality goals and the MVPs
- [`CONTEXT.md`](CONTEXT.md) — the glossary: one agreed word per concept
- [`docs/adr/`](docs/adr/) — architecture decisions
- [`docs/roadmap.md`](docs/roadmap.md) — the Changes of each MVP, their order and the open decisions
- [`docs/mockups/run-report/`](docs/mockups/run-report/) — a mockup of the Run report, with screenshots
- [`docs/templates/`](docs/templates/) — templates for the vision, ADRs, roadmap, Specs, coding standards and PR descriptions

## Naming

The repository is `agentproof-lab`; the command-line tool and package are `agentproof` (for example `agentproof run`, `agentproof vk`, `agentproof baseline`).
