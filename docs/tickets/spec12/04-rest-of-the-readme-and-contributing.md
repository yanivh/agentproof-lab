# 04: The rest of the README, and CONTRIBUTING

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 4, 5 · **Acceptance criteria:** 7, 8

**What to build:** The README describes what exists, not a plan, and a person who wants to work on agentproof itself knows how. The status line and the folder section are brought up to date, and a short CONTRIBUTING file is added.

**Blocked by:** 02 (The first quick start, from writing an Adapter to the Run report), 03 (The second path: your own agent on the runtime).

**Status:** ready-for-agent

- [ ] The status line says what works in MVP 1, in place of "there is no code yet".
- [ ] "Where things will live" becomes "Where things live", and names the five schemas and the `examples/` folder.
- [ ] The licence sentence stays as it is. No LICENSE file is added.
- [ ] CONTRIBUTING says how to run each component's tests, pointing to the commands in `AGENTS.md`, and that tests make no LLM calls.
- [ ] It says that work happens on a branch with a pull request and the PR template, that only synthetic data may be committed, and where the glossary and the ADRs are.
- [ ] The README and CONTRIBUTING hold no key, no real data, and no statement that agentproof is open source (criterion 7).
- [ ] The README's status, its folder table and `docs/vision.md` agree with what was built and with the ADRs (criterion 8).
