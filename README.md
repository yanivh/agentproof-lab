# agentproof-lab

**agentproof** makes customer-service agents measurable. Every change to an agent's prompt, documents or model is tested against Simulated callers and scored before it ships. A Simulated caller is an AI model that plays a customer calling in.

It is meant to be an open-source tool under the Apache 2.0 licence, which lets anyone use and change it. The licence is not in place yet: the repository has no LICENSE file until roadmap decision D9 is settled. It has three parts:

- **Agent runtime**: a framework for building customer-service agents for text and voice. Their answers are grounded, meaning based on the team's own documents, with sources. Knowledge search, Caller verification and Handoff are built in.
- **Evaluation harness**: the part that tests agents. It runs Scenarios (test conversations) with Simulated callers and scores them with Rule checks (fixed pass/fail checks) and a Judge (an LLM, or large language model, that scores each conversation). It compares Agent versions and can act as a gate in CI, the automatic checks that run on every pull request, so a worse version is stopped before it merges. It also pressure-tests agents with the Voight-Kampff suite, a set of emotional and adversarial tests.
- **Adapter**: a documented connection, so that agents built on any stack can be evaluated too.

**Kiezstrom** is a fictional Berlin electricity and gas supplier. It has synthetic documents and a mock CRM, a fake customer database with made-up accounts. The Kiezstrom agent is the Reference agent: it shows every check working end to end.

> **Status:** the architecture is settled in ADRs 0001–0011 (architecture decision records). There is no code yet. MVP 1, the first minimum viable product, is cut into 12 Changes in [`docs/roadmap.md`](docs/roadmap.md). Each Change has a Spec in [`docs/specs/`](docs/specs/), and each Spec is cut into Tickets in [`docs/tickets/`](docs/tickets/). The next step is to build C1, the Walking skeleton: the thinnest version that joins every part.

## Planned MVPs

| MVP | What it delivers |
|---|---|
| 1 — Grounded agent, evaluated through the Adapter | The Kiezstrom agent answers over text with sources; `agentproof run` scores it, or any text agent, and writes a Run report |
| 2 — Regression protection, pressure tests and voice | Version comparison, Baselines, a CI gate, knowledge metrics, the Voight-Kampff suite over text, and browser voice calls |
| 3 — Voice evaluation and observability | Simulated callers that speak, the Voight-Kampff suite over voice, a report comparing text and voice, traces (a step-by-step record of what the agent did) and a dashboard of Runs |

## Where things will live

Everything is in one repository, with one folder per component:

| Folder | What | Language |
|---|---|---|
| `harness/` | Evaluation harness and the `agentproof` command | Python |
| `runtime/` | Agent runtime: Knowledge search, Caller verification, Handoff | TypeScript |
| `kiezstrom/` | The Reference agent: `agents/kiezstrom.md` (its Agent definition), `documents/`, `scenarios/`, and the mock CRM, whose Tools are offered through an MCP server (MCP is the Model Context Protocol, a standard way to give an agent tools) | Markdown, YAML, Go |
| `sample-agent/` | The Sample external agent, a second Kiezstrom agent on another stack | Python (FastAPI) |
| `schemas/` | JSON Schemas, machine-readable descriptions of the data format, for the Adapter, Agent definitions, Scenario sets and Run files | JSON |

**Agent definitions** are Markdown files kept in git. The version to test before release is the file on your pull-request branch; for the Reference agent that is `kiezstrom/agents/kiezstrom.md`. Its earlier versions are its git history. [ADR-0005](docs/adr/0005-agent-definition-markdown-frontmatter.md) has an example.

## Documents

- [`docs/vision.md`](docs/vision.md): the product, its components, quality goals and the MVPs
- [`CONTEXT.md`](CONTEXT.md): the glossary, with one agreed word per concept
- [`docs/adr/`](docs/adr/): architecture decisions
- [`docs/roadmap.md`](docs/roadmap.md): the Changes of each MVP, their order and the open decisions
- [`docs/specs/`](docs/specs/): one Spec per Change, saying what it must do and how it is checked
- [`docs/tickets/`](docs/tickets/): the Tickets of each Spec, one file each, with the Tickets that block them
- [`docs/mockups/run-report/`](docs/mockups/run-report/): a mockup of the Run report, with screenshots
- [`docs/templates/`](docs/templates/): templates for the vision, ADRs, roadmap, Specs, coding standards and PR descriptions

## Naming

The repository is called `agentproof-lab`. The command-line tool and package are called `agentproof`, for example `agentproof run`, `agentproof vk` and `agentproof baseline`.
