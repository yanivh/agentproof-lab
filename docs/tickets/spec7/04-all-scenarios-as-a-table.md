# 04: All Scenarios as a table, with "not checked" never looking like "passed"

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 9 · **Acceptance criteria:** 6 (the labels), 7 (does not fail), 11 (the rows), 12 (states in words), 13 ("not run")

**What to build:** A Quality reviewer who reads quickly never takes "not checked" for "passed", with a screen reader too. The report holds a real HTML table with one row per Scenario and every state written as an icon with a word. "Not checked" is a grey label with a dashed outline and the words, never a tick.

**Blocked by:** 01 (`agentproof report` writes a self-contained page with the Run's identity).

**Status:** ready-for-agent

- [ ] The table has a header row and one row per Scenario in the Run file (criterion 11, in part).
- [ ] Each row shows the Scenario's result, resolved, grounded, tone, each built-in check, the count of declared checks passed, the number of turns and the number of refused calls.
- [ ] A Scenario with a refused Protected Tool call and no failed check is not shown as failed, and the call is counted in its number of refused calls (criterion 7, in part).
- [ ] For a Run file of a Run stopped early, each Scenario that was not run has a row that shows "not run" (criteria 11 and 13, in part).
- [ ] Each state is written as an icon with a word. "Does not apply" is a dash with hidden text for screen readers.
- [ ] For a Run file from an agent that reports no details, the checks that need details show "not checked" as a grey, dashed label with the words, and no Scenario is shown as pass (criterion 6, in part).
- [ ] Under the table stands the rule in one sentence: "A Scenario passes when every check that applies passes, it is fully resolved, it is grounded, and its tone is 3 or more out of 5."
- [ ] Every state in the table is given in words as well as by colour or icon (criterion 12, in part).
- [ ] The tests read the table's rows and labels from the HTML of hand-made Run files.
