# Mockup: Run report

A static mockup of the readable Run report. `agentproof run` writes this report next to each Run file, the machine-readable record of a Run (ADR-0007). The mockup shows the starter Scenario set of MVP 1, the first minimum viable product, which has 24 Scenarios. All data is synthetic. Open `index.html` in a browser. It needs no server, and its small script only adds tooltips.

## Screenshots

Light mode, at 2× resolution. The page also has a dark mode that follows the computer's setting.

| | |
|---|---|
| ![The finding, the Scenario matrix and what to look at first](images/overview.jpg) | **Overview**: the one-sentence finding, the Scenario matrix (6 use cases × 4 callers), what to look at first, and a side column that identifies the Run: Agent version, Scenario set, models, cost |
| ![Pass rate per check](images/checks.jpg) | **How each check went**: pass rate per Rule check and Judge score, as a list of meters |
| ![All Scenarios as a table](images/scenarios-table.jpg) | **All Scenarios**: the matrix's data as a table, so that screen-reader users get the same information as the matrix |
| ![A failed transcript](images/transcript-failure.jpg) | **A failed transcript**: the failing turn marked, with Tool calls, sources, latency (how long the agent took to answer) and the Judge's reason |
| ![Not checked](images/not-checked.jpg) | **Not checked**: how an agent that reports no details looks, with an unconfirmed version |

## Charts and why

- **Scenario matrix**: a grid of pass and fail cells, not a chart with a scale. Failures are full-colour blocks with an icon. Passes are a pale tint, so the 5 failures stand out from the 19 passes. Every cell links to its transcript and has a tooltip, and the full table holds the same data.
- **Meter list** for pass rates: one bar per check, showing passes out of the Scenarios that check applies to. Every bar is the same blue, because a pass rate is an amount, not a status. The failures are named in words beside each bar.
- **Thin segmented bar** for cost: the total split into three parts, with the figures in the legend beside it. The three colours come from the project's tested colour set and are readable in both light and dark mode.

## Questions this mockup should answer

1. **Can a Quality reviewer read it?** Can someone who has not seen the code tell from the top of the page whether this Agent version may ship, and why not?
2. **Are problems first?** MVP 1 cannot compare versions yet, so it cannot show regressions (things that got worse) first. Instead it shows failed Scenarios first, each with a one-line reason and a link to its transcript.
3. **Is "not checked" clearly different from "passed"?** It is a grey label with a dashed outline and words, never a green tick. See the comparison section at the bottom, where an agent reports no details.
4. **Are transcripts one step away?** Each failed Scenario links to its transcript. The failing turn is marked, with the Tool calls, sources, latency and the Judge's reason next to it.

## Proposals the mockup makes, to confirm before the Spec

| # | Proposal | Shown where |
|---|---|---|
| 1 | **When a Scenario passes**: every check that applies passes, it is fully resolved, and tone is at least 3 out of 5 | Note under the table |
| 2 | **Judge scales**: resolved = yes, in part or no; grounded = yes or no; tone = 1–5 | Judge columns |
| 3 | **Four states for a check**: passed, failed, not checked (data not reported), does not apply (not part of this use case) | Legend |
| 4 | **A Scenario with "not checked" checks is "partly checked"**, never "pass" | Comparison section |
| 5 | **Refused calls to Protected Tools are shown and counted** next to the count of data leaks, but are not failures | Summary boxes at the top, moving · calm · de |
| 6 | **Superseded documents that were filtered out are shown** in the turn details, so you can see how the agent handled the outdated tariff that the Scenario uses as a trap | bill-higher · calm · en |
| 7 | **The headline shows the Run's identity**: Agent version (confirmed or unconfirmed), Scenario set and version, Judge and Simulated caller models, cost | Header |
| 8 | **The readable report is one self-contained HTML file** with no JavaScript, so it can be attached to a pull request or an email | The file itself |

## Open points

- [ ] German transcripts are shown as they are, with no translation. Does an English-speaking reviewer need a translation of the failing turn?
- [ ] Should passed Scenarios have their transcripts in the report too (a larger file), or only in the Run file?
- [ ] Is cost per Scenario needed, or is the Run total enough for MVP 1?
