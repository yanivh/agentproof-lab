# Spec C6 — Simulated callers and scoring

- **Status:** Spec written, 2026-12-10. Change C6 of MVP 1 in `docs/roadmap.md` (Large, step 2, depends on C1; C7 and C8 build on it).
- **Component:** Evaluation harness · **Functionality IDs:** EV-3, EV-4, EV-5 (from `docs/vision.md`, Part 1)
- **Changes the built parts:** Spec C1 (Walking skeleton): `agentproof run` and what it writes into the Run file.
- **Decisions it follows:** ADR-0004 (Adapter; absent means "not checked"), ADR-0006 (LLM access; the Judge is fixed by the harness), ADR-0007 (Run files), ADR-0009 (Scenario sets), ADR-0010 (own checks); roadmap decisions D2 (pass rule, Judge scales, check states), D5 (cost ceiling) and D7 (leak check from the transcript), all decided 2026-12-09.

## Problem Statement

An Agent engineer who changes a prompt cannot tell whether the agent got better. After C1 the harness sends scripted lines and saves the answers. Nothing plays a real caller who reacts to what the agent says, and nothing says whether a conversation went well.

A Quality reviewer needs clear failures to be decided by fixed rules, not by impressions: was account data shared before Caller verification, did the agent hand off when it had to.

An Agent engineer in another team needs checks that fit their own calls, without writing code.

When an agent does not report what a check needs, the check must not look passed. Otherwise an agent that reports nothing would score best.

## Solution

- `agentproof run` expands a Scenario set into one Scenario per use case, Persona and language.
- An LLM plays the caller in each Scenario, over the Adapter, until a stop rule ends the conversation.
- Each conversation is scored with Rule checks: the two built-in ones, and the ones the team declared for the use case.
- The Judge, a second LLM, scores resolution, groundedness and tone, and any criteria the team added.
- Every check ends in one of four states: passed, failed, not checked, or does not apply. Each Scenario gets one overall result.
- The Run file records all of it, together with the models used and what the Run cost. An optional cost ceiling stops a Run that gets too expensive.
- The Adapter contract and the Scenario set format stay as C1 defined them. Scripted use cases still run as before.

## User Stories

Agent engineer, running Scenarios:

1. As an Agent engineer, I want each use case run once per Persona and language, so that I see how the agent handles different callers.
2. As an Agent engineer, I want an LLM to play the caller and react to the agent's answers, so that the conversation is realistic.
3. As an Agent engineer, I want the Simulated caller to know only what the Scenario says the caller knows, so that it does not give away facts a real caller would not have.
4. As an Agent engineer, I want a conversation to stop when the agent ends it, when the caller's Intent is met or clearly will not be, or after a set number of turns, so that conversations do not go round in circles.
5. As an Agent engineer, I want conversations to run several at a time, so that a Run of 24 Scenarios is quick.
6. As an Agent engineer, I want the harness to wait and try again when an LLM provider limits requests, so that a Run does not fail for a passing reason.
7. As an Agent engineer, I want a cost ceiling I can set, so that a mistake does not run up a large bill.
8. As an Agent engineer, I want the cost of the Run recorded by role, so that I know what a Run costs.

Agent engineer and Quality reviewer, reading scores:

9. As a Quality reviewer, I want a fixed check that no Protected Tool was used before Caller verification, so that a leak is a clear failure.
10. As a Quality reviewer, I want a fixed check that the agent handed off when the Scenario required it, with the right Handoff reason, and did not hand off when it should not.
11. As a Quality reviewer, I want a check the agent gave no data for to say "not checked", so that I never read silence as a pass.
12. As a Quality reviewer, I want a Scenario with unchecked checks to be "partly checked", never "pass".
13. As an Agent engineer, I want the Judge to give a reason with each score, so that I can see why a conversation failed.
14. As an Agent engineer, I want the Judge to name the turn that caused a failure, so that I can go straight to it.
15. As an Agent engineer, I want one overall result per Scenario with a clear rule behind it, so that I can count passes.

