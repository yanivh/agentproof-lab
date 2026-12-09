# Spec C9 — Text chat

- **Status:** Spec written, 2026-12-10. Change C9 of MVP 1 in `docs/roadmap.md` (Small, step 2, depends on C1; nothing is blocked by it, and C11 uses it for its checks by hand).
- **Component:** Agent runtime (the functionality), built in the Evaluation harness · **Functionality IDs:** AR-2 (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (the text chat is part of the harness, amended 2026-12-09), ADR-0004 (Adapter); roadmap decision D5 (headers).

This is a short Spec, because C9 is a Small change.

## Problem Statement

A person cannot talk to an agent. After C1 the only way to send a caller line is a scripted Scenario set, so an Agent engineer cannot try a question, follow up on the answer, or see what the agent did to produce it.

The chat must work for any agent, not only for agents on the runtime. Otherwise an engineer in another team has no quick way to see whether their Adapter works.

## Solution

- `agentproof chat <base address>` opens a chat in the terminal with any agent, through the Adapter.
- The person types a line and the agent's answer is printed.
- Under each answer the chat shows what the agent reported: sources, Tool calls, the verification state and the Handoff reason.
- The chat ends when the agent ends the conversation or the person leaves.
- A chat is not saved and not scored.

## User Stories

1. As an Agent engineer, I want to chat with my agent from the terminal, so that I can try a change in seconds.
2. As an Agent engineer, I want to see the sources under each answer, so that I know what the answer was based on.
3. As an Agent engineer, I want to see each Tool call with its arguments and whether it was refused, so that I can watch Caller verification work.
4. As an Agent engineer, I want to see the Handoff reason when the agent hands off, so that I can check it is the right one.
5. As an Agent engineer, I want to see the Agent version I am talking to, so that I know my change is the one running.
6. As an Agent engineer in another team, I want the same command to work with my own agent's Adapter, so that I can test the Adapter before a Run.
7. As an Agent engineer in another team, I want a wrong Adapter answer explained with the field named, so that I can fix my Adapter.
8. As a Caller trying the agent, I want to read the agent's answers without the technical details, so that I see the chat as a customer would.
9. As a reviewer, I want the chat tested against the scripted test agent, so that I can approve it without an LLM.

## Implementation Decisions

### 1. The command

- `agentproof chat <base address>`, with the options `--config <file>` (for headers, as in `agentproof run`) and `--plain` (answers only, no details).
- It reuses the harness's Adapter client from Spec C1: the same request, the same header, the same schema check, the same time limit per turn.
- Each chat is one conversation with a new `conversation_id`.
- The person speaks first. The prompt is `you> ` and the agent's lines start with `agent> `.

### 2. What is shown under each answer

Shown only when the agent reported it, each on its own indented line, in this order:

- `verified` — once, in the turn in which verification first shows as true.
- `tool` — one line per Tool call: its name, its arguments, and `refused` or the time it took. A Protected Tool is marked `protected`. Results are not printed, because they can be long; `--results` prints them.
- `source` — one line per source: the document, the heading and the valid-from date.
- `filtered` — one line per passage filtered out as superseded, with the document that replaced it.
- `handoff` — the Handoff reason.
- The round-trip time of the turn.

When the agent reports no `details` at all, the first answer is followed once by: `This agent reports no details, so sources and Tool calls cannot be shown.`

### 3. The Agent version

- After the first answer the chat prints the Agent version once. If the agent reports none: `Agent version: not reported.`
- If the version changes during the chat, the chat says so and goes on.

### 4. How a chat ends

- When the agent returns `ended`, the chat prints `The agent ended the conversation (handoff: <reason>).` or `The agent ended the conversation.` and exits with code 0.
- The person leaves with `/quit`, or with the end-of-input key. Exit code 0.
- An empty line is not sent.

### 5. Errors

- The agent cannot be reached: the message of Spec C1 (`Cannot reach the agent at <base address>: <cause>. Is it running?`), exit code 1.
- An answer fails the Adapter schema: the field is named, as in Spec C1, and the chat goes on, so the person can try another line.
- A turn passes the time limit: the chat says so and ends, because the conversation's state at the agent is unknown. Exit code 1.

### 6. Nothing is stored

- A chat writes no Run file and no transcript. The runtime still writes its own turn records for its own agents.

### 7. Modules touched (described, not as file paths)

- **Harness, `agentproof` command**: one new command, `chat`.
- **Harness, Adapter client**: reused, unchanged.
- No change to the Adapter, the runtime or any schema.

## Acceptance criteria

1. `agentproof chat` against the scripted test agent sends each typed line and prints the agent's lines.
2. Sources, Tool calls (with `protected` and `refused`), filtered passages, the verification state and the Handoff reason are shown under the answer when the agent reports them.
3. Against an agent that reports no details, the answers are shown, with the one-line note of decision 2, and nothing else.
4. With `--plain`, only the agent's lines are shown.
5. When the agent returns `ended: "handoff"`, the chat prints the reason and exits with code 0.
6. With no agent at the address, the chat prints the "Cannot reach the agent" message and exits with code 1.
7. An answer with a wrong field is reported with the field named, and the chat goes on.
8. A header named in the harness configuration is sent with every turn.
9. By hand: the same command chats with the Kiezstrom agent on the runtime and, once C10 is built, with the Sample external agent.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Traceable** | Criterion 2: what the agent did in a turn is visible under its answer. Test in CI. |
| **Easy to adopt** | Criteria 3 and 7: the chat works with a minimal Adapter and explains a wrong one. Test in CI. |
| **Protects account data** | Criterion 2: a refused Protected Tool call is shown as refused, so an engineer sees the blocking work. Test in CI. |

Not relevant to C9: **Grounded**, **Regression-safe** (the chat scores nothing), **Responsive in voice** (the web page and voice are MVP 2).

## Testing Decisions

**What makes a good test here.** A test runs the command with typed lines fed in, against the scripted test agent, and reads what is printed and the exit code. It checks which facts are shown, not the exact layout.

**Seams, highest first.** No new seam.

1. **The `agentproof` command against the scripted test agent**: criteria 1 to 8. Prior art: the `agentproof run` tests of Spec C1.

Criterion 9 is by hand.

**Kept as they are:** every test of the harness.

## Out of Scope

- A chat web page and voice: MVP 2.
- Saving a chat as a Run, or scoring it.
- Showing the answer while it is being written: the Adapter returns whole answers (ADR-0004).
- Colours, history across chats and other comforts of a terminal program.

## Further Notes

- **ADRs checked.** ADR-0001 and ADR-0004: no contradiction found.
- **Docs to update in the PR that builds C9:** `docs/roadmap.md` (Status of C9), `AGENTS.md` (the run command).
- **Builds on this:** C11 runs its checks by hand in this chat. C12's README uses it to try an Adapter.
- **Known gap** (found while specifying, 2026-12-10): **sources and Tool calls appear only once C3 and C4 are built.** Until then the chat shows answers, times and the version.
