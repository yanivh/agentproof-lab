# 01: A second Kiezstrom agent answers on its own chat endpoint

**Spec:** C10 — Sample external agent (`docs/specs/C10-sample-external-agent.md`) · **Implementation Decisions:** 1, 2, 3, 6, 9 (the test job) · **Acceptance criteria:** 1 (`POST /chat` answers), 10, 11 (no imports)

**What to build:** An agent that agentproof did not build exists. The Sample external agent is one Python program with FastAPI, with its own prompt, its own LLM calls and its own chat endpoint, `POST /chat`. It knows nothing about agentproof and shares no code with the runtime or the harness. It has no search: at start it puts all Kiezstrom starter documents into its prompt, and leaves recency to its LLM, on purpose. With each reply it names the documents it used, and it puts its own version into the `trace` of every turn. The tests use a stand-in for its LLM and run in GitHub Actions.

**Blocked by:** Spec C5, Ticket 05 (CI reads all 16 documents in, and the set is reviewed).

**Status:** ready-for-agent

- [ ] `POST /chat` takes `session_id` and `message`, and answers with `reply` (one text), `closed` and `trace` (criterion 1, in part).
- [ ] The agent keeps each session's history and state in memory: a second message in a session is answered with the first in view.
- [ ] At start the agent reads every file in the Kiezstrom documents folder and puts them all into its prompt, each with its Subject, type, language and valid-from date.
- [ ] Its prompt is its own text. It covers the Kiezstrom rules of decision 3, and tells the LLM to use, among documents with the same Subject and language, the one with the newest valid-from date that is in force. (Review.)
- [ ] The documents the LLM cited for a reply appear in the `trace`. The field names of the `trace` are not the Adapter's.
- [ ] The agent calls its LLM with the provider's own Python library. Its model is set by an environment variable, and the default is the Kiezstrom agent's model.
- [ ] The agent computes `sample-agent@<12 characters of a hash>` at start, over its prompt text, the documents, the model id and its own code version, and puts it in the `trace` of every turn.
- [ ] Changing one line of the agent's prompt or of a document gives a new version at the next start (criterion 10).
- [ ] The agent's code imports nothing from the runtime or the harness, and neither imports anything from it (criterion 11, in part).
- [ ] The tests start the program with a stand-in for its LLM, send requests to `POST /chat` and read the answers. A job in GitHub Actions runs them on every pull request, with no API key.