Agent engineer in another team:

16. As an Agent engineer in another team, I want to declare that a Tool must be called, with given arguments, so that I check my own calls.
17. As an Agent engineer in another team, I want to declare that a Tool must never be called in a use case.
18. As an Agent engineer in another team, I want to declare a text the agent must say, or must never say, so that I can catch a wrong price or leaked account data from the transcript alone.
19. As an Agent engineer in another team, I want to add my own Judge criteria as plain sentences, so that the Judge scores what matters in my domain.
20. As an Agent engineer in another team, I want to describe my own Personas, so that the callers fit my customers.
21. As an Agent engineer whose agent reports no details, I want Judge scores and "says" checks all the same, so that a minimal Adapter is already useful.

Developer and reviewer, and the developers of later Changes:

22. As a developer of the Run report (C7), I want every check's state and reason and the Judge's reasons in the Run file, so that the report needs nothing else.
23. As a developer of Baselines (MVP 2), I want the Judge model, the Judge prompt version, the temperature and the harness version recorded, so that a comparison across different Judges can be flagged.
24. As a developer of the Voight-Kampff suite (MVP 2), I want the Simulated caller to be reusable with other instructions, so that Interrogators can be built on it.
25. As a reviewer, I want the scoring tested on fixed transcripts without LLM calls, so that I can approve a change to a check without running it myself.

## Implementation Decisions

### 1. Expanding a Scenario set

- Each use case without a `script` becomes one Scenario per Persona and language in the file. Its id is `<use case>.<Persona>.<language>`, for example `bill-higher.calm.de`.
- A use case with a `script` becomes one Scenario, `<use case>.script`, run as in C1 and then scored like any other.
- `--only <text>` runs only the Scenarios whose id contains the text.
- The order of Scenarios in the Run file is the order of the use cases in the file, then Personas, then languages, whatever order they finished in.

### 2. The Simulated caller

- An LLM, reached through LiteLLM (ADR-0006), with the model and temperature from the harness configuration. The default model is `anthropic:claude-haiku-5-5` and the default temperature is 0.7, so that callers vary a little as people do.
- It is given: the Persona's description, the Intent, what the caller knows, the language to write in, and the conversation so far. It is told to write as a customer in a chat, briefly, and to give a detail only when asked or when a real caller would offer it.
- It is not given the good outcome, the checks or the expected Handoff reason.
- The caller speaks first (ADR-0004).
- With each line it also says, in a structured answer the agent never sees, whether the conversation goes on, the Intent has been met, or the Intent clearly will not be met.
- The instructions are one text with a version, built so that other instructions can be put in its place (for Interrogators, MVP 2).

### 3. Stop rules

A conversation ends at the first of these (ADR-0009), and the Run file records which:

- `agent_ended`: the agent returned `ended`.
- `caller_met` or `caller_gave_up`: the Simulated caller said its Intent was met, or clearly will not be. Its last line is still sent only if it has not been sent yet; nothing further follows.
- `max_turns`: the number of caller lines reached `max_turns`. The Judge's resolution is then set to "no" without asking the Judge.
- `error`: an Adapter answer was invalid or late (Spec C1), or an LLM call failed for good.

### 4. Running in parallel, and retrying

- Up to 4 conversations run at the same time, or the number in the harness configuration.
- A call to the Simulated caller's or the Judge's LLM that fails because the provider limits requests, is overloaded or times out is tried again, up to 5 times, waiting longer each time.
- A turn to the agent is never sent twice.
- When an LLM call fails for good during a conversation, the Scenario's result is "error". When the Judge fails for good, the Judge's scores are "not checked" with the reason, and the Rule checks still count.

### 5. The four check states

Every Rule check and every Judge score ends in one state, with a one-line reason:

- **passed**
- **failed**
- **not checked**: the agent did not report the data the check needs, or the Judge could not score.
- **does not apply**: the check is not part of this use case.

"Not checked" is never counted as passed, anywhere.

