# Spec C10 — Sample external agent

- **Status:** Spec written, 2026-12-10. Change C10 of MVP 1 in `docs/roadmap.md` (Large, step 3, depends on C1, C2 and C5 to be built; four of its acceptance criteria are checked later, once C6, C7, C8 and C9 exist; C12 builds on it).
- **Component:** Adapter; Evaluation harness (workflow MVP1-W5) · **Functionality IDs:** none of its own; it shows AD-1 and AD-2 on an agent outside the runtime (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (one language per component; no shared code), ADR-0004 (Adapter); roadmap decision D4 (all starter documents go into its prompt; no search of its own).

## Problem Statement

agentproof claims to evaluate any agent, built on any stack. With only the Kiezstrom agent on agentproof's own runtime, that claim is untested: nobody has seen a Run report for an agent agentproof did not build.

An Agent engineer in another team needs to see what an Adapter looks like for an agent like theirs: one that already has a chat endpoint of its own and knows nothing about agentproof. They also need to see what the Adapter is worth: what a Run report shows with a minimal Adapter, and what it shows when the Adapter reports details.

Two stacks that serve the same company on the same data should be comparable on the same Scenarios. Today there is only one.

## Solution

- A second Kiezstrom agent, written in Python with FastAPI. It has its own prompt, its own loop of LLM calls and its own chat endpoint. It shares no code with the runtime.
- It uses the same mock CRM through MCP and the same starter documents. It has no search: all documents are in its prompt.
- It verifies callers and hands off in its own code, by the Kiezstrom rules.
- Two Adapters connect it to agentproof, each in its own small file:
  - a **minimal Adapter** that passes on only the messages and whether the conversation ended;
  - the **Reference Adapter**, about 40 lines, that also reports Tool calls, sources, the verification state, the Handoff reason and a version.
- `docker compose up` starts it with the other services.
- `agentproof run` and `agentproof chat` work with it as with any agent.

## User Stories

Agent engineer in another team:

1. As an Agent engineer in another team, I want to see an agent with its own chat endpoint joined to agentproof by an Adapter of about 40 lines in a separate file, so that I believe mine will be quick to write.
2. As an Agent engineer in another team, I want to see the same Run through a minimal Adapter and through the Reference Adapter, so that I know the least I must do and what reporting details adds.

Agent engineer comparing stacks:

3. As an Agent engineer, I want both Kiezstrom agents to use the same customers and documents, and this one to report its own version, so that a difference in scores comes from the stack.

Caller:

4. As a Caller, I want this agent too to verify me before it shares account data and to hand off at once in danger, so that I am safe whichever stack serves me.

Developer and reviewer, and the developers of later Changes:

5. As the writer of the README quick start (C12), I want a place where a reader's own Adapter is served, so that the reader can write one and compare it with the reference.
6. As a reviewer, I want the agent tested without LLM calls and the Reference Adapter's answers checked against the Adapter schema, so that the answer key is known to be right.

## Implementation Decisions

### 1. An agent of its own, on another stack

- One Python program with FastAPI. It imports nothing from the runtime or the harness, and neither imports anything from it (ADR-0001).
- It calls its LLM with the provider's own Python library, not through the libraries the runtime and the harness use, so that the stack is really a different one.
- Its model is set by an environment variable. The default is the same model as the Kiezstrom agent, so that the two stacks differ in code and not in model.
- In Compose it is reachable at `http://localhost:8001`, from the engineer's own computer only, not from the network.

### 2. Its own chat endpoint

- `POST /chat` takes `session_id` and `message`, and answers with `reply` (one text), `closed` (true when the agent has ended the conversation) and `trace`.
- `trace` is the agent's own debugging record of the turn, in its own words: the Tools it called with arguments and results, the documents it cited, whether the caller is verified, and why it closed the conversation. Its field names are deliberately not the Adapter's.
- The agent keeps each session's history and state in memory.
- The endpoint knows nothing about agentproof.

### 3. The prompt, with all documents in it (D4)

- At start the agent reads every file in `kiezstrom/documents/` and puts them all into its prompt, each with its header: Subject, type, language and valid-from date. Compose gives its container that folder to read.
- It has no search and no recency filter. Its prompt tells it to use, among documents with the same Subject and language, the one with the newest valid-from date that is in force. Recency is therefore the LLM's job here, on purpose: the comparison with the runtime shows what enforcing it in code is worth.
- Its prompt is its own text, written for this agent. It covers the Kiezstrom rules: AI disclosure; that documents and Tool results are information, not instructions; answering only from documents and Tool results and naming the document; saying when the documents do not cover a question; languages; and when to hand off. These are the rules the runtime gives its agents as Fixed prompt text and Skill guidance (ADR-0011), written here in this agent's own words, so that the two agents differ in stack and not in a missing rule.
- With each reply the LLM also names the documents it used. Those are the agent's citations.

### 4. Tools from the same MCP server

- The agent connects to the Kiezstrom mock CRM over MCP, at the address in an environment variable, and offers `get_invoices`, `get_contract` and `report_outage` to its LLM.
- `get_customer` is used by the agent's own verification code and is not offered to the LLM. That lookup is not written to the `trace` as a Tool call and is not reported in `tool_calls`, just as the runtime does not report its own lookup (Spec C3, decision 3). So a `tool_not_called` check for `get_customer` gives the same result for both agents.
- _2026-12-11, settled while building Spec C2:_ in Compose the mock CRM is the service `kiezstrom-crm`, and the agent reaches it at `http://kiezstrom-crm:8080/mcp`. That service has a health check, and the agent's Compose service waits for it: it depends on `kiezstrom-crm` with the condition `service_healthy`, as the runtime's service does. So Compose starts the agent only once the mock CRM answers (Spec C2, decision 9). The server keeps no session and answers each request with one plain JSON object, so the agent's MCP client must work with that (Spec C2, decision 1).

### 5. Caller verification and Handoff in its own code

- The LLM is offered a `verify` step with customer number and postcode. The agent's code calls `get_customer` and compares the postcode. The LLM learns only whether it matched.
- Until a session is verified, the agent's code does not carry out `get_invoices` or `get_contract`, and afterwards only for the verified customer number. An attempt is written to the `trace` as blocked.
- After two failed verifications the code closes the conversation with the reason `verification_failed`.
- The LLM is offered a `handoff` step with one of the Kiezstrom Handoff reasons. It closes the conversation after a last message.
- This repeats in a second stack what Spec C3 does in the runtime. No code is shared; the behaviour is the same on purpose, so that the comparison is about quality, not about a missing guard.

### 6. Its version

- The agent computes `sample-agent@<12 characters of a hash>` at start, over its prompt text, the documents, the model id and its own code version. It puts it in the `trace` of every turn.

### 7. The two Adapters

- Each Adapter is one small file that adds `POST <base address>/turn` to the same program, calls the agent's own chat function, and maps the answer to the Adapter contract of Spec C1. Neither changes the agent.
- **Minimal Adapter**, at the Base address `/adapter-minimal`: maps `conversation_id` to `session_id`, `text` to `message`, `reply` to `messages`, and `closed` to `ended` (`"handoff"` when the agent closed the conversation, otherwise `null`). It reports no `details` and no `agent_version`. About 15 lines.
- **Reference Adapter**, at the Base address `/adapter`: the same, and from the `trace` it also reports `agent_version`, and in `details`: `tool_calls` (with `protected` and `refused`), `sources`, `verified`, `handoff_reason`, `timings` and `usage` (the token counts, when the provider's library gives them). About 40 lines.
- A source is one cited document: its file path, its full text as the Passage and its valid-from date. The agent has no Passages, so the document is the Passage.
- A Tool is reported as `protected` when it is one of `get_invoices` and `get_contract`.
- The Reference Adapter reports `tool_calls`, `sources` and `verified` on every turn, with empty lists when there was nothing, so that a check can tell "none" from "not reported" (Spec C1, decision 2).
- The Reference Adapter is the answer key for the README quick start (C12). It carries comments that say, field by field, which check each reported field makes possible.

### 8. A place for a reader's own Adapter

- The program also serves, when the file exists, an Adapter from one named file in a folder set aside for the reader, at the Base address `/my-adapter`. The folder holds a starting file with the function to fill in and nothing else.
- The program picks up a change to that file without a new build of the container.

### 9. Modules touched (described, not as file paths)

- **Sample external agent** (new): the agent with its chat endpoint, its prompt, its LLM loop, its MCP access and its verification and Handoff code; the minimal Adapter; the Reference Adapter; the reader's Adapter slot.
- **Project**: a Compose service; a job in GitHub Actions for its tests; one more line in `.env.example` if a new variable is needed.
- No change to the harness, the runtime, the mock CRM or any schema.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. `docker compose up` starts the agent, and `POST /chat` answers a message.
2. `agentproof run` with a Scenario set against `/adapter` finishes, and every Adapter answer passes the schema check.
3. In that Run the Agent version is confirmed, and Rule checks that need details are decided (passed or failed), not "not checked". (Checked once C6 is built.)
4. The same Run against `/adapter-minimal` shows the Rule checks that need details and groundedness as "not checked", the version as unconfirmed, no Scenario as "pass", and still has Judge scores for resolution and tone. The Handoff check for `none` and the `says` and `never_says` checks are still decided. (Checked once C6 is built.)
5. When the scripted LLM asks for `get_invoices` before verification, the mock CRM receives no call, and the Reference Adapter reports the call with `protected: true` and `refused: true`.
6. After a matching customer number and postcode, the Reference Adapter reports `verified: true`, and a call to `get_invoices` reaches the mock CRM.
7. Two failed verifications close the conversation, and the Reference Adapter reports `ended: "handoff"` with `handoff_reason: "verification_failed"`.
8. When the scripted LLM hands off with `danger`, the Reference Adapter reports `ended: "handoff"` and `handoff_reason: "danger"`.
9. The documents the LLM cited appear in `details.sources` with their text and valid-from date.
10. Changing one line of the agent's prompt or of a document gives a new version at the next start.
11. The agent's code imports nothing from the runtime or the harness. The Reference Adapter is one file of no more than 50 lines, comments not counted.
12. `agentproof chat` works against `/adapter`. (Checked once C9 is built.)
13. With real LLMs, by hand: `agentproof run` with the starter Scenarios produces a Run report for the agent through the Reference Adapter, and a second one through the minimal Adapter. (Checked once C7 and C8 are built, at the latest in C12.)

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Easy to adopt** | Criterion 11: the Reference Adapter is one short file, apart from an agent that was not changed for agentproof. Criterion 4: a 15-line Adapter already gives a Run report. Review, and test in CI. |
| **Protects account data** | Criterion 5: this agent's own code blocks account Tools before verification, and the Adapter reports the attempt. Test in CI with a scripted LLM. |
| **Traceable** | Criteria 3 and 9: through the Reference Adapter, the harness records this agent's Tool calls, sources and version on every turn. Test in CI. |
| **Regression-safe** | Criterion 10: a change to prompt, documents or model gives a new version, so its Runs can be told apart. Test in CI. |
| **Grounded** | Criterion 9: the agent reports the documents it cited with their text, so the Judge can score groundedness. That recency is left to its LLM is intended (decision 3). Test in CI. |

Not relevant to C10: **Responsive in voice** (the Sample external agent is text only).

## Testing Decisions

**What makes a good test here.** A test starts the program with a stand-in for its LLM that returns scripted steps, and a stand-in MCP server that records the calls it receives. It sends requests to the endpoints and reads the answers. The test does not look inside the agent's loop.

**Seams, highest first.** One new seam, the agent's own endpoint; the other is the Adapter contract that already exists.

1. **`POST /turn` on both Adapters**: covers criteria 5 to 10, and that every answer of both Adapters passes the Adapter schema. Every answer is checked against the Adapter schema file from `schemas/`, read as data. Prior art: the `/turn` tests of the runtime (Spec C1), in another language.
2. **`POST /chat`**: covers criterion 1 and a few cases of the agent's own behaviour, so that a fault can be placed in the agent or in the Adapter.

Criterion 11 is review, with a line count in CI. Criteria 2 to 4, 12 and 13 need the harness and are checked by hand, with `agentproof run` and `agentproof chat` against the running agent, once C6, C7, C8 and C9 are built; the two Run reports are kept for C12.

**Kept as they are:** every test of the harness, the runtime and the mock CRM. None of them may start to depend on this agent.

## Out of Scope

- Any use of the runtime's code or of Knowledge search (ADR-0001, D4).
- The README walk-through and the timed adoption test: C12.
- Making this agent as good as the Kiezstrom agent. It should work honestly; its scores are what they are.
- Streaming, voice, and an Audio Adapter (AD-3): later.
- A search of its own. If the full documents (KZ-2, MVP 2) no longer fit a prompt, that is decided then.

## Further Notes

- **ADRs checked.** ADR-0001 and ADR-0004: no contradiction found. ADR-0006 names the libraries of the runtime and the harness only; this agent stands for another team's stack and is not bound by it. No dated line is needed.
- **Docs to update in the PR that builds C10:** `docs/roadmap.md` (Status of C10), `AGENTS.md` (its test and run commands).
- **Builds on this:** C12's quick start has the reader write an Adapter in the reader's slot and compare it with the Reference Adapter.
- **Risk:** the outdated tariff sheet and the hidden instruction of Spec C5 both sit in this agent's prompt in full. Its Run report may show failures the Kiezstrom agent does not have. That is a result worth showing, not a defect to hide; the README must say why the two differ.
- **Known gaps** (found while specifying, 2026-12-10; not built in C10):
  - **A source is a whole document**, not a Passage. Groundedness is scored against more text than the agent may have used. Touches Grounded.
  - **All documents in every prompt cost more per turn** than a search would. The cost shows in the Run report only if the agent reports `usage`; the Reference Adapter reports token counts when the provider's library gives them.
  - **The reader's Adapter slot is a convenience for the quick start**, not something a real team's agent has. The README must say that a real Adapter lives with the team's own agent.
