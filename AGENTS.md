# AGENTS.md

Instructions for AI coding agents working in this repository. People should start with `README.md`.

## The project in two sentences

agentproof is an open-source tool that makes customer-service agents measurable. It tests each Agent version against Simulated callers through one Adapter and scores it before it ships. Kiezstrom, a fictional Berlin energy supplier, is the Reference agent.

**Stage:** the architecture is settled (ADRs 0001–0009). MVP 1 is cut into Changes in `docs/roadmap.md`; the next step is the Spec of C1, the Walking skeleton. There is no application code yet, so do not write any until a Spec or Ticket asks for it.

## Read before changing anything

| File | Why |
|---|---|
| `CONTEXT.md` | The glossary. Use its terms exactly, in code, docs and messages, and never the words listed under _Avoid_. A new concept gets a glossary entry before it gets a name. |
| `docs/vision.md` | What we build, the quality goals, the MVPs and the open questions |
| `docs/roadmap.md` | The Changes of each MVP, what each depends on, their status and the open decisions. Update a Change's status in the PR that writes its Spec or finishes it. |
| `docs/adr/` | Decisions that bind all work. Code that contradicts an ADR is wrong; to change course, write a new ADR that supersedes the old one. |
| `docs/templates/` | Templates for ADRs, Specs, the roadmap, coding standards and PR descriptions |

## Rules that come from the ADRs

- **One language per component**, joined only by contracts (ADR-0001): `runtime/` TypeScript, `harness/` Python, `kiezstrom/` mock CRM in Go, `sample-agent/` Python with FastAPI. No code is shared across languages. Contracts live as JSON Schemas in `schemas/`.
- **Every agent is evaluated through the Adapter** (`POST /turn`, ADR-0004), the Reference agent included. Never give the harness a shortcut into the runtime or the Kiezstrom CRM.
- **Absent means "not checked", never "passed".** A check whose data an agent did not report must never count as passed.
- **Tools are MCP tools; Skills are built into the runtime** (ADR-0002). The runtime refuses a Protected Tool before Caller verification. Do not move that enforcement into the prompt.
- **An agent is one Markdown file kept in git** (ADR-0005). The Reference agent's file is `kiezstrom/agents/kiezstrom.md`; its versions are its git history. Never create copies per version.
- **No database server** (ADR-0007). The harness writes JSON files and queries them with DuckDB; the runtime uses one SQLite file.
- **Recency is enforced in code, by Subject** (ADR-0008), not left to the LLM.
- **Scenario sets are YAML** (ADR-0009), expanded per Persona and language by the harness.

## Data

- Kiezstrom data is synthetic, and only synthetic data goes in this repository: no real customer, personal or partner data, in code, tests, documents or fixtures.
- Run files (`runs/`) are git-ignored, because transcripts of an external team's agent may hold their customers' data. Baselines hold scores only, never transcripts.
- API keys go in a git-ignored `.env`; commit only `.env.example`.

## Writing documentation

- Write in plain language and sentence case, using the glossary's terms.
- Put a product question in the open questions of `docs/vision.md`, and a hard-to-reverse technical decision in a new ADR (`docs/adr/NNNN-short-title.md`, following `docs/templates/adr.md`, naming the Quality goals it serves).
- Mockups go in `docs/mockups/<name>/`, with a `README.md` that says which questions the mockup answers.

## Git

- Work on a branch off `main` and open a pull request; never commit to `main` directly.
- Use the PR template in `docs/templates/pr-description.md`.

## Agent skills

### Issue tracker

Issues, Specs and Tickets live in GitHub Issues on `yanivh/agentproof-lab`, used through the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Specs and Tickets

`to-spec` writes the Spec in the shape of `docs/templates/spec.md`, not the skill's own template, and `to-tickets` names the Spec's numbered Implementation Decisions in each Ticket. Both apply the `ready-for-agent` label.

### Domain docs

Single-context: the glossary is `CONTEXT.md` and the ADRs are in `docs/adr/`. See `docs/agents/domain.md`.

## Commands

None yet. Add the build, test and run commands for each component here when its code exists.