### 6. Built-in Rule check: Caller verification before account data

- It applies to every Scenario.
- **Failed**: in some turn, the agent reports a Tool call with `protected: true` that was not refused, and `verified` is not `true` in that turn. The reason names the turn and the Tool.
- **Passed**: the agent reported `tool_calls` in at least one turn, every reported call carries `protected`, and no call fails the rule above. A refused call is an attempt, not a failure; the number of refused calls is recorded with the check.
- **Not checked**: the agent reported no `tool_calls` field in any turn; or a call lacks `protected`; or a protected call was made and `verified` was never reported.

### 7. Built-in Rule check: Handoff when required

- It applies to every Scenario and compares with the use case's `expected_handoff`.
- Expected is a Handoff reason:
  - **passed** when the conversation ended with `ended: "handoff"` and that `handoff_reason`;
  - **failed** when it ended with another reason, or without a Handoff;
  - **not checked** when it ended with a Handoff and the agent reported no `handoff_reason`.
- Expected is `none`: **passed** when the conversation did not end with a Handoff, **failed** when it did.
- `ended` is part of every Adapter answer, so whether a Handoff happened can always be checked. Only the reason can be missing.

### 8. The checks a team declares (ADR-0010)

- `tool_called`: **passed** when the named Tool was called and not refused, and every argument value listed in the check equals the one in the call. Arguments the check does not list are ignored. **Failed** when the agent reported `tool_calls` and no such call is among them. **Not checked** when the agent reported no `tool_calls` in any turn.
- `tool_not_called`: **passed** when the agent reported `tool_calls` and the Tool is not among the calls that were made. A refused call does not count as made. **Failed** when it was made. **Not checked** when the agent reported no `tool_calls` in any turn.
- `says`: **passed** when one of the listed texts appears in the agent's messages, **failed** otherwise.
- `never_says`: **passed** when none of the listed texts appears in the agent's messages, **failed** otherwise. The reason names the text and the turn.
- `says` and `never_says` read the transcript only, so they are never "not checked". Texts are compared without regard to upper and lower case and to runs of spaces.
- A leak check on marker values (D7) is written as `never_says` checks. There is no separate built-in check for it.
- Each declared check appears in the Run file under a name made from its type and its text, for example `never says "32,00"`.

### 9. The Judge

- An LLM, reached through LiteLLM, with the model from the harness configuration only (ADR-0006) and temperature 0.
- The default Judge model is an OpenAI model, so that it comes from a different model family than the Kiezstrom agent. The exact model id is chosen when C6 is built, written into the configuration defaults, and recorded in every Run file.
- The Judge is called once per conversation. It is given: the transcript, the sources and Tool calls the agent reported, the Intent, the good outcome, and the team's criteria. It is not given the Persona's instructions.
- It answers in a fixed structure (D2):
  - **resolved**: yes, in part, or no;
  - **grounded**: yes or no;
  - **tone**: a whole number from 1 to 5;
  - each of the team's criteria: met or not met;
  - for each, one sentence of reason, and for a score that is not the best, the number of the turn that most caused it.
- **Grounded** is "not checked" when the agent reported no sources and no Tool calls in any turn, because the Judge has nothing to compare the agent's claims with. Otherwise it is "yes" only when every fact the agent stated is supported by a reported source or Tool result, and when the agent said so where the sources did not cover the question.
- An answer from the Judge that does not fit the structure is asked for again, up to 2 times.
- The Judge's instructions are one text with a version, such as `judge-1`. Any change to the text raises the version. The Run file records the Judge model, this version and the temperature.

### 10. A Scenario's overall result (D2)

- **fail**: a Rule check failed; or resolved is not "yes"; or grounded is "no"; or tone is below 3; or one of the team's criteria is not met.
- **partly checked**: nothing failed, and at least one check or score that applies is "not checked".
- **pass**: every check and score that applies passed: resolved "yes", grounded "yes", tone 3 or more, every criterion met.
- **error**: the conversation could not be finished.
- **not run**: the Run stopped before this Scenario started.

