# 06: What to look at first

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 7 · **Acceptance criteria:** 4 (the list)

**What to build:** An Agent engineer goes straight to the failures. Below the finding, the report lists every failed and errored Scenario, each with the check or score that failed, the Scenario in words, a one-line reason and a link to its transcript.

**Blocked by:** 03 (Every transcript, with the failing turn marked).

**Status:** ready-for-agent

- [ ] For a Run file with 5 failed Scenarios of 24, the section lists those 5, each with a reason and a working link to its transcript (criterion 4).
- [ ] The list is in the order of the Scenario set.
- [ ] Each entry names the check or score that failed, and the Scenario in words, made from the Use case's title, the Persona and the language, such as "Bill is higher, confused, English".
- [ ] The one-line reason is taken from the check or the Judge.
- [ ] A Scenario with several failures shows the Rule check failures before the Judge's.
- [ ] A Scenario that ended in error is listed too.
- [ ] When nothing failed, the section says so.
