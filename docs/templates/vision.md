# <Project> Vision

How to use this template:

- Copy it to `docs/vision.md` at the Vision stage (method page "Vision"). Write in plain words; leave gaps where you do not know yet; later questions will fill them.
- **Part 1** describes the whole product; **Part 2** cuts it into a series of MVPs, each useful on its own. In Adopt mode, MVPs already built stay in Part 2 with status "Built".

## Part 1 — The product

### Purpose

- The problem, who has it, and the decisions the product supports.
- What exists today and which of its limitations the product removes.

### Users

- The roles (primary, secondary) and what each needs to do on its own. "Everyone" is not a role.
- For each role: what it is allowed to see and to change.

### Main workflows

- A workflow is what a user does, step by step, across Components.
- A few workflows, numbered W1, W2, ..., each written as a user story: "As a <role>, I want to <do something>, so that <result>."
- Below each story, the main steps, each naming the Component it uses.

### Scope

- What the product provides: its Components and their functionalities.
- The Components, how they connect, and the principles that shape them (for example: settings instead of custom code).
- Who the product must work for (for example several cities or customers) and which kinds of data they deliver.
- Then one subsection per Component, and an overview table.

#### Component 1 — <name>

- **Purpose**: what it does.
- **Input** / **Output**: what it receives and produces.
- **Functionalities**:
  - **<ID>-1 <name>** — one sentence on what it does. The MVPs describe it in detail.
  - **<ID>-2 <name>** — ...

#### Component 2 — <name>

- ...

#### Overview by MVP

| Component | MVP 1 | MVP 2 | Later |
|---|---|---|---|
| <Component> | <ID>-1, <ID>-2 | <ID>-3 | <ID>-4 |

### Out of scope

- What the product never covers, and why. Postponed items go under "Later" in the overview table.

### Success criteria

- Signs that the product is useful, which a non-developer can judge.

| Criterion | Example | How we check it |
|---|---|---|
| <what must be true> | <a concrete case> | <a check someone can run> |

### Software quality goals

- 3 to 6 properties beyond what the product does (traceability, performance, security, ...). "How we check it" must name a check someone can run.

| Goal | Example situation | How we check it |
|---|---|---|
| **<name>.** <what the product must achieve> | <a concrete case> | <a check someone can run> |

### Open questions

- Each with the person who answers it; technical ones marked "for Architecture".

## Part 2 — MVPs

- One section per MVP, in order. The headings mean the same as in Part 1, for this MVP only.
- Functionalities keep their Part 1 ID. Each one becomes one Change in `docs/roadmap.md`.

### MVP <N> — <name>

- **Status**: Planned | In progress | Built
- **Target date**:

#### Purpose

#### Users

#### Main workflows

- The workflows of this MVP, numbered MVP<N>-W1, MVP<N>-W2, ..., as user stories. They are more detailed than the product workflows of Part 1 and need not match them one to one.

#### Scope

##### Component <name>

- **Purpose**: what the Component does in this MVP.
- **Input** / **Output**: the actual inputs and outputs (files, formats, sites).
- **Functionalities**:
  - **<ID>-1 <name>** — what the user or system can do, specific to this MVP.

#### Out of scope

- Functionality IDs left for a later MVP, or switched off in this one.

#### Success criteria

#### Software quality goals

#### Open questions

#### Status

- For a built or in-progress MVP: what works, known gaps, links to the Specs.
