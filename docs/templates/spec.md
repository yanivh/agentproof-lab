# Spec <Change ID> — <name>

How to use this template:

- `to-spec` writes the Spec in this shape, as a file in `docs/specs/`, at the Specify stage (method page "Specify"). Write in plain words; fill in or delete every `<...>` placeholder.
- Once the Change is built, keep the Spec true: add dated lines in italics and strike through gaps that are closed. Do not delete the old text.

- **Status:** <Spec written, <date> | In progress, <date> (Tickets in `docs/tickets/spec<n>/`) | Built, <date> (Tickets in `docs/tickets/spec<n>/`)>. Change <ID> of MVP <N> in `docs/roadmap.md` (<Large>, step <n>, <dependencies, or "no dependencies">; <Changes that build on it>).
- **Component:** <Component(s) of the Vision document> · **Functionality IDs:** <ID>-<n> (from `docs/vision.md`, Part 1)
- **Changes the built parts:** <the Specs of built parts it changes, for example S4 (Network Model). Delete if none.>
- **Decisions it follows:** ADR-<NNNN> (<topic>), ADR-<NNNN> (<topic>).

## Problem Statement

<The problem, from the user's point of view: who has it, what goes wrong today, and why it matters. One short paragraph per side of the problem.>

## Solution

<The solution, from the user's point of view, as a short list. Say what stays unchanged, especially for existing users and data.>

## User Stories

Grouped by role. Numbered across all groups, so each story keeps one number.

<Role, in the situation it is in>:

1. As a <role>, I want <something>, so that <benefit>.
2. ...

<Another role or situation>:

3. As a <role>, I want <something>, so that <benefit>.

<Developer and Reviewer, and the developers of later Changes that build on this one>:

4. As a reviewer, I want <a check I can trust>, so that I can approve the change without running it myself.

## Implementation Decisions

Numbered, so that Tickets, tests and reviews can name them ("decision 3").

### 1. <decision, as a short title>

- <What was decided, precisely enough to build without a new decision.>
- <Exact texts users see (messages, labels) when they matter, quoted in full.>
- <Which ADR it follows, or which earlier decision it replaces, with the date.>

### 2. <decision>

- ...

### <n>. Modules touched (described, not as file paths)

- <Each module and what changes in it. Say when no new screen, endpoint or seam is added.>

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. <Given a situation, what the user or the API observes.>
2. ...

**Quality goals of MVP <N> (`docs/vision.md`, Part 2), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **<Quality goal>** | <Criterion <n>, or a check written here: what is checked, how, and where (test in CI, UI test, code review)> |

Not relevant to <Change ID>: **<Quality goal>** (<why, in a few words>).

## Testing Decisions

**What makes a good test here.** <What the tests observe (results, screens, API answers, reports) and what they do not check (internal details). Where each test starts from, for example a throwaway data folder with Mock data.>

**Seams, highest first.** <Say whether the Change adds a seam; prefer existing ones.>

1. **<seam>**: <what it covers (acceptance criteria <n> to <m>), the Mock data or reference values it needs, how expected values are recorded>. Prior art: <similar tests in the code>.
2. ...

**Kept as they are:** <tests the Change must not delete or weaken, and where a test moves if it relied on something that changes>.

## Out of Scope

- <What this Change does not do, and which Change or later MVP does it. Match what `docs/roadmap.md` leaves out of this Change.>

## Further Notes

- **ADRs checked.** <For each ADR the Change touches: whether it agrees, and the dated line it gets under "Later changes" when the Change is built. Or: "no contradiction found".>
- **Docs to update in the PR that builds <Change ID>:** <Specs of built parts, `docs/roadmap.md` (the Change's Status), guides>.
- **Builds on this:** <later Changes and what they need from this one.>
- **Risk:** <what could break, and in which PR it must be handled. Delete if none.>
- **Known gaps** (found while specifying or splitting into Tickets, <date>; not built in <Change ID>):
  - **<gap>.** <What happens, which Quality goal it touches, and whether a later Change takes it.>

**Words in the code:** <the Glossary term> is `<name in the code>`; ... Delete if the code uses the Glossary's words.
