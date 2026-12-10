# 06: The adoption test

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 6 · **Acceptance criteria:** 1, 3 (seen by the tester)

**What to build:** "Easy to adopt" becomes a fact. One person who has not seen the code or the docs, and who can write a little Python, follows the first quick start while being timed, from opening the README to the Run report of step 5 open in their browser. The observer says nothing and notes where the tester stops, rereads or guesses.

**Blocked by:** 04 (The rest of the README, and CONTRIBUTING), 05 (The MVP 1 demo: a Run report for each Kiezstrom agent).

**Status:** ready-for-human

- [ ] The tester is invited personally, has not seen the code or the docs, and can write a little Python.
- [ ] Before the clock starts, Docker and `uv` are installed and the two keys are at hand.
- [ ] The clock starts when the tester opens the README and stops when the Run report of step 5 is open in their browser. The Run inside the clock is the 6 Scenarios of step 5.
- [ ] The tester writes the Adapter themselves and may look at the Reference Adapter.
- [ ] The observer helps with nothing, and notes the time at each step and every place the tester stops, rereads or guesses.
- [ ] If the Run of step 5 alone takes more than 5 minutes, that is noted as a finding.
- [ ] The tester sees the checks that need details as "not checked" in step 5 and decided in step 6 (criterion 3).
- [ ] The adoption test note under `docs/` records the date, the time taken per step and in total, and the stumbling points, without the tester's name unless they agree (criterion 1, in part).
