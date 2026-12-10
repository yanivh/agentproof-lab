# 02: The first quick start, from writing an Adapter to the Run report

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 1 (the rough cost), 2 (steps 4 to 6 and the notes after them) · **Acceptance criteria:** 2 (for steps 4 to 6), 3, 6

**What to build:** The reader learns what their own agent will need by writing a small Adapter and seeing what the Run report shows with and without details. The README leads through steps 4 to 6: write an Adapter in the reader's Adapter slot, run a part of the starter Scenarios and open the Run report, then add `details` and the version and run again. It then says how to read the report and that Run files hold transcripts and stay out of git.

**Blocked by:** 01 (The first quick start, from `docker compose up` to a chat through the Adapter); Spec C8, Ticket 06 (The first full Run of the starter set against the Kiezstrom agent).

**Status:** ready-for-agent

- [ ] Step 4 shows the request and the answer the contract asks for and the minimal version in full, about 15 lines, and says the Reference Adapter is the answer key.
- [ ] Step 5 runs `agentproof run --only calm.en`, which is 6 of the 24 Scenarios, against the reader's Adapter, and opens the Run report. The README says how to run all 24 afterwards and roughly how long that takes.
- [ ] The Run of step 5 shows the checks that need details as "not checked" and the version as unconfirmed (criterion 3).
- [ ] Step 5's "Seen" also names the scores for resolution and tone, the `says` checks decided, and the Handoff check decided wherever no Handoff is expected.
- [ ] Step 6 adds `details` and the version to the Adapter, or switches to the Reference Adapter. That Run shows the checks decided and the version confirmed (criterion 3).
- [ ] Every command of steps 4 to 6, copied as written, does what the README says it will (criterion 2, in part).
- [ ] The README explains in a few lines how to read the report: the finding, the matrix, "not checked", and where the transcripts are.
- [ ] It says in one clearly marked line that `runs/` holds transcripts, is git-ignored, and must stay out of git for a team's own agent. `runs/` is still git-ignored (criterion 6).
- [ ] It says that a secret for the reader's own agent goes into a header in the Harness configuration, never into the agent's address.
- [ ] It says why the Sample external agent may score differently from the Kiezstrom agent: it has all documents in its prompt and leaves recency to its LLM. It also says that a real Adapter lives with the team's own agent.
- [ ] The prerequisites give a rough cost of the quick start, taken from the measured starter Run.
