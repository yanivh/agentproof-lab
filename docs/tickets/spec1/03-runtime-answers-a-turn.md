# 03: The runtime loads one Agent definition and answers a turn

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 1 (the runtime's copy of the schemas, the same verdict on both sides), 7 (without the MCP part), 9, 10, 14 (Fake LLM) · **Acceptance criteria:** 4, 6 (CI half), 16, 17, 20

**What to build:** An Agent engineer starts the Agent runtime with the path of one Agent definition. The runtime checks the frontmatter against the schema and stops with a readable error when it is invalid. It then answers `POST /turn`: one LLM call per turn through the Vercel AI SDK, with the prompt built from the Fixed prompt text, then the Skills' guidance (none yet), then the body of the Agent definition. Conversations are kept in memory by `conversation_id`. The runtime's tests hand the turn logic a Fake LLM, so no test calls a real LLM.

**Blocked by:** 02 (The Adapter and Agent definition contracts).

**Status:** ready-for-agent

- [ ] An Agent definition with a wrong field stops the runtime with a message that names the file, the field and the reason, and a non-zero exit code (criterion 4).
- [ ] At start the runtime prints the `description`. It does not send it to the LLM.
- [ ] A path in the Agent definition is read relative to the folder the runtime is started from.
- [ ] A Skill that is switched on but not built yet gives one start-up notice, and the agent still starts.
- [ ] A `/turn` answer passes the Adapter schema: `messages` holds the agent's lines and `ended` is `null`.
- [ ] The runtime ignores a request field it does not know.
- [ ] The prompt is, in this order: the Fixed prompt text, the guidance of each Skill that is switched on, the body of the Agent definition. The Fixed prompt text holds the three lines of decision 9, the third built from `languages`.
- [ ] A test checks that the Fixed prompt text is part of every prompt and that the Agent definition cannot remove or change it (criterion 6, CI half).
- [ ] Started with `--show-prompt`, the runtime prints the full prompt it would send, with all three parts, and stops.
- [ ] The turn logic hands out its answer as a stream of pieces, in more than one piece when the Fake LLM does. `POST /turn` returns the whole answer as one message (criterion 16).
- [ ] An LLM call that fails because the provider limits requests, is overloaded or times out is tried again inside the turn, up to 3 times.
- [ ] When the Fake LLM fails twice with "too many requests" and then answers, the turn succeeds. When it keeps failing, `/turn` answers with status 503 and a readable message, and the conversation is unchanged (criterion 17).
- [ ] An id the runtime has not seen starts a new conversation. A later turn with the same id continues it, with its history.
- [ ] A conversation that has been idle for 30 minutes is dropped. A request for a conversation that has ended is refused with status 409 and a readable message. In C1 `ended` is always `null`, so the refusal is first proven by criterion 8 of Spec C3.
- [ ] The runtime's container carries a copy of the schema files. The runtime's tests run the same example files as the harness's tests and give the same verdict on each, including the one with an unquoted date (criterion 20).
- [ ] The Fake LLM is handed over inside the tests. No setting in a shipped runtime switches it on.
- [ ] The tests send turns to `POST /turn` from a throwaway folder and read the answers. They call no LLM.
