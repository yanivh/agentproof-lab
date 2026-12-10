# 03: The second path: your own agent on the runtime

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 3 · **Acceptance criteria:** 5

**What to build:** An Agent engineer who wants to build on the runtime, with their own documents and Tools, has a short path to follow. The README leads in five steps from copying the example under `examples/library/` to a Run report for the reader's own agent.

**Blocked by:** Spec C11, Ticket 05 (The Agent definition template); Spec C8, Ticket 04 (The Scenario template); Spec C7, Ticket 08 (`agentproof run` writes the report, and a person reads it); Spec C9, Ticket 05 (A chat with an agent on the runtime, by hand).

**Status:** ready-for-agent

- [ ] The five steps are: copy the example; point the definition at your documents and, if you have one, your MCP server, and name your Protected Tools and verification fields; check the files with `agentproof check`; start the runtime with your Agent definition by setting its path in `.env`; chat with it, then run your Scenario set and open the Run report.
- [ ] Step 4 says that the files must lie inside the folder Compose gives the runtime to read, which is the repository's folder unless `.env` names another.
- [ ] The README links to the Knowledge document format guide and to the two templates, and does not repeat them.
- [ ] It names what the runtime does not do yet: MCP over stdio, and voice.
- [ ] Following the path as written, the template's example agent starts on the runtime, answers in the chat, and gets a Run report from the Scenario template (criterion 5). Walked by the author on a clean checkout, with real LLMs.
