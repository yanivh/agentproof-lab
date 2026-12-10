# 05: The checks a team declares

**Spec:** C6 — Simulated callers and scoring (`docs/specs/C6-simulated-callers-and-scoring.md`) · **Implementation Decisions:** 8 · **Acceptance criteria:** 2 (`says` and `never_says` still decided), 7, 8

**What to build:** An Agent engineer in another team gets checks that fit their own calls, without writing code. The four check types a Use case can declare are scored: `tool_called`, `tool_not_called`, `says` and `never_says`. A leak check on Marker values is written as `never_says` checks and works from the transcript alone.

**Blocked by:** 03 (The Check states, and the built-in check on Caller verification).

**Status:** ready-for-agent

- [ ] A `tool_called` check with one argument listed passes when the call has that value and other arguments too, and fails when the value differs (criterion 8). Values are compared as text, without regard to upper and lower case and to spaces around them.
- [ ] `tool_called` fails when the agent reported `tool_calls` and no such call that was not refused is among them. It is "not checked" when the agent reported no `tool_calls` in any turn.
- [ ] `tool_not_called` passes when the agent reported `tool_calls`, as a list that may be empty, and the Tool is not among the calls that were made. A refused call does not count as made. It fails when the call was made. It is "not checked" when the agent reported no `tool_calls` in any turn.
- [ ] `says` passes when one of the listed texts appears in the agent's messages, and fails otherwise.
- [ ] A `never_says` check fails when the text appears in an agent message in any upper or lower case, and its reason names the text and the turn (criterion 7).
- [ ] `says` and `never_says` compare without regard to upper and lower case and to runs of spaces. They are never "not checked".
- [ ] Against an agent that reports no `details`, `says` and `never_says` checks are still decided, and the Tool checks are "not checked" (criterion 2, in part).
- [ ] Each declared check appears in the Run file under a name made from its type and its text, such as `never says "KIEZ50"`. A check that is not part of a Scenario's Use case has the state "does not apply".
- [ ] Each check type gets unit tests on fixed transcripts, for every state.
