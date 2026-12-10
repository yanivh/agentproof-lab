# 02: Caller verification by the runtime

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 3 (without the Handoff at `max_failures`), 5 (Caller verification), 6 (`verified`) · **Acceptance criteria:** 2 (the `verified` half), 4, 10 (a lookup Tool no server offers)

**What to build:** With the Caller verification Skill switched on, the LLM is offered one extra step, `verify_caller`, with the fields named in the Agent definition. The runtime does the checking, not the LLM: it calls the `lookup_tool` with the key field and compares the other fields with the record. The LLM learns only `verified` or `not verified`, so a Caller cannot guess their way in. The Skill adds its guidance to the prompt.

**Blocked by:** 01 (The runtime offers Tools to the LLM and calls them).

**Status:** ready-for-agent

- [ ] With the Skill switched on, the LLM is offered `verify_caller`, whose arguments are the `fields` of the Agent definition.
- [ ] Verification succeeds when the lookup Tool returns a record and every other field equals the field of the same name in that record. A nested value, such as a postcode inside an address, is found by its name.
- [ ] Values are compared without regard to upper and lower case, spaces or hyphens. The key field is passed to the lookup Tool as the caller gave it, without spaces around it.
- [ ] After `verify_caller` with a matching customer number and postcode, `details.verified` is `true` from that turn on (criterion 2, in part). Before, it is `false`, on every turn. An agent without the Skill does not report it.
- [ ] A wrong customer number and a wrong postcode give the LLM the same answer, word for word, and the Turn records differ only in what the caller typed (criterion 4). The record itself is never given to the LLM.
- [ ] The runtime's own lookup is stored in the Turn record as a verification attempt with its outcome. It is not reported in `tool_calls`, and neither is the `verify_caller` step.
- [ ] Once verified, a second `verify_caller` for another customer is answered with `This conversation is already verified for one customer.` and changes nothing.
- [ ] The runtime counts failed attempts and stores the count in the Turn record. With Handoff off, the agent keeps answering `not verified`.
- [ ] A lookup that does not complete, because the server cannot be reached or takes longer than 10 seconds, is not a failed attempt. The LLM gets `Verification is not possible right now.`, and the Turn record stores the attempt as an error.
- [ ] The Skill's guidance of decision 5, with the fields filled in, stands in the prompt after the Fixed prompt text and before the body of the Agent definition. `--show-prompt` shows it.
- [ ] The guidance text ships with the runtime version, so it counts toward the Agent version.
- [ ] A lookup Tool that no listed MCP server offers stops the runtime at start with a message that names the problem (criterion 10, in part).
- [ ] The tests go through `POST /turn` with the Fake LLM and the stand-in MCP server. The field comparison may get unit tests of its own.
