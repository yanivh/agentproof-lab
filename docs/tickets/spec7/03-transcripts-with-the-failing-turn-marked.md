# 03: Every transcript, with the failing turn marked

**Spec:** C7 — Run report (`docs/specs/C7-run-report.md`) · **Implementation Decisions:** 10 · **Acceptance criteria:** 5, 7 (shown in its turn), 8, 11 (the transcripts)

**What to build:** An Agent engineer sees the cause of a failure in one step. The report holds every Scenario's transcript. Under each agent turn stands what the agent reported: Tool calls, sources, filtered Passages, the verification state, the Handoff reason and the time. The turn that a failed Rule check or the Judge named is marked, with the reason beside it.

**Blocked by:** 01 (`agentproof report` writes a self-contained page with the Run's identity).

**Status:** ready-for-agent

- [ ] Every Scenario in the Run file has a transcript in the page, passed ones too (criterion 11, in part).
- [ ] Each transcript starts with a line of its checks and scores, then the turns in order: the caller line, then the agent's lines. The Judge's reasons close it.
- [ ] Under each agent turn, when the agent reported them: the round-trip time; the verification state when it changes; each Tool call with its name, arguments, whether it is protected, and whether it was allowed or refused; the sources with document, heading and valid-from date; the Handoff reason.
- [ ] A refused Protected Tool call is shown in its turn as refused (criterion 7, in part).
- [ ] A Passage filtered out as superseded is shown under its turn with the document that replaced it (criterion 8).
- [ ] In the transcript of a failed Scenario, the turn named by the failed check or the Judge is marked, with the reason beside it (criterion 5).
- [ ] Transcripts open and close with the browser's built-in disclosure element. Those of failed Scenarios are open when the page loads; the others are closed.
- [ ] Each transcript can be linked to from inside the page, and such a link opens it.
- [ ] A transcript is shown in the language it was held in. Cost is not shown per Scenario.
- [ ] The page still holds no script (criterion 3 of the Spec).
