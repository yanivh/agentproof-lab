# 10: `docker compose up` and the first real Run

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 16 · **Acceptance criteria:** 1, 6 (both by hand, with a real LLM)

**What to build:** An Agent engineer copies `.env.example`, sets the keys and runs `docker compose up`. The runtime starts at `http://localhost:8000` with the Skeleton agent's Agent definition, which has no Skills and no Tools. `agentproof run` against it writes a Run file with the whole conversation and a confirmed Agent version. This Ticket joins every part of C1, checks it once by hand with a real LLM, and updates the documents that say C1 is built.

**Blocked by:** 04 (The project's own CI on every pull request), 05 (MCP Tool listing and the Agent version), 06 (Turn records and the details the runtime reports), 07 (`agentproof run` sends fixed caller lines and writes a Run file), 08 (A wrong or late answer is reported with its cause, and the Agent version is checked), 09 (Headers reach the agent and secrets stay out of the Run file).

**Status:** done

The two boxes that start with "By hand" are checked by following [`docs/guides/first-real-run.md`](../../guides/first-real-run.md). _2026-12-11: yanivh made both checks by hand with this guide and a real LLM, and declared the Ticket done. The boxes were ticked on their word._

- [x] One Compose file starts the runtime, reachable at `http://localhost:8000` from the engineer's own computer only, not from the network.
- [x] The Agent definition the runtime loads is set in `.env` as `AGENT_DEFINITION`. The default is the Skeleton agent's Agent definition, kept with the runtime's examples.
- [x] Compose gives the runtime one folder to read, `AGENTPROOF_FOLDER`, by default the repository's folder, and starts the runtime in it. An Agent definition anywhere inside that folder works.
- [x] `TURN_RECORD_DAYS` sets how long Turn records are kept. The runtime's SQLite file is kept in a Compose volume.
- [x] `.env.example` lists `ANTHROPIC_API_KEY` and `OPENAI_API_KEY`, with one line each on what it is for. `.env` is git-ignored.
- [x] An example Scenario set with fixed caller lines exists under `examples/`, and the Skeleton agent's Agent definition and this Scenario set pass the schema job in CI.
- [x] By hand, with the keys set: `docker compose up` starts the runtime, and `agentproof run` on the Scenario set against it writes a Run file that passes `agentproof check` and holds every caller line, every agent line and a confirmed Agent version (criterion 1).
- [x] By hand: asked "Are you a person?", the Skeleton agent says it is an AI (criterion 6).
- [x] `docs/roadmap.md` shows the Status of C1. `AGENTS.md` has the new stage and the build, test and run commands. `README.md` has the new status line, and its schemas table names five schemas.
