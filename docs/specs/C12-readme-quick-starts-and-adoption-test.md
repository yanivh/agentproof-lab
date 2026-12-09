# Spec C12 — README quick starts and adoption test

- **Status:** Spec written, 2026-12-10. Change C12 of MVP 1 in `docs/roadmap.md` (Small, step 5, depends on C7, C8, C10 and C11; it is the MVP 1 demo).
- **Component:** all; this Change proves the Vision's success criteria · **Functionality IDs:** none of its own (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (adopters install only the harness), ADR-0004 (Adapter), ADR-0007 (Run files stay out of git); the Vision's packaging decision (`uvx` from git, `docker compose up`, keys in `.env`); roadmap decision D9 (the licence, still open).

This is a short Spec, because C12 is a Small change.

## Problem Statement

agentproof is only "easy to adopt" if a person who has never seen the code gets a first Run report from the README alone, in under 30 minutes. Today the README describes a plan. It does not tell anyone what to type.

An Agent engineer who wants to build their own agent on the runtime, with their own documents and Tools, has no path to follow either.

Nobody has yet tried. Until a new person has been timed, "easy to adopt" is a hope.

## Solution

- The README gets a first quick start: start everything, install the harness, write an Adapter for the Sample external agent, run the starter Scenarios, open the Run report.
- It gets a second, shorter path: run your own agent on the runtime from the Agent definition template, with a Scenario set of your own.
- A short CONTRIBUTING file says how to work on agentproof itself.
- One person new to the code follows the first path while being timed. What slowed them down is fixed, and the time is recorded.
- Both Kiezstrom agents get a Run report on the same starter Scenarios, as the MVP 1 demo.

## User Stories

1. As an Agent engineer in another team, I want to go from the README to a first Run report on an external agent, writing a small Adapter on the way, so that I learn what my own agent will need.
2. As an Agent engineer, I want a short path for my own agent on the runtime, so that I can try it with my own documents and Tools.
3. As an Agent engineer in another team, I want to be told that Run files and reports hold transcripts and must stay out of git, so that I do not publish my customers' data.
4. As Yaniv, I want the adoption time measured and written down, and a Run report for each Kiezstrom agent on the same Scenarios, so that "easy to adopt" and the MVP 1 demo are facts.

## Implementation Decisions

### 1. What the reader needs first

The README opens the quick start with a short list: Docker with Compose; `uv`; an Anthropic API key and an OpenAI API key, with one line on what each is used for and a rough cost of the quick start, taken from the measured starter Run. It says the keys go into `.env`, copied from `.env.example`, and that `.env` is never committed.

### 2. The first quick start: evaluate an external agent

Numbered steps, each with the exact command and what the reader should see:

1. Copy `.env.example` to `.env`, fill in the keys, and run `docker compose up`. Seen: the mock CRM, the runtime and the Sample external agent are up.
2. Talk to the Sample external agent through its own chat endpoint with one `curl` line. Seen: an answer. This is "your agent" for the rest of the path.
3. Run the harness with `uvx`, straight from the git repository, and chat through the minimal Adapter with `agentproof chat`. Seen: the same agent, now through the Adapter.
4. Write an Adapter. The reader opens the starting file in the reader's Adapter slot (Spec C10), is shown the request and the answer the contract asks for, and fills in the mapping. The README shows the minimal version in full, about 15 lines, and says the Reference Adapter is the answer key.
5. Run a part of the starter Scenarios against the reader's Adapter with `agentproof run --only calm.en`, which is 6 of the 24, and open the Run report. Seen: scores for resolution and tone; the `says` checks decided, and the Handoff check decided wherever no Handoff is expected; the checks that need details shown as "not checked"; the version unconfirmed. The README says how to run all 24 afterwards and roughly how long that takes.
6. Add `details` and the version to the Adapter, or switch to the Reference Adapter, and run again. Seen: the checks that need details are now decided and the version is confirmed.

- The README then explains in a few lines how to read the report: the finding, the matrix, "not checked", and where the transcripts are.
- It says in one clearly marked line that `runs/` holds transcripts, is git-ignored, and must stay out of git for a team's own agent.
- It says that the services are open to the reader's own computer only and have no login, so they must not be opened to a network as they are; and that a secret for the reader's own agent goes into a header in the Harness configuration, never into the agent's address.
- It says why the Sample external agent may score differently from the Kiezstrom agent: it has all documents in its prompt and leaves recency to its LLM.

### 3. The second path: your own agent on the runtime

Shorter, for a reader who wants to build on the runtime:

1. Copy the example under `examples/library/`: the Agent definition template, its documents and the Scenario template.
2. Point the definition at your documents, and, if you have one, at your MCP server; name your Protected Tools and verification fields.
3. Check the files with `agentproof check`.
4. Start the runtime with your Agent definition, by setting its path in `.env`. The files must lie inside the folder Compose gives the runtime to read, which is the repository's folder unless `.env` names another (Spec C1, decision 16).
5. Chat with it, then run your Scenario set and open the Run report.

- The README links to the Knowledge document format guide (Spec C4) and to the two templates, and does not repeat them.
- It names what the runtime does not do yet: MCP over stdio, and voice.

### 4. The rest of the README

- The status line says what works in MVP 1, in place of "there is no code yet".
- "Where things will live" becomes "Where things live" and names the five schemas and the `examples/` folder.
- The licence sentence stays as it is until D9 is decided. C12 adds no LICENSE file.

### 5. CONTRIBUTING

A short file: how to run each component's tests (pointing to the commands in `AGENTS.md`), that tests make no LLM calls, that work happens on a branch with a pull request and the PR template, that only synthetic data may be committed, and where the glossary and the ADRs are.

### 6. The adoption test

