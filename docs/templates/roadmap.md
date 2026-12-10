# <Project> Roadmap

How to use this template:

- Claude drafts `docs/roadmap.md` in this shape at the Roadmap stage (method page "Roadmap"). Write in plain words; fill in or delete every `<...>` placeholder.
- Sections marked *(Adopt mode)* are only for a project that existed before it used the method.

> <Mode: New project | Adopt mode>, <date>; aligned with `docs/vision.md` and `CONTEXT.md` on <date>.
>
> The product is described in Part 1 of `docs/vision.md`; Part 2 cuts it into a series of MVPs.
> **MVP <N> — <name>** is <Planned | In progress>: <one sentence on what is built and what is left>.
> <Any deliberate difference from the method, with the ADR that records it. Delete if none.>

## How to read this

- A **Change** is one piece of work that delivers something you can see or use.
- A **Small change** can be described in a few sentences and touches only one part of the project. It is built straight away, without a Spec.
- A **Large change** needs a **Spec** first: a GitHub issue that says what the software must do and how we check it. When the Spec is written, its issue number goes into the Change's Status.
- An **ADR** (Architecture Decision Record) is a short document in `docs/adr/` that records one technical decision and why it was taken, for example ADR-0012.
- **<X>1, <X>2, ...** are the Changes of MVP <N>. <Say where the letter comes from, for example "C" for Change or the first letter of the MVP's name.>
- **Functionality IDs** (<ID>-1, <ID>-2, ...) are those of Part 1 of `docs/vision.md`. Each Change names the ones it delivers.
- <*(Adopt mode)* **S1, S2, ...** are the Specs of the parts already built, written afterwards from the code.>

## Before adding new work (for people and agents)

This file is the record of what is built and what is planned. Before proposing a new Change or writing a new Spec, read, in this order:

1. **This file**: "Already built" (what exists, with its known gaps) and "Changes" (what is planned or done).
2. The Specs it links to: what each Change or part must do.
3. `docs/vision.md` (scope and Quality goals), `CONTEXT.md` (agreed words) and the ADRs named in the tables.

A new Change must not repeat something listed as built. If it builds on a known gap, name the gap.

**Keep it current.** Every PR that writes a Spec for a Change or finishes one updates this file in the same PR: the Change's **Status**, and "Already built" when something new is built or a gap is closed.
Status values: *Planned* · *Spec written (link)* · *In progress* · *Done*.

## Already built *(Adopt mode)*

What existed before the project used the method. A gap that matters becomes a Change below, with its own Spec if it is Large.

| # | Part | What it does | Component | Functionality IDs | Known gaps | Main sources (ADRs, code folders) | Status |
|---|---|---|---|---|---|---|---|
| [S1](<link to its Spec>) | <name> | <one sentence> | <Component of the Vision> | <ID>-1, <ID>-2 | <the main gaps; the full list is in the Spec> | ADR-<NNNN>; `<folder>/` | Built, in MVP <N> \| Built, preliminary, not in an MVP |

## Changes of MVP <N>

One section like this per MVP being planned, in the order of Part 2 of `docs/vision.md`.

**MVP <N> — <name>** (`docs/vision.md`, Part 2): <two or three sentences: who uses it, for what, where it runs>. Target: <date or milestone>.

**How to read a Change.** Each Change opens with four parts: *Problem* says why it exists, *Solution* how it is approached, *Success* what would show it worked, and *Amount of work* what must be built. Everything else is folded under *Technical details*: *Scope* (what belongs to the Change and what does not), *Context* (the ADRs and Specs it touches), *Dependencies* (what must exist first), *Open decisions* (what its Spec has to settle), *Later-MVP boundary* (what must not be made impossible) and *Position* (when it can start).

### Ground rules that apply to every Change

- <A rule every Change of this MVP follows, for example "Mock data only" or "Configuration, not code: customers differ only in their settings".>
- **Nothing blocks a later MVP**: <the later MVPs or functionalities that must stay possible>.

### Overview

| # | Change | Owns | Functionality IDs | Track | Depends on | Status |
|---|---|---|---|---|---|---|
| <X>1 | <name> | <what this Change alone is responsible for> | <ID>-1 | Large | — | Planned |
| <X>2 | <name> | <...> | <ID>-2, <ID>-3 | Small | <X>1 | Planned |

Every functionality of MVP <N> in Part 2 of `docs/vision.md` belongs to exactly one Change.

---

### <X>1 · <name> (Large)

**Status:** <Planned | Spec written (link to the Spec in `docs/specs/`) | In progress (<date>: what is built so far, with PR numbers) | Done (<date>; PR #NN)>

**Problem.** <What is wrong or missing today, and for whom. Two or three sentences.>

**Solution.** <How the Change approaches it, in words a user understands.>

**Success.**

- <Something someone can check, without reading code.>

**Amount of work.** <What must be built or changed, as a short list in one sentence.>

<details>
<summary><b>Technical details</b>: scope, context, dependencies, open decisions, later-MVP boundary, position</summary>

**Scope.** In <X>1: <...>. **Not** in <X>1: <...>.

**Context.** <ADRs, Specs, issues and code folders it touches.>

**Dependencies.** <Changes that must exist first, or "None".>

**Open decisions.** <Decision D<n> below, or what its Spec must settle. Delete if none.>

**Later-MVP boundary.** <What this Change must not make impossible.>

**Position.** <Step of "Order of work"; what it unblocks.>

</details>

---

### <X>2 · <name> (Small)

**Status:** Planned

**Problem.** <...>

**Solution.** <...>

**Success.** <...>

**Amount of work.** <...>

A Small change keeps the same headings, but its *Technical details* hold only what applies: often Scope, Dependencies and Position. Its few sentences here are all Implement needs, so say what is left out.

## How the Changes depend on one another

One box per Change, grouped by Component; arrows mean "cannot be specified or built without". End with the milestone the MVP aims at.

```mermaid
flowchart TD
    subgraph C1["<Component 1>"]
        direction TB
        X1["<b><X>1</b> <name><br/><i>Large</i>"]
        X2["<b><X>2</b> <name><br/><i>Small</i>"]
        X1 --> X2
    end

    subgraph C2["<Component 2>"]
        direction TB
        X3["<b><X>3</b> <name><br/><i>Large</i>"]
    end

    REL{{"<Milestone><br/><date>"}}
    X2 --> REL
    X3 --> REL

    classDef done fill:#e6f4ea,stroke:#1a7f37,color:#17692f
    classDef milestone fill:#14293e,stroke:#14293e,color:#fff
    class REL milestone
```

<One or two sentences that explain the colours and arrow styles used.>

## Order of work

Target: <milestone and date>.
**Risk:** <what could make the target slip, for example the number of Large changes before the date. Delete if none.>

| Step | Changes and tasks | May run in parallel |
|---|---|---|
| 1 | **<X>1** <name> | <Specs that can be written now; tasks that are not Changes> |
| 2 | **<X>2** <name> | <...> |

Each Large change gets its Spec before it is built. Tasks that are not Changes (reviews, user tests, measurements) are issues on the MVP's milestone.

## Open decisions

Recorded so that no Change silently assumes an answer.

| # | Decision | Blocks | Depends on | Who decides |
|---|---|---|---|---|
| D1 | <the question, and what is already decided around it> | <X>1, <X>3 | — | <name or role, and where it is decided, for example in a Spec> |

## Later

Not planned yet; after MVP <N>. See "Later MVPs" in `docs/vision.md`.

- <Work that came up during planning and belongs to a later MVP, with the issue number if there is one.>
