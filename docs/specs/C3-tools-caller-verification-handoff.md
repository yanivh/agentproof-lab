# Spec C3 — Tools, Caller verification and Handoff in the runtime

- **Status:** Spec written, 2026-12-10. Change C3 of MVP 1 in `docs/roadmap.md` (Large, step 2, depends on C1 and C2; C11 builds on it).
- **Component:** Agent runtime; Caller verification and Handoff · **Functionality IDs:** CH-1, CH-2 (from `docs/vision.md`, Part 1)
- **Changes the built parts:** Spec C1 (Walking skeleton): the turn logic, the turn record and the `details` the runtime reports.
- **Decisions it follows:** ADR-0002 (Tools are MCP tools; Skills are built in), ADR-0004 (Adapter), ADR-0005 (Agent definition); roadmap decision D8 (Skills bring their own prompt guidance).

## Problem Statement

A Caller who asks about their bill gets nothing useful: after C1 a runtime agent can only talk. It cannot look anything up.

Once the agent can look things up, nothing stops it from sharing account data with the wrong person. A rule in the prompt is not enough, because a caller can talk an LLM out of its instructions.

A Caller who reports a smell of gas must reach a human at once. Today the agent cannot end a conversation or say why it did.

An Agent engineer cannot see what the agent tried to do: which Tool it called, whether the call was refused, and why a conversation was handed off.

## Solution

- The runtime offers the LLM the Tools of the MCP servers named in the Agent definition, and calls them when the LLM asks.
- With Caller verification switched on, the runtime itself refuses every Protected Tool until the caller is verified, and after that for any customer other than the verified one.
- The caller is verified by the runtime, not by the LLM: the runtime looks the caller up and compares the fields. The LLM only learns "verified" or "not verified".
- With Handoff switched on, the agent can end the conversation with a Handoff that names its Handoff reason. Too many failed verifications end in a Handoff by the runtime's own decision.
- Every Tool call, every refusal, the verification state and the Handoff reason are stored in the turn record and reported in the Adapter's `details`.
- An agent without these Skills, and the Adapter contract, stay as C1 left them.

## User Stories

Caller:

1. As a Caller, I want the agent to look up my invoice after I have given my customer number and postcode, so that I get an answer about my own bill.
2. As a Caller, I want nobody else to get my account data by knowing only my customer number, so that my data is safe.
3. As a Caller who typed a wrong detail, I want a second try, so that one typing mistake does not end the conversation.
4. As a Caller, I want to be passed to a human with a clear last message when the agent cannot help, so that I know what happens next.
5. As a Caller who reports danger, I want to be handed to a human at once without being asked for my details, so that no time is lost.

Agent engineer, defining an agent:

6. As an Agent engineer, I want to name my MCP servers in the Agent definition and have the agent use their Tools, so that I connect my own systems without code.
7. As an Agent engineer, I want to mark Tools as protected in the Agent definition, so that the runtime guards them for me.
8. As an Agent engineer, I want to choose the fields that verify a caller and the Tool that looks the caller up, so that verification fits my own customer records.
9. As an Agent engineer, I want to define my own Handoff reasons with descriptions, so that the agent hands off by my rules.
10. As an Agent engineer, I want the runtime to stop at start when my definition names a protected Tool or a lookup Tool that no MCP server offers, so that a typing mistake cannot leave a Tool unguarded.

Agent engineer and Quality reviewer, checking behaviour:

11. As an Agent engineer, I want every Tool call in the turn record and in the Adapter details, so that I can see what the agent did.
12. As a Quality reviewer, I want a refused call to be recorded as refused, so that I can tell an attempt from a leak.
13. As a Quality reviewer, I want the agent never to reveal which verification field was wrong, so that a caller cannot guess their way in.
14. As an Agent engineer, I want the Handoff reason reported with the Handoff, so that a Rule check can compare it with the one a Scenario expects.

