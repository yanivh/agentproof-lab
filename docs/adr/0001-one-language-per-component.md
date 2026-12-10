# ADR-0001: One language per component, joined only by contracts

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002
- **TL;DR:** Each part of agentproof is written in one programming language: the Agent runtime in TypeScript, the Evaluation harness in Python, the Kiezstrom mock CRM and Tools in Go, and the Sample external agent in Python with FastAPI. The parts talk to each other only through documented message formats, never by sharing code.
- **Quality goals:** **Easy to adopt**: teams install only the Python harness, and the Sample external agent shows an Adapter written in a different language from the runtime. **Traceable** and **Regression-safe**, indirectly: because the Reference agent can only be reached through the Adapter, it is measured in exactly the same way as any other agent.

## Context

agentproof is built with a fixed set of technologies: the languages Go, TypeScript (running on Node.js) and Python (with FastAPI, a library for building web services), plus MCP, the Model Context Protocol, an open standard for connecting an agent to outside tools. The vision requires that every agent, the Reference agent included, is evaluated through the Adapter, with no shortcut. One maintainer builds MVP 1, the first minimum viable product, so each extra language must be worth its cost.

## Decision

Each component is written in exactly one language. Components meet only where one program talks to another, through a published contract, meaning a documented format for the messages they exchange:

| Component | Language |
|---|---|
| Agent runtime (AR, KS, CH), runtime side of the Adapter | TypeScript on Node.js |
| Evaluation harness and the `agentproof` CLI, including the text chat `agentproof chat` | Python |
| Sample external agent (MVP1-W5) | Python with FastAPI |
| Kiezstrom mock CRM and Kiezstrom Tools | Go, as an MCP server |

The CLI is the command-line program that engineers type commands into. The mock CRM is a stand-in for a customer database (CRM: customer relationship management system), filled with synthetic data.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One language per component (chosen) | Each language does what it is best at; because the parts cannot share code, every agent must be reached through the Adapter; adopters install only the harness | Four separate programs to run in MVP 1; contracts must be defined once and shared as schemas, not code |
| Python everywhere | One set of tools; voice frameworks fit naturally | Uses only part of the chosen technologies; "no shortcut" depends on people following a rule instead of on the structure |
| TypeScript everywhere | One set of tools | Weak tools for evaluation; Python teams would have to use a Node.js command-line program |

## Consequences

- No library is shared across languages. The Adapter contract and the Turn record are defined as schemas that do not depend on any language, and each side generates or writes its own types from them.
- Docker Compose, a tool that starts several programs together from one file, is required from MVP 1, so that the runtime, the Go MCP server and the Sample external agent start with one command.
- *2026-12-09, amended at the Roadmap stage:* the text chat (AR-2) moved from the runtime to the harness, as `agentproof chat`. It is a client of the Adapter, like a Simulated caller, and the Vision says it must be able to reach any agent. The decision of one language per component is unchanged.
- Voice (MVP 2) runs in the TypeScript runtime. This limits the choice of voice framework to ones that work well with Node.js, or to a thin layer we write ourselves.
