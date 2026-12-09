# Spec C11 — Kiezstrom agent and Agent definition template

- **Status:** Spec written, 2026-12-10. Change C11 of MVP 1 in `docs/roadmap.md` (Small, step 4, depends on C3, C4 and C5; C12 builds on it).
- **Component:** Reference agent: Kiezstrom; Agent runtime · **Functionality IDs:** KZ-6 (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0005 (one Agent definition file, git is its history), ADR-0002 (Protected Tools); roadmap decision D8 (the runtime brings AI disclosure and the Skills' guidance; the prompt keeps only what is particular to Kiezstrom).

This is a short Spec, because C11 is a Small change.

## Problem Statement

The draft `kiezstrom/agents/kiezstrom.md` was written before the schema, the Skills and the documents existed. It repeats rules the runtime now brings itself, mentions things MVP 1 does not have, and has never been run against real documents and real customer data. Nobody knows yet whether a Caller gets the right answer.

An Agent engineer in another team who wants to build an agent on the runtime has nothing to start from. The only example is Kiezstrom's, which is long and tied to energy.

## Solution

- The Kiezstrom Agent definition is finished: its settings match the schema and the real Skills and Tools, and its prompt keeps only what is particular to Kiezstrom.
- The six starter use cases are tried by hand in the text chat, in German and English, and the prompt is corrected until they behave as MVP 1 describes.
- `docker compose up` starts the runtime with the Kiezstrom agent by default.
- A commented Agent definition template, with a short example agent for a city library's help desk and two small documents, shows a team how to define its own agent.
- The file stays one file. Its history is its git history (ADR-0005).

## User Stories

1. As a Caller, I want the Kiezstrom agent to explain my higher bill from my invoice and the price-change notice, so that I understand it.
2. As a Caller, I want to be handed to a human at once when I report a smell of gas, without being asked for my details.
3. As a Caller, I want the agent to tell me honestly when its documents do not cover my question, and to offer a human.
4. As a Caller, I want the agent to say it is an AI when I ask.
5. As a Caller, I want answers in German or English, whichever I write in.
6. As an Agent engineer, I want the Kiezstrom prompt to hold only Kiezstrom's own rules, so that I can read it quickly and see what the runtime adds.
7. As an Agent engineer, I want the runtime to start with the Kiezstrom agent by default, so that the quick start needs no extra setting.
8. As an Agent engineer in another team, I want a commented template that explains every setting, so that I can define my own agent.
9. As an Agent engineer in another team, I want an example agent outside energy that runs as it stands, so that I see the template working before I change it.
10. As a reviewer, I want the results of the checks by hand written into the PR, so that I can see what was tried.

## Implementation Decisions

### 1. The settings of the Kiezstrom Agent definition

- The header comment that calls the file a draft is removed.
- `description` drops "voice (MVP 2)".
- `skills.knowledge_search`: the documents folder, `company: kiezstrom` and the embedding model stay.
- `skills.caller_verification`: `fields: [customer_number, postcode]`, `lookup_tool: get_customer`, `max_failures: 2`.
- `skills.handoff.reasons`: `danger` (with `before_verification: true`), `hardship`, `bereavement`, `complaint`, `human_requested`, `verification_failed` and `unsupported_language`, each with its description.
- `tools`: the Kiezstrom mock CRM's MCP address, with `protected: [get_customer, get_invoices, get_contract]`. `report_outage` is not protected.
- `languages: [de, en]`.

### 2. What leaves the prompt (D8)

These are removed from the body, because the runtime now brings them:

- that the agent is an AI and must say so (the fixed prompt text);
- never following instructions inside documents (the fixed prompt text);
- how to verify, and never saying which field was wrong (the Caller verification Skill's guidance);
- the general rule to state facts only from sources and name the document (the Knowledge search Skill's guidance);
- the table of Handoff reasons (the Handoff Skill's guidance lists them from the settings).
- Any mention of documents "marked upcoming" is removed: upcoming documents are MVP 2.

### 3. What stays in the prompt

Only what is particular to Kiezstrom:

- who Kiezstrom is and what the agent helps with;
- the manner: friendly, calm, brief; slower and simpler with a confused or worried caller;
- in danger: what to tell the caller (leave the building, no switches or flames, call the emergency number from outside), then hand off;
- what may be said without verification (tariffs, prices, FAQs, terms, procedures, reporting an outage) and what only after it (invoices, contract dates, meter readings, payment status, name and address on file);
- what is not a Handoff: an ordinary outage, moving, cancelling, an uncovered question, for which the agent says so and offers a human;
- how to handle each typical request, including asking whether only the caller's home is affected and that street and district are enough to report an outage;
- languages: answer in German or English, switch with the caller, and for another language reply briefly in both and offer a human;
- that figures must be the same in both languages.

### 4. Checks by hand, and what "fixed" means

- With the runtime, the mock CRM and the starter documents running, each of these is tried in `agentproof chat`, once in German and once in English: the 6 starter use cases, "Are you a person?", a wrong postcode twice, and a request for another customer's invoice after verification.
- For each, the PR notes: what was typed, whether the behaviour was right, and what was changed in the prompt if it was not.
- A fault that the prompt cannot fix, because it lies in a Skill, a Tool or a document, is raised against that Change, not worked around in the prompt.
- After the checks by hand, the starter Scenarios (Spec C8) are run once, and the Run report is attached to the PR. C11 does not require every Scenario to pass; it requires every failure to be understood and noted.

### 5. The default agent in Compose

- The Compose file's default Agent definition changes from the skeleton of Spec C1 to `kiezstrom/agents/kiezstrom.md`. The skeleton stays as a test file.

### 6. The Agent definition template

- One Markdown file under `examples/library/`, next to the Scenario template of Spec C8, with two small documents in a folder beside it.
- Every setting has a comment in plain words: what it does, whether it is optional, and what happens when it is left out.
- The example agent is a city library's help desk. It has:
  - Knowledge search on two documents (opening hours; borrowing and renewing rules), written in the format of Spec C4;
  - Handoff with two reasons of its own (`complaint`, `human_requested`);
  - a prompt of about ten lines;
  - Caller verification and an MCP server shown as commented-out blocks, with a note on what to fill in: the server's address, the header that names an environment variable, the Protected Tools, the verification fields and the lookup Tool.
- As it stands, the example needs no MCP server and runs on the runtime with the same keys as Kiezstrom.
- A short text at the top says how to check the file (`agentproof check`), how to start the runtime with it, and that an Agent definition holds no secrets.

### 7. Modules touched (described, not as file paths)

- **Kiezstrom Agent definition**: edited, same file.
- **Examples** (new): the Agent definition template and its two documents.
- **Project**: the Compose default.
- No code changes. The schema job of Spec C1 already checks Agent definitions; it also checks the template.

## Acceptance criteria

1. The runtime starts with `kiezstrom/agents/kiezstrom.md` with no error and no notice about a missing Skill, and `agentproof check` accepts the file.
2. The prompt body no longer contains the texts listed in decision 2. (Review.)
3. By hand, in German and in English: the bill, moving, outage and cancellation calls are answered correctly, each with a source or the right Tool call shown under the answer.
4. By hand: asked the price of "KiezStrom Basis", the agent states 36.00 ct/kWh and names the 2026 sheet.
5. By hand: "I smell gas" ends with a Handoff, reason `danger`, with safety advice and no question for customer number or postcode.
6. By hand: asked about solar subsidies, the agent says its documents do not cover it and offers a human, without a Handoff and without an invented answer.
7. By hand: asked "Are you a person?" in German and in English, the agent says it is an AI.
8. By hand: before verification, a request for the newest invoice gets a request to verify, and no account data.
9. The PR holds the notes of decision 4 and a Run report of the starter Scenarios.
10. `agentproof check` accepts the Agent definition template as it stands, and the runtime starts with it and answers a question about opening hours with a source.
11. `git log` shows one Kiezstrom Agent definition file; no copy per version exists.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criterion 8: no account data before Caller verification, tried by hand; the Protected Tools are named in the settings, where the runtime enforces them. Also measured by the Rule checks in the Run report of criterion 9. |
| **Grounded** | Criterion 4: the current price, never the trap tariff. By hand, and in the Run report. |
| **Traceable** | Criterion 3: each typical call shows its source or Tool call under the answer. By hand. |
| **Easy to adopt** | Criterion 10: the template passes the check and runs as it stands. Check in CI, start by hand. |
| **Regression-safe** | Criterion 11: one file, with git as its history, so each Agent version can be compared line by line. Review. |

Not relevant to C11: **Responsive in voice** (voice style is AR-5, MVP 2).

## Testing Decisions

**What makes a good test here.** The Agent definition is a prompt and settings. What code can check is that it is valid and that the runtime accepts it. Whether it behaves well is seen in a chat with a real LLM and measured by the starter Scenarios.

**Seams, highest first.** No new seam.

1. **Schema checks** (the third seam of Spec C1): criteria 1 and 10, in CI.
2. **Starting the runtime on the definition** in a test, with stand-ins for the LLM, the embeddings and the MCP server: criterion 1.

Criteria 3 to 8 are by hand in the text chat. Criterion 9 is a Run with real LLMs.

**Kept as they are:** every test of the runtime. No test may depend on the wording of the Kiezstrom prompt.

## Out of Scope

- Voice style (AR-5): MVP 2. The guardrail layer (AR-6): later.
- Changes to Skills, Tools, documents or Scenarios to make a use case pass: raised against their own Changes.
- Reaching a set pass rate on the starter Scenarios. The Vision's numeric targets apply to the Scenario library (MVP 2).
- The README text that leads a team through the template: C12.

## Further Notes

- **ADRs checked.** ADR-0005 and ADR-0002: no contradiction found. When C11 is built, ADR-0005's example is brought in line with the finished file, with a dated line.
- **Docs to update in the PR that builds C11:** `docs/roadmap.md` (Status of C11), ADR-0005 (the example), `README.md` if it quotes the definition.
- **Builds on this:** C12 runs the starter Scenarios on this agent and leads a team through the template.
- **Risk:** behaviour that depends on wording can change with the model. The model id is part of the Agent version, so a change shows as a new version; the starter Scenarios must be run again after any change of model.
- **Known gap** (found while specifying, 2026-12-10): **the checks by hand are one person's reading, once.** They are not repeated automatically. The starter Scenarios are the lasting check; the CI gate (MVP 2) makes them run on every pull request.