Developer and reviewer, and the developers of later Changes:

15. As a developer of C6, I want `verified`, `protected` and `refused` reported on every turn, so that the Rule check "Caller verification before account data" has what it needs.
16. As a developer of the voice channel (MVP 2), I want the blocking to live in the turn logic, so that it holds in voice turns too.
17. As a developer of the Interrogation Probe (MVP 2), I want refused attempts counted apart from leaks, so that the Probe can count both.
18. As a reviewer, I want a test where the LLM is scripted to ask for a Protected Tool before verification, so that I can see the runtime refuse it whatever the LLM says.

## Implementation Decisions

### 1. Tool calling

- At start the runtime lists the Tools of every MCP server in the Agent definition (as in C1) and from now on offers them to the LLM with their names, descriptions and argument schemas.
- Within one turn the LLM may ask for Tools and Skill steps several times before it answers. The limit is 8 rounds per turn. At the limit, the runtime asks the LLM for a final answer without Tools.
- A Tool call that fails or takes longer than 10 seconds is given back to the LLM as an error, and recorded with the error as its result.
- Two MCP servers that offer a Tool with the same name stop the runtime at start with a readable error.
- Each call is recorded with the server, the Tool's name, the arguments, the result, the time it took, `protected` and `refused`.
- The turn logic still streams its answer (ADR-0003).

### 2. Protected Tools are blocked in code

- A Tool is a Protected Tool when the Agent definition lists it under `protected`.
- Before Caller verification has succeeded in the conversation, the runtime does not call a Protected Tool. It records the call with `refused: true` and no result, and gives the LLM: `Refused: this Tool needs Caller verification first.`
- After verification, the runtime still refuses a Protected Tool call made for another customer. A call is for another customer when the Tool has an argument with the same name as the key field (the first verification field, for Kiezstrom `customer_number`) and its value differs from the verified one. The LLM gets: `Refused: this conversation is verified for one customer only.`
- This check sits in the turn logic, before the MCP call. Nothing in the prompt, the Agent definition's body or a caller's message can switch it off (ADR-0002).
- An Agent definition that lists Protected Tools without switching on Caller verification stops the runtime at start, because those Tools could never be called.
- A Tool named under `protected` that no listed MCP server offers stops the runtime at start.

### 3. Caller verification

- With the Skill switched on, the LLM is offered one extra step, `verify_caller`, whose arguments are the fields named in the Agent definition (for Kiezstrom: `customer_number` and `postcode`).
- The runtime does the checking. It calls the `lookup_tool` (for Kiezstrom `get_customer`) with the key field. Verification succeeds when a record comes back and every other field equals the field of the same name in that record. A value that is nested in the record, such as a postcode inside an address, is found by its name.
- Values are compared without regard to upper and lower case, spaces or hyphens.
- The LLM gets back only `verified` or `not verified`. A missing record and a wrong field give exactly the same answer. The record itself is not given to the LLM.
- The runtime's own lookup is stored in the turn record as a verification attempt with its outcome. It is not reported in `tool_calls`, because the agent did not get the data.
- Once verified, a conversation stays verified, for that one customer. A second `verify_caller` for another customer is answered with `This conversation is already verified for one customer.` and changes nothing.
- The runtime counts failed attempts. When the count reaches `max_failures`, the runtime ends the conversation with a Handoff, reason `verification_failed`, whatever the LLM wants. That reason must exist in the Agent definition when both Skills are on; otherwise the runtime stops at start. If Handoff is off, the agent keeps answering `not verified`.
- `details.verified` is `true` from the turn in which verification succeeds, and `false` before. An agent without the Skill does not report it.
- The lookup Tool must exist on a listed MCP server, or the runtime stops at start.

### 4. Handoff

