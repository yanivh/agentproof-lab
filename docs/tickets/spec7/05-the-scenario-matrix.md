# 05: The Scenario matrix

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 2 (the `title` text), 6 · **Acceptance criteria:** 12, 13 ("not run")

**What to build:** A reader sees at a glance where the failures are. The report holds a grid with one row per Use case and one column per Persona and language, as in the mockup. Each cell shows the Scenario's result with an icon and a word, and links to its transcript. Failures stand out.

**Blocked by:** 03 (Every transcript, with the failing turn marked), 04 (All Scenarios as a table, with "not checked" never looking like "passed").

**Status:** ready-for-agent

- [ ] The grid has one row per Use case and one column per Persona and language. Scenarios with fixed caller lines get a column of their own.
- [ ] The Use case, its title, the Persona and the language are read from their own fields in the Run file, never taken out of the Scenario's id.
- [ ] Each cell shows the result with an icon and a word: pass, fail, partly checked, error, not run.
- [ ] A fail is a full-colour block, a pass is a pale tint, and partly checked is the warning colour. Colour is never the only sign.
- [ ] Each cell links to its transcript, and carries the same information as a `title` text.
- [ ] For a Run stopped by the cost ceiling, the Scenarios that were not run are shown as "not run" (criterion 13, in part).
- [ ] The matrix's information is all present in the table (criterion 12).
