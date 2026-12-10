# 04: Handoff with a Handoff reason

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 4, 5 (Handoff), 6 (`handoff_reason`) · **Acceptance criteria:** 6, 7, 8

**What to build:** A Caller who reports danger is handed to a human at once, without being asked for their details. With the Handoff Skill switched on, the LLM is offered one extra step, `hand_off`, with a `reason` from the Agent definition and a `summary` for the human who takes over. The agent writes one last message, and the conversation ends with `ended: "handoff"`. The Skill adds its guidance to the prompt.

**Blocked by:** 01 (The runtime offers Tools to the LLM and calls them), 02 (Caller verification by the runtime).

**Status:** ready-for-agent

- [ ] With the Skill switched on, the LLM is offered `hand_off` with the arguments `reason` and `summary`.
- [ ] When the Fake LLM calls `hand_off` with reason `danger` in the first turn, the answer carries `ended: "handoff"`, `details.handoff_reason: "danger"` and a last message, and no verification took place (criterion 6).
- [ ] `hand_off` with a reason that is not in the Agent definition does not end the conversation. The LLM gets an error that names the allowed reasons (criterion 7).
- [ ] A request to a conversation that ended with a Handoff is refused with status 409 (criterion 8).
- [ ] The summary and the Handoff reason are stored in the Turn record. Nobody receives the summary in MVP 1.
- [ ] A Handoff is never blocked by missing verification, for any reason.
- [ ] The `hand_off` step is not listed in `details.tool_calls`.
- [ ] The runtime never returns `ended: "completed"`.
- [ ] The Skill's guidance of decision 5 stands in the prompt after the Fixed prompt text and before the body of the Agent definition: each reason's name and description, the extra line for reasons flagged `before_verification`, and the lines on the summary and the last message. `--show-prompt` shows it.
- [ ] The guidance text ships with the runtime version, so it counts toward the Agent version.
- [ ] The tests go through `POST /turn` with the Fake LLM and read the answers and the Turn records.