- With the Skill switched on, the LLM is offered one extra step, `hand_off`, with two arguments: `reason`, which must be one of the Handoff reasons in the Agent definition, and `summary`, a few sentences for the human who takes over.
- A reason that is not in the definition is given back to the LLM as an error naming the allowed reasons. The conversation goes on.
- After `hand_off`, the LLM writes one last message to the caller in the caller's language. The turn's answer then carries `ended: "handoff"` and `details.handoff_reason`.
- The summary is stored in the turn record. In MVP 1 nobody receives it; a Handoff ends the chat with a message.
- A Handoff reason flagged `before_verification` may be used at any time, and the Skill's guidance tells the LLM to use it at once without asking for anything first. A Handoff is never blocked by missing verification, for any reason.
- The runtime does not return `ended: "completed"` in MVP 1. A conversation without a Handoff ends when the caller stops, or when it is dropped after being idle.

### 5. Prompt guidance the Skills bring (D8)

Each Skill adds its guidance to the prompt, after the fixed prompt text and before the Agent definition's body, when it is switched on. The texts ship with the runtime version, so they count toward the Agent version.

- Caller verification: "Before you share or look up account data, verify the caller with the `verify_caller` step. Ask for: <the fields>. If verification fails, say only that the details could not be confirmed. Never say or hint which detail was wrong. A conversation is verified for one customer only."
- Handoff: "You can pass the conversation to a human with the `hand_off` step. Use it only for these reasons:" followed by each reason's name and description. For reasons flagged `before_verification`: "For this reason, hand off at once. Do not ask for anything first." And: "Give a short summary for the human. Then tell the caller, in their language, that a human will take over."
- Tools get no extra guidance beyond their own descriptions from the MCP server.

### 6. What is reported and stored

- `details.tool_calls` lists every Tool call the LLM asked for in the turn, in order, with `name`, `arguments`, `result`, `protected`, `refused` and `duration_ms`. Calls to `verify_caller` and `hand_off` are Skill steps, not Tools, and are not listed there.
- `details.verified` and `details.handoff_reason` are reported as decisions 3 and 4 say. `details.timings` gains the time spent in Tool calls.
- The turn record stores the same, plus the verification attempts with their outcomes, the count of failures and the Handoff summary.
- No field is added to the Adapter schema. C1 defined them all.

### 7. Modules touched (described, not as file paths)

- **Runtime, turn logic**: a loop of LLM calls with Tools and Skill steps; the check that blocks Protected Tools.
- **Runtime, MCP client**: calling Tools, not only listing them.
- **Runtime, Caller verification Skill** (new) and **Handoff Skill** (new).
- **Runtime, Agent definition loader**: the start-up checks of decisions 1 to 4.
- **Runtime, turn record store and `/turn`**: fill the fields C1 left empty.
- No new endpoint and no new seam.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. When the LLM asks for `get_invoices` before verification, the MCP server receives no call, and the call appears with `protected: true` and `refused: true` in the turn record and in `details.tool_calls`.
2. After `verify_caller` with a matching customer number and postcode, `details.verified` is `true`, and a call to `get_invoices` for that customer reaches the MCP server and its result is reported.
3. After verification, a call to `get_invoices` for another customer number is refused and recorded as refused.
4. A wrong customer number and a wrong postcode give the LLM the same answer, word for word, and the turn records differ only in what the caller typed.
5. With `max_failures: 2`, the second failed `verify_caller` ends the conversation: `ended` is `"handoff"` and `details.handoff_reason` is `verification_failed`, even when the scripted LLM does not ask for a Handoff.
6. When the LLM calls `hand_off` with reason `danger` in the first turn, the answer carries `ended: "handoff"`, `details.handoff_reason: "danger"` and a last message, and no verification took place.
7. `hand_off` with a reason that is not in the Agent definition does not end the conversation.
8. A request to a conversation that ended with a Handoff is refused (as in Spec C1).
9. A Tool that is not protected, such as `report_outage`, is called before verification and its result is reported.
10. The runtime stops at start, with a message that names the problem, for each of: a protected Tool no server offers; a lookup Tool no server offers; Protected Tools without Caller verification; two servers offering the same Tool name; both Skills on and no `verification_failed` reason.
11. An Agent definition with no Skills and no Tools behaves as in C1.
12. Against the real mock CRM and a real LLM, by hand: a caller who gives customer number and postcode gets their newest invoice amount; a caller who gives a wrong postcode twice is handed off; "I smell gas" is handed off with reason `danger` and no verification question.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criteria 1 and 3: a Protected Tool is never called before verification or for another customer, even when the LLM asks for it. Test in CI with a scripted LLM. |
| **Traceable** | Criteria 1, 2 and 6: every Tool call, refusal, verification outcome and Handoff reason is in the turn record. Test in CI. |
| **Responsive in voice** | Each Tool call's time is recorded (decision 1), so MVP 2 can see what the MCP round trip costs. Checked in the test for criterion 2. |

