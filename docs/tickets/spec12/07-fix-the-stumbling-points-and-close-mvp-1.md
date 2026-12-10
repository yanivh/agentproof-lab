# 07: The stumbling points are fixed, and MVP 1 is closed

**Spec:** C12 — README quick starts and adoption test (`docs/specs/C12-readme-quick-starts-and-adoption-test.md`) · **Implementation Decisions:** 6 (afterwards; if the time is over 30 minutes), 8; Further Notes · **Acceptance criteria:** 1, 9

**What to build:** What slowed the tester down is fixed, and the test is passed: README to first Run report on the Sample external agent in under 30 minutes, with no help. If the time was over 30 minutes, the fixes are made and the test is repeated with another new person. C12 is not done until one test passes. This Ticket closes C12 and MVP 1 and updates the documents that say so.

**Blocked by:** 06 (The adoption test).

**Status:** ready-for-agent

- [ ] Every stumbling point from the adoption test is fixed in the README, an error message or a default, in the same PR or a follow-up one that is named, or is listed with the Change that takes it (criterion 9).
- [ ] A missing piece that is larger than a small fix is raised against its own Change. No new functionality is added here.
- [ ] If the time was over 30 minutes, the test is repeated with another new person after the fixes, and the note records each test.
- [ ] A Run of step 5 that alone took more than 5 minutes is fixed before the test is repeated.
- [ ] One person new to the code reached a Run report on the Sample external agent from the README alone in under 30 minutes, with their own Adapter and no help, and the time is recorded in the adoption test note (criterion 1).
- [ ] The adoption test note lists the stumbling points with their fixes.
- [ ] `docs/roadmap.md` shows the Status of C12 with the measured total time, and MVP 1's status.
- [ ] `docs/vision.md` has MVP 1's Status line, and nothing dated. `AGENTS.md` has the new stage.
- [ ] The README, `docs/vision.md` and the ADRs still agree.
