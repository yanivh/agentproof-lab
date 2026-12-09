# ADR-0001: One language per component, joined only by contracts

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002
- **TL;DR:** The Agent runtime is written in TypeScript, the Evaluation harness in Python, the Kiezstrom mock CRM and Tools in Go, and the sample external agent in Python with FastAPI; they talk only over documented protocols, never by sharing code.
- **Quality goals:** **Easy to adopt** — teams install only the Python harness, and the sample external agent shows an Adapter written in a different language from the runtime. **Traceable** and **Regression-safe** indirectly — because the Reference agent can only be reached through the Adapter, it is measured exactly as any other agent is.

## Context

agentproof is built with a fixed stack: Go, TypeScript/Node.js, Python/FastAPI and MCP. The vision demands that every agent, the Reference agent included, is evaluated through the Adapter with no shortcut. One maintainer builds MVP 1, so each extra language must earn its place.

## Decision

Each component is written in exactly one language, and components meet only at process boundaries with a published contract:

| Component | Language |
|---|---|
| Agent runtime (AR, KS, CH), runtime side of the Adapter | TypeScript on Node.js |
| Evaluation harness and the `agentproof` CLI, including the text chat `agentproof chat` | Python |
| Sample external agent (MVP1-W5) | Python with FastAPI |
| Kiezstrom mock CRM and Kiezstrom Tools | Go, as an MCP server |

## Options considered

| Option | Pros | Cons |
|---|---|---|
| One language per component (chosen) | Each language does what it is best at; the language boundary enforces "every agent through the Adapter"; adopters install only the harness | Four deployables in MVP 1; contracts must be defined once and shared as schemas, not code |
| Python everywhere | One toolchain; voice frameworks fit natively | Uses only part of the chosen stack; "no shortcut" becomes a discipline instead of a structure |
| TypeScript everywhere | One toolchain | Weak evaluation tooling; Python teams get a Node CLI |

## Consequences

- No library is shared across languages. The Adapter contract and the turn record are defined as language-neutral schemas, and each side generates or writes its own types.
- Docker Compose is required from MVP 1 to start the runtime, the Go MCP server and the sample agent with one command.
- *2026-12-09, amended at the Roadmap stage:* the text chat (AR-2) moved from the runtime to the harness, as `agentproof chat`, because it is an Adapter client like a Simulated caller and must reach any agent, as the Vision says. The one-language-per-component decision is unchanged.
- Voice (MVP 2) runs in the TypeScript runtime, which narrows the choice of voice framework to ones with good Node.js support or a thin custom layer.