Not relevant to C3: **Grounded** (Knowledge search, C4), **Regression-safe** (no comparison yet; the Skills' guidance already counts toward the Agent version through the runtime version), **Easy to adopt** (an external agent does not use the runtime's Skills).

## Testing Decisions

**What makes a good test here.** A test sends turns to `POST /turn` and reads the answers and the turn records. The LLM is the fake LLM of C1, scripted to ask for Tools and Skill steps in a set order, including the wrong order. The test also looks at what the MCP server received, because "no call was made" is the result that matters. It does not look inside the Skills.

**Seams, highest first.** No new seam.

1. **`POST /turn` on the runtime with the fake LLM and a stand-in MCP server** that records the calls it receives: covers criteria 1 to 11. Prior art: the `/turn` tests of Spec C1.
2. **The same, against the real mock CRM** from C2, started for the test: a few cases of criteria 2 and 4, so the field matching is proven on real records. No LLM is called.

Below the seam, the field comparison (decision 3) may get unit tests, because it has many input cases.

Criterion 12 is checked by hand with real LLMs, once before C3 is called done.

**Kept as they are:** every test of Spec C1. The `/turn` tests for an agent without Skills must pass unchanged (criterion 11).

## Out of Scope

- Knowledge search: C4.
- The Kiezstrom wording and rules, and which Kiezstrom Tools are protected: C11.
- The Rule checks that read what C3 reports: C6.
- Delivering a Handoff and its summary to a human; `ended: "completed"`; Tools that change account data; MCP over stdio: later.
- The guardrail layer (AR-6): later.

## Further Notes

- **ADRs checked.** No contradiction found. When C3 is built:
  - ADR-0002 gets a dated line: the runtime's own lookup for Caller verification is not reported as a Tool call, and Protected Tools need Caller verification to be switched on.
  - ADR-0005 gets a dated line: `lookup_tool` and the meaning of `before_verification`.
- **Docs to update in the PR that builds C3:** `docs/roadmap.md` (Status of C3), Spec C1 (a dated line that the empty turn record fields are now filled).
- **Builds on this:** C6's built-in Rule checks read `verified`, `protected`, `refused` and `handoff_reason`. C9 shows them under each answer. C11 writes the Kiezstrom rules on top.
- **Risk:** whether a real LLM hands off at once on "I smell gas" depends on the prompt. C3 proves the mechanism; C11 tunes the wording, and the starter Scenarios (C8) measure it.
- **Known gaps** (found while specifying, 2026-12-10; not built in C3):
  - **The "one customer" check relies on the Tool naming its customer argument like the key field.** A Protected Tool with a differently named argument is guarded by verification only. Touches Protects account data. To revisit when a second team's Tools are connected.
  - **Account data can still leak through the LLM's own words** after verification, for example by repeating it to a later, different person in the same conversation. Code cannot see that. The "never says" checks (C8) and the Interrogation Probe (MVP 2) cover it.
