# 07: How each check went

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 8 · **Acceptance criteria:** 6 ("not checked" named in words), 12 (states in words)

**What to build:** A reader sees the pass rate of each check across the Run. The report holds one row per check and per Judge score, with a bar and the count "passed / applies". Scenarios where a check was not checked are named in words beside the bar, so silence is never part of a pass rate.

**Blocked by:** 01 (`agentproof report` writes a self-contained page with the Run's identity).

**Status:** ready-for-agent

- [ ] There is one row per check and per Judge score: its name, a bar, and the count "passed / applies", such as "22 / 24".
- [ ] Scenarios where the check does not apply are left out of both numbers.
- [ ] Scenarios where it was not checked are named beside the bar in words, such as "6 not checked".
- [ ] Every bar has the same colour. Failures are named in words beside it.
- [ ] Tone is shown as the average and the lowest score.
- [ ] The team's own checks and Judge criteria are listed under the built-in ones, by the names in the Run file.
- [ ] For a Run file from an agent that reports no details, the checks that need details show their "not checked" count and no pass (criterion 6, in part).