- **Who:** one person who has not seen the code or the docs, and who can write a little Python. Invited personally, since the repository has no licence yet (D9).
- **Before the clock starts:** Docker and `uv` are installed and the two keys are at hand. The README's list (decision 1) names these, so they are not part of the 30 minutes.
- **The clock:** starts when the tester opens the README and stops when the Run report of step 5 is open in their browser. The tester writes the Adapter themselves and may look at the Reference Adapter, as the README allows.
- The Run inside the clock is the 6 Scenarios of step 5, not all 24, so that the test measures the README and not how long 24 conversations take. If that Run alone takes more than 5 minutes, that is a finding to fix before the test is repeated.
- **The observer** says nothing and helps with nothing. They note the time at each step and every place the tester stops, rereads or guesses.
- **Passed:** under 30 minutes, with no help.
- **Afterwards:** every stumbling point is fixed in the README, an error message or a default, in the same PR or a follow-up one that is named.
- **If the time is over 30 minutes:** the fixes are made and the test is repeated with another new person. C12 is not done until one test passes.
- **Recorded:** the date, the time taken per step and in total, and the stumbling points and their fixes, in a short adoption test note under `docs/`, without the tester's name unless they agree. The roadmap's Status for C12 names the total time.

### 7. The MVP 1 demo

- With real LLMs, the starter Scenarios are run once against the Kiezstrom agent and once against the Sample external agent through the Reference Adapter.
- The two Run reports are kept for the demo. They are not committed, because Run files and reports stay out of git; the README shows a screenshot of each top section instead, made from these Runs.
- The time and cost of each Run are written into the adoption test note, as the first real figures for the "< 10 min, < €2" target of MVP 2.

### 8. Modules touched (described, not as file paths)

- **README**: the two quick starts, the prerequisites, how to read a report, the status and folder sections.
- **CONTRIBUTING** (new).
- **Docs**: the adoption test note (new); two screenshots.
- **Small fixes** found by the test, in whatever component they belong to: messages, defaults, the reader's Adapter starting file. Anything larger is raised against its own Change.

## Acceptance criteria

1. One person new to the code reaches a Run report on the Sample external agent from the README alone in under 30 minutes, with their own Adapter, and the time is recorded in the adoption test note.
2. Every command in the first quick start, copied as written on a clean checkout with the keys set, does what the README says it will.
3. The Run of step 5 shows the checks that need details as "not checked" and the version as unconfirmed; the Run of step 6 shows them decided and the version confirmed.
4. Both Kiezstrom agents have a Run report on the same starter Scenarios, with the same Scenario set version in the header of each.
5. Following the second path as written, the template's example agent starts on the runtime, answers in the chat, and gets a Run report from the Scenario template.
6. The README says that Run files and reports hold transcripts and stay out of git, and `runs/` is still git-ignored.
7. The README and CONTRIBUTING hold no key, no real data, and no statement that agentproof is open source before D9 is decided.
8. The README's status, its folder table and `docs/vision.md` agree with what was built and with the ADRs.
9. Every stumbling point from the adoption test is either fixed or listed with the Change that takes it.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Easy to adopt** | Criterion 1: README to first Run report on the Sample external agent within 30 minutes, timed once, by a person who has not seen the code. |
| **Protects account data** | Criterion 6: the reader is told that transcripts stay out of git, and the repository enforces it for `runs/`. Review. |
| **Traceable** | Criterion 3: the reader sees for themselves that reporting details turns "not checked" into decided checks with Tool calls and sources behind them. By hand, in the adoption test. |
| **Regression-safe** | Decision 7: the time and cost of a full starter Run are measured on both agents and written down, as the starting figures for the CI gate's target. By hand. |

Not relevant to C12: **Grounded** (measured by the starter Scenarios, not by this Change), **Responsive in voice** (MVP 2).

## Testing Decisions

**What makes a good test here.** The thing under test is the README. The real test is a person following it. A machine can only check that its commands still work.

**Seams, highest first.** No new seam.

1. **The adoption test** (decision 6): criteria 1, 3 and 9. By hand, once per MVP.
2. **Walking both paths on a clean checkout**, by the author, before the tester does: criteria 2, 4 and 5. By hand, with real LLMs.

Criteria 6 to 8 are review. Nothing in C12 runs in CI beyond what the other Changes already run; the commands the README uses are covered by their own tests there.

**Kept as they are:** every test of every component.

## Out of Scope

- Publishing the harness on PyPI: later.
- Cloud deployment and Terraform: later.
- The LICENSE file and inviting outside users: blocked by D9, not part of C12.
- A docs website, videos, and translations of the README.
- New functionality. A missing piece found by the test is raised against its own Change.

## Further Notes

- **ADRs checked.** No contradiction found. No dated line is needed.
- **Docs to update in the PR that builds C12:** `README.md`, `CONTRIBUTING.md` (new), `docs/roadmap.md` (Status of C12 with the measured time; MVP 1's status), `docs/vision.md` (MVP 1's Status line, and nothing dated), `AGENTS.md` (the stage).
- **Builds on this:** the MVP 1 demo. MVP 2's roadmap starts from the measured Run time and cost.
- **Risk:** a tester's computer differs from the author's: another operating system, an older Docker, a company network that blocks image downloads. The prerequisites list must name the versions that were tried. One failed test for such a reason is a finding to fix, not bad luck.
- **Known gaps** (found while specifying, 2026-12-10):
  - **One tester is one sample.** The Vision asks for one timed test per MVP; a second tester on another operating system would say more. Touches Easy to adopt.
  - **Without a licence (D9), nobody outside may lawfully use the code.** The adoption test can run with an invited person; announcing agentproof cannot happen before D9.
  - **The 30 minutes do not include installing Docker and `uv` or getting API keys.** For a person who has none of them, the real time is longer. The README says so.
