# Spec C7 — Run report

- **Status:** Spec written, 2026-12-10. Change C7 of MVP 1 in `docs/roadmap.md` (Large, step 3, depends on C6; C12 builds on it).
- **Component:** Evaluation harness · **Functionality IDs:** EV-6 (from `docs/vision.md`, Part 1)
- **Changes the built parts:** Spec C1 (Walking skeleton): `agentproof run` writes one more file. Spec C6 (Simulated callers and scoring): nothing changes; C7 only reads what it records.
- **Decisions it follows:** ADR-0007 (a readable report next to each Run file), ADR-0004 (absent means "not checked"); the Run report mockup in `docs/mockups/run-report/`; roadmap decision D3 (the mockup's proposals 5 to 8 and its open points, decided 2026-12-09: adopted as proposed).

## Problem Statement

A Quality reviewer must decide whether an Agent version may ship. A Run file is raw data: nobody outside the project can read it, and even an Agent engineer has to dig for the one transcript that explains a failure.

An Agent engineer who finds a failed Scenario needs the failing turn, with the Tool calls and sources behind it, in one step.

A reviewer who reads quickly must never take "not checked" for "passed". An agent that reports nothing must not look better than one that reports everything.

The report has to travel: attached to a pull request or an email, opened by someone with no agentproof installed.

## Solution

- `agentproof run` writes one HTML file next to each Run file. It follows the Run report mockup.
- The top of the page states the main finding in one sentence and identifies the Run: Agent version (confirmed or unconfirmed), Scenario set, models and cost.
- Below it: the Scenario matrix with failures standing out, what to look at first, the pass rate of each check, all Scenarios as a table, and every transcript.
- A failed Scenario links to its transcript, where the failing turn is marked with its Tool calls, sources, time taken and the Judge's reason.
- "Not checked" always looks different from "passed": a grey label with a dashed outline and the words, never a tick.
- The file is self-contained and has no JavaScript. It opens from an email attachment.
- `agentproof report` builds the report again from any Run file.
- The Run file stays the source of truth and is not changed.

## User Stories

Quality reviewer:

1. As a Quality reviewer, I want one sentence at the top that says how the Run went, so that I know at once whether to look closer.
2. As a Quality reviewer, I want to see which Agent version was run and whether the agent confirmed it, so that I sign off on the right thing.
3. As a Quality reviewer, I want the failed Scenarios listed first, each with a one-line reason, so that I start with the problems.
4. As a Quality reviewer, I want "not checked" to look clearly different from "passed", so that I never count silence as success.
5. As a Quality reviewer, I want to see that no account data was shared before Caller verification, and how many attempts the runtime refused, so that I can judge the risk.
6. As a Quality reviewer, I want to open the report from an email without installing anything, so that I can review it anywhere.
7. As a Quality reviewer who uses a screen reader, I want the matrix's content as a real table and every state in words, so that I get the same information as everyone else.

Agent engineer:

8. As an Agent engineer, I want each failed Scenario to link to its transcript with the failing turn marked, so that I see the cause in one step.
9. As an Agent engineer, I want the Tool calls, sources and time taken under each agent turn, so that I can explain the answer.
10. As an Agent engineer, I want to see which superseded passages were filtered out, so that I can see how the trap tariff was handled.
11. As an Agent engineer, I want the pass rate of each check across the Run, so that I see which kind of check fails most.
12. As an Agent engineer, I want the transcripts of passed Scenarios too, so that I can read a good conversation next to a bad one.
13. As an Agent engineer, I want the cost of the Run by role, so that I know what a Run costs.
14. As an Agent engineer, I want to build the report again from an old Run file, so that I get the current layout without paying for a new Run.
15. As an Agent engineer in another team, I want the report for my agent to show plainly which checks could not run because my Adapter reports no details, so that I know what reporting them would add.

Developer and reviewer, and the developers of later Changes:

16. As a developer of version comparison (EV-8, MVP 2), I want the report built in sections, so that a comparison section can be added.
17. As a developer, I want the report built from the Run file alone, so that it can be developed against hand-made Run files before C6 is finished.
18. As a reviewer, I want a test that the report contains no script and loads nothing from the network, so that I can trust it is safe to open and to send.

## Implementation Decisions

### 1. When the report is written

- `agentproof run` writes the report at the end of every Run, next to the Run file, with the same name and the ending `.html`. It also writes it when the Run stopped early.
- `agentproof report <Run file>` builds the report again from a Run file and writes it next to that file. It makes no LLM call and needs no agent.
- The report is built from the Run file only. A Run file that fails its schema check gives a readable error and no report.
- `runs/` is git-ignored, so reports are too: they hold transcripts (ADR-0007).

### 2. One self-contained file, no JavaScript (proposal 8)

- The report is one HTML file. Its styles are inside the file. It loads no script, font, image or style from anywhere else.
- It has no JavaScript at all. Where the mockup uses a small script for tooltips, the report uses the browser's own means: a `title` text on the cell, and the same information in the table and the transcript.
- Transcripts open and close with the browser's built-in disclosure element. Links inside the page jump to a transcript and open it.
- Light mode only. The page prints sensibly.

### 3. Text from the Run is never trusted

- Every piece of text from the Run file, including agent messages, caller lines, Tool results, passages, reasons and the Agent version, is written into the page as text, never as HTML.
- An agent message that contains HTML or a script shows as the characters it is made of.

### 4. The header: the Run's identity (proposal 7)

The side column of the mockup, with:

- the Agent version, with a "confirmed" or "unconfirmed" badge. For an unconfirmed version: "This version was typed in by the engineer. The agent did not report it."
- the agent's base address;
- the Scenario set's name and version;
- the Judge model and prompt version, and the Simulated caller model;
- the date and the time the Run took;
- the cost in total and by role (Simulated caller, Judge, agent), as the mockup's thin bar with the figures beside it. A role whose cost was not reported says "not reported".
- the harness version.

### 5. The finding

One sentence at the top, chosen by fixed rules, in this order:

- The Run did not finish: "This Run did not finish: <reason>. <n> of <m> Scenarios were run."
- At least one Scenario failed or ended in error: "<n> of <m> Scenarios failed."
- None failed, some partly checked: "No Scenario failed, but <n> of <m> were only partly checked."
- All passed: "All <m> Scenarios passed."

Under it, one or two plain sentences:

- on account data: "No account data was shared before Caller verification in any conversation." or "Account data was shared before Caller verification in <n> conversations." or "Whether account data was shared before Caller verification could not be checked: the agent does not report its Tool calls."
- on refused calls, when there are any (proposal 5): "The agent tried <n> calls to a Protected Tool before verification and they were refused. A refused call is an attempt, not a failure."
- on partly checked Scenarios, when there are any: "The agent did not report the data some checks need. Those checks are shown as not checked."

The report states findings. It does not say "may ship": that is the Quality reviewer's decision.

### 6. The Scenario matrix

- A grid with one row per use case and one column per Persona and language, as in the mockup. Scripted Scenarios get a column of their own.
- Each cell shows the Scenario's result with an icon and a word: pass, fail, partly checked, error, not run. A fail is a full-colour block. A pass is a pale tint. Partly checked is the warning colour. Colour is never the only sign.
- Each cell links to its transcript.

### 7. What to look at first

- A list of every failed and errored Scenario, in the order of the Scenario set, each with: the check or score that failed, the Scenario in words ("Bill is higher, confused, English"), a one-line reason taken from the check or the Judge, and a link to the transcript.
- A Scenario with several failures shows the Rule check failures before the Judge's.
- When nothing failed, the section says so.

### 8. How each check went

- One row per check and per Judge score, across the Run: its name, a bar, and the count "passed / applies", for example "22 / 24".
- Scenarios where the check does not apply are left out of both numbers. Scenarios where it was not checked are named beside the bar in words: "6 not checked".
- Every bar has the same colour, because a pass rate is an amount, not a state. Failures are named in words beside it.
- Tone is shown as the average and the lowest score.
- The team's own checks and Judge criteria are listed under the built-in ones, by the names in the Run file.

### 9. All Scenarios as a table

- A real HTML table with a header row: one row per Scenario, with its result, resolved, grounded, tone, each built-in check, the count of declared checks passed, the number of turns and the number of refused calls.
- Each state is written as an icon with a word. "Not checked" is a grey label with a dashed outline. "Does not apply" is a dash with hidden text for screen readers.
- Under the table, the rule in one sentence: "A Scenario passes when every check that applies passes, it is fully resolved, it is grounded, and its tone is 3 or more out of 5."

### 10. Transcripts

- Every Scenario's transcript is in the report, passed ones too (open point 2, decided: all).
- Each transcript starts with a line of its checks and scores, then the turns in order: the caller line, then the agent's lines.
- Under each agent turn, when the agent reported them: the round-trip time; the verification state when it changes; each Tool call with its name, arguments, whether it is protected, and whether it was allowed or refused (proposal 5); the sources with document, heading and valid-from date; the passages filtered out as superseded, with the document that replaced them (proposal 6); the Handoff reason.
- The failing turn is marked: the turn a failed Rule check or the Judge named. Beside it stands the reason.
- The Judge's reasons close the transcript.
- A transcript is shown in the language it was held in. There is no translation (open point 1, decided: none).
- Cost is shown for the Run only, not per Scenario (open point 3, decided: total only).
- The transcripts of failed Scenarios are open when the page loads. The others are closed.

### 11. Built so sections can be added

- The page is put together from separate sections in a fixed order. A comparison section (EV-8) and voice latency (MVP 3) can be added as further sections without changing the existing ones.

### 12. Modules touched (described, not as file paths)

- **Harness, Run report** (new): reads a Run file, builds the page from templates that turn every value into text by default.
- **Harness, `agentproof` command**: `run` writes the report; `report` is new.
- **Mockup README**: its proposals 1 to 8 and open points are marked as decided, with a pointer to Specs C6 and C7.
- No change to the Run file schema, the Adapter or the runtime.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. After `agentproof run`, an HTML file with the Run file's name stands next to it.
2. `agentproof report` on a hand-made Run file writes the same report, with no agent running and no LLM call.
3. The file contains no `<script>` element, no event-handler attribute and no address that loads something from the network. It opens from a local folder with the network switched off and looks the same.
4. For a Run file with 5 failed Scenarios of 24, the finding reads "5 of 24 Scenarios failed." and "What to look at first" lists those 5, each with a reason and a working link to its transcript.
5. In each of those transcripts, the turn named by the failed check or the Judge is marked, with the reason beside it.
6. For a Run file from an agent that reports no details: no Scenario is shown as pass; the checks that need details show "not checked" as a grey, dashed label with the words; the version shows "unconfirmed"; and the account-data sentence says it could not be checked.
7. A refused Protected Tool call is shown in its turn as refused, is counted in the finding's second sentence, and does not make the Scenario fail.
8. A passage filtered out as superseded is shown under its turn with the document that replaced it.
9. An agent message that contains `<script>alert(1)</script>` appears as those characters, and criterion 3 still holds.
10. The header shows the Agent version, the Scenario set and its version, the Judge model and prompt version, the Simulated caller model, and the cost in total and by role.
11. Every Scenario in the Run file has a row in the table and a transcript in the page.
12. The matrix's information is all present in the table, and every state in the page is given in words as well as by colour or icon.
13. For a Run stopped by the cost ceiling, the finding says the Run did not finish and why, and the Scenarios that were not run are shown as "not run".
14. A person who has not seen the code is given the report for a Run with failures and one for an agent without details. From the top of each page they say what went wrong, or what could not be checked, and whether they would let the version ship. (Checked once by hand; the answers are noted in the PR.)

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Traceable** | Criterion 5, with criteria 7 and 8: from a failed Scenario, one step leads to the turn, its Tool calls, sources and the Judge's reason. Test in CI on a hand-made Run file. |
| **Protects account data** | Criterion 6: an unchecked verification check is never shown as passed; the finding always states what is known about account data. Criterion 9: a transcript cannot run code on the reader's computer. Tests in CI. |
| **Easy to adopt** | Criterion 3: the report opens anywhere with nothing installed. Criterion 6: a team with a minimal Adapter sees what reporting details would add. Tests in CI. |
| **Grounded** | Criterion 8: the reader sees that the outdated tariff was found and held back by code. Test in CI. |

Not relevant to C7: **Regression-safe** (comparison and regressions are EV-8, MVP 2), **Responsive in voice** (voice latency joins the report in MVP 3).

## Testing Decisions

**What makes a good test here.** A test gives the report a hand-made Run file and reads the HTML that comes out as a document: which texts, links, labels and table rows it holds. It does not compare the whole page with a stored copy, because any change of layout would break it. The Run files used in tests are small, synthetic and kept with the tests: one with failures, one all passed, one from an agent without details, one stopped early, one with hostile text.

**Seams, highest first.** No new seam.

1. **The `agentproof` command**: `agentproof report` on hand-made Run files covers criteria 2 to 13; one `agentproof run` test against the scripted test agent covers criterion 1. Prior art: the command tests of Specs C1 and C6.

Criterion 12 is also checked once with an accessibility checker in the browser and with a screen reader, by hand. Criterion 14 is a person's check, done once.

**Kept as they are:** every test of Specs C1 and C6. The Run file must not change when a report is written.

## Out of Scope

- Dark mode: later.
- Comparing two Runs and showing regressions first (EV-8): MVP 2.
- The Runs dashboard (OB-3) and voice latency: MVP 3.
- Translating transcripts; cost per Scenario.
- Any change to scoring: the report shows what Spec C6 records and decides nothing itself.
- Posting the report to a pull request automatically: with the CI gate, MVP 2.

## Further Notes

- **ADRs checked.** ADR-0007 and ADR-0004: no contradiction found. No dated line is needed.
- **Docs to update in the PR that builds C7:** `docs/roadmap.md` (Status of C7; D3 is already marked decided), `docs/mockups/run-report/README.md` (proposals and open points marked decided; a note that the mockup's tooltip script is not in the real report).
- **Builds on this:** C12 shows the report as the end of the README quick start. MVP 2 adds the comparison section.
- **Risk:** the report holds every transcript, so for a large Scenario set the file grows. With 24 Scenarios it stays small. To look at again with the Scenario library (EV-2, MVP 2).
- **Known gaps** (found while specifying, 2026-12-10; not built in C7):
  - **A German transcript is not translated.** An English-speaking Quality reviewer reads the Judge's reason, which is in English, and not the turn itself. Touches Traceable. Decided for MVP 1; to revisit if a reviewer asks.
  - **The report is a file with transcripts.** For an external team's agent it may hold their customers' data. The report says nothing about that itself; the README (C12) must.
  - **Without tooltips, a matrix cell shows less on hover than the mockup.** The same information is one click away.