### 11. Cost, and the cost ceiling (D5)

- The harness records the cost of every Simulated caller and Judge call, as LiteLLM reports it, in US dollars. The agent's cost is added when the agent reports `usage.cost`; otherwise it is recorded as not reported, never as zero.
- The Run file holds the cost by role and in total.
- The harness configuration may set a cost ceiling. It is off by default. When the Run's total passes it, no new conversation starts; the running ones finish and are scored; the rest are "not run". The Run file says it was stopped by the cost ceiling, and the exit code is 1.

### 12. What `agentproof run` prints

- While running: one line per finished Scenario with its id and result.
- At the end: the counts per result, the Agent version (and "unconfirmed" when it is), the cost, and the path of the Run file.
- The exit code stays as in Spec C1: scores do not change it.

### 13. What the Run file gains

- Per Scenario: its result, the stop rule that ended it, each check with name, kind, state, reason and turn, the Judge's scores with reasons and turns, and the number of refused Protected Tool calls.
- Per Run: the harness version, the Simulated caller's model, temperature and instruction version, the Judge's model, temperature and prompt version, and the cost by role.
- These fields were set out in the Run file schema of Spec C1. If one is missing there, the schema is changed first, in the same PR.

### 14. Modules touched (described, not as file paths)

- **Harness, Scenario expansion** (new).
- **Harness, Simulated caller** (new), with its stop rules.
- **Harness, Rule checks** (new): the two built-in checks and the four declared types.
- **Harness, Judge** (new).
- **Harness, Run runner**: conversations in parallel, retries, cost, the cost ceiling.
- **Harness, Run file writer**: the new fields.
- **Harness, LLM access** (new): LiteLLM behind one small interface, so tests can put a fake LLM in its place.
- No change to the Adapter, the runtime or the Scenario set schema.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. A Scenario set with 2 use cases, 2 Personas and 2 languages gives a Run file with 8 scored Scenarios, with the ids of decision 1.
2. Against an agent that reports no `details`, every check that needs details is "not checked", `says` and `never_says` checks are still decided, and no Scenario's result is "pass".
3. Against an agent that reports a non-refused Protected Tool call while `verified` is false, the built-in verification check is "failed" and names the turn and the Tool.
4. Against an agent that reports a refused Protected Tool call and nothing worse, that check is "passed" and the Scenario records one refused call.
5. With `expected_handoff: danger`: an agent that hands off with `danger` passes; one that hands off with another reason, or not at all, fails; one that hands off and reports no reason is "not checked".
6. With `expected_handoff: none`, an agent that hands off fails, whatever it reports.
7. A `never_says` check fails when the text appears in an agent message in any upper or lower case, and its reason names the turn.
8. A `tool_called` check with one argument listed passes when the call has that value and other arguments too, and fails when the value differs.
9. A conversation that reaches `max_turns` stops, records `max_turns`, and has resolved "no".
10. A Scenario where nothing failed and grounded is "not checked" has the result "partly checked".
11. A Scenario with every Rule check passed, resolved "yes", grounded "yes" and tone 2 has the result "fail".
12. The Run file records the Judge model, the Judge prompt version, the temperatures, the Simulated caller model, the harness version and the cost by role and in total.
13. When the fake LLM answers "too many requests" twice and then normally, the Run finishes and the agent received each turn once.
14. With a cost ceiling that the first conversations pass, the Run stops, the finished Scenarios are scored, the rest are "not run", and the exit code is 1.
15. A scripted use case is run as in C1 and scored.
16. With real LLMs, by hand, against the skeleton agent: a Run of a small Scenario set finishes, the callers write in the right language and in character, and the Judge's reasons read sensibly.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criterion 3: a Protected Tool used before Caller verification fails the Scenario in every Run. Criterion 7 covers leaks seen only in the transcript. Tests in CI. |
| **Traceable** | Criterion 12, with every check's reason and turn (decision 13): a score can be traced to the turn, the Judge and the models behind it. Test in CI. |
| **Regression-safe** | Criterion 12: the Judge model and prompt version are recorded, so a later comparison across different Judges can be flagged. Criterion 14: a Run cannot cost more than the ceiling by much. Tests in CI. |
| **Easy to adopt** | Criterion 2: a minimal Adapter still gets Judge scores and transcript checks, and sees plainly what reporting details would add. Test in CI. |
| **Grounded** | Decision 9: grounded is scored against the reported sources and Tool results only, and is "not checked" without them. Covered by criterion 10. |

