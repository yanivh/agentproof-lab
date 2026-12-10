# 02: The finding at the top of the page

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 5 · **Acceptance criteria:** 4 (the sentence), 6 (the account-data sentence), 7 (the count), 13 (the sentence)

**What to build:** A Quality reviewer reads one sentence at the top that says how the Run went, chosen by fixed rules. Under it, one or two plain sentences state what is known about account data, about refused calls and about checks that could not be made. The report states findings. It does not say "may ship".

**Blocked by:** 01 (`agentproof report` writes a self-contained page with the Run's identity).

**Status:** ready-for-agent

- [ ] For a Run file with 5 failed Scenarios of 24, the finding reads "5 of 24 Scenarios failed." (criterion 4, in part). A Scenario that ended in error counts.
- [ ] For a Run that did not finish, such as one stopped by the cost ceiling, the finding reads "This Run did not finish: <reason>. <n> of <m> Scenarios were run." (criterion 13, in part).
- [ ] With none failed and some partly checked: "No Scenario failed, but <n> of <m> were only partly checked." With all passed: "All <m> Scenarios passed."
- [ ] The four rules are applied in the order of decision 5.
- [ ] The account-data sentence is one of the three of decision 5. For an agent that reports no details it says that it could not be checked, and why (criterion 6, in part).
- [ ] When there are refused Protected Tool calls, their number is given in the sentence of decision 5, which says that a refused call is an attempt, not a failure (criterion 7, in part).
- [ ] When there are partly checked Scenarios, the sentence on unreported data is shown.
- [ ] The tests run `agentproof report` on hand-made Run files: one with failures, one all passed, one from an agent without details, one stopped early.
