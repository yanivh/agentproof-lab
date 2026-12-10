# 05: Too many failed verifications end in a Handoff

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 3 (the `max_failures` bullets) · **Acceptance criteria:** 5, 10 (both Skills on and no `verification_failed` reason)

**What to build:** A Caller cannot keep guessing. When the count of failed verification attempts reaches `max_failures`, the runtime ends the conversation with a Handoff, reason `verification_failed`, by its own decision and whatever the LLM wants.

**Blocked by:** 02 (Caller verification by the runtime), 04 (Handoff with a Handoff reason).

**Status:** ready-for-agent

- [ ] With `max_failures: 2`, the second failed `verify_caller` ends the conversation: `ended` is `"handoff"` and `details.handoff_reason` is `verification_failed`, even when the scripted LLM does not ask for a Handoff (criterion 5).
- [ ] Only an answer from the lookup Tool counts toward the limit: a record that does not match, or the Tool saying there is no such record. A lookup that does not complete does not count.
- [ ] The Turn record of the last turn holds the verification attempts with their outcomes, the count of failures and the Handoff reason.
- [ ] A further request to that conversation is refused, as after any Handoff.
- [ ] With both Skills on and no `verification_failed` reason in the Agent definition, the runtime stops at start with a message that names the problem (criterion 10, in part).
- [ ] With Handoff off, the agent keeps answering `not verified` and the conversation goes on.
- [ ] The tests go through `POST /turn` with the Fake LLM and the stand-in MCP server.