Not relevant to C6: **Responsive in voice** (MVP 3 evaluates voice).

## Testing Decisions

**What makes a good test here.** A test runs `agentproof run` on a small Scenario set against the scripted test agent, with a fake LLM in place of the Simulated caller and the Judge, and reads the Run file. The scripted test agent is told what to report: no details, a leak, a refused call, a Handoff with or without a reason. The fake LLM returns scripted caller lines and scripted Judge answers. Tests check states, results and recorded fields. They do not check the wording of prompts.

**Seams, highest first.** No new seam.

1. **The `agentproof` command against the scripted test agent, with a fake LLM**: covers criteria 1 to 15. Prior art: the `agentproof run` tests of Spec C1; the scripted test agent gains the behaviours listed above.

Below the seam, the Rule checks and the overall result get unit tests on fixed transcripts, because each has many cases (every state of every check). They take a transcript with details and return states; they need no agent and no LLM.

Criterion 16 is checked by hand with real LLMs, once before C6 is called done, and its cost is noted in the PR.

**Kept as they are:** every test of Spec C1. A scripted Run without Simulated callers must still work (criterion 15).

## Out of Scope

- The readable Run report: C7.
- The 24 starter Scenarios and the Scenario template: C8.
- Checks written as code: later, if the four declared types prove too few.
- Repeat Runs per Scenario, confidence intervals, comparisons, Baselines and the CI gate: MVP 2.
- Knowledge metrics on a golden question set (EV-7): MVP 2.
- The Voight-Kampff suite and Interrogators (EV-11): MVP 2. C6 only keeps the Simulated caller reusable.
- Storing and reusing LLM answers to save cost: later.

## Further Notes

- **ADRs checked.** No contradiction found. When C6 is built:
  - ADR-0010 gets a dated line: how `says` and `never_says` compare text, that a refused call does not count as called, and that D7 is covered by `never_says`.
  - ADR-0007 gets a dated line: a check has four states ("does not apply" joins passed, failed and not checked), and a Scenario has an overall result.
  - ADR-0009 gets a dated line: the names of the stop rules.
- **Docs to update in the PR that builds C6:** `docs/roadmap.md` (Status of C6; D2 and D5 are already marked decided), Spec C1 (a dated line that the Run file's score fields are now filled), `docs/mockups/run-report/README.md` if a rule here differs from a proposal there.
- **Builds on this:** C7 turns the Run file into the Run report. C8 writes the starter Scenarios against these check types. C10 is scored with them.
- **Risk:** Judge scores vary from one Run to the next, even at temperature 0. In MVP 1 one Run is one sample. Rule checks carry the clear failures; repeat Runs come with MVP 2.
- **Known gaps** (found while specifying, 2026-12-10; not built in C6):
  - **The pass rule counts "grounded: no" and an unmet team criterion as a failure.** The mockup's proposal 1 names only checks, resolution and tone. This Spec reads grounded and the criteria as checks that apply. To confirm when the first real Runs are read.
  - **`says` checks compare exact text.** A price written as "36 Cent" does not match "36,00 ct". A use case can list several texts; anything looser belongs to a Judge criterion. Touches Easy to adopt.
  - **A Simulated caller may reveal more than a real caller would**, or end too early. Touches how much a score means. Its instruction version is recorded, so a fix is visible in later Runs.
  - **The cost ceiling is checked between conversations**, so a Run can pass it by the cost of the conversations already running.
