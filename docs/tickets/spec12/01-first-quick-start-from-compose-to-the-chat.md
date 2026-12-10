# 01: The first quick start, from `docker compose up` to a chat through the Adapter

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 1, 2 (steps 1 to 3) · **Acceptance criteria:** 2 (for steps 1 to 3)

**What to build:** A person who has never seen the code knows what to type. The README opens its quick start with what the reader needs first, then leads through the first three numbered steps, each with the exact command and what the reader should see: start everything, talk to the Sample external agent on its own chat endpoint, and chat with it through the minimal Adapter.

**Blocked by:** Spec C10, Ticket 09 (The criteria that wait for the harness: scored Runs, the chat and two Run reports).

**Status:** ready-for-agent

- [ ] The quick start opens with a short list: Docker with Compose; `uv`; an Anthropic API key and an OpenAI API key, with one line on what each is used for.
- [ ] It says the keys go into `.env`, copied from `.env.example`, and that `.env` is never committed. The list names the versions that were tried.
- [ ] The README says that the 30 minutes do not include installing Docker and `uv` or getting the keys.
- [ ] Step 1: copy `.env.example` to `.env`, fill in the keys, run `docker compose up`. Seen: the mock CRM, the runtime and the Sample external agent are up.
- [ ] Step 2: one `curl` line to the Sample external agent's own chat endpoint. Seen: an answer. This is "your agent" for the rest of the path.
- [ ] Step 3: run the harness with `uvx`, straight from the git repository, and chat through the minimal Adapter with `agentproof chat`. Seen: the same agent, now through the Adapter.
- [ ] Every command of steps 1 to 3, copied as written on a clean checkout with the keys set, does what the README says it will (criterion 2, in part).
- [ ] The README says that the services are open to the reader's own computer only and have no login, so they must not be opened to a network as they are.
