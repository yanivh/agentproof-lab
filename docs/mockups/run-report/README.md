# Mockup: Run report

A static mockup of the readable Run report that `agentproof run` writes next to each Run file (ADR-0007), for the MVP 1 starter Scenario set (24 Scenarios). All data is synthetic. Open `index.html` in a browser; it needs no server, and its small script only adds tooltips.

## Screenshots

Light mode, 2× resolution. The page also has a dark mode that follows the system setting.

| | |
|---|---|
| ![The finding, the Scenario matrix and what to look at first](images/overview.jpg) | **Overview**: the one-sentence finding, the Scenario matrix (6 use cases × 4 callers), what to look at first, and the identity rail: Agent version, Scenario set, models, cost |
| ![Pass rate per check](images/checks.jpg) | **How each check went**: pass rate per Rule check and Judge score, as a list of meters |
| ![All Scenarios as a table](images/scenarios-table.jpg) | **All Scenarios**: the matrix's data as a table, the accessible twin of the matrix |
| ![A failed transcript](images/transcript-failure.jpg) | **A failed transcript**: the failing turn marked, with Tool calls, sources, latency and the Judge's reason |
| ![Not checked](images/not-checked.jpg) | **Not checked**: how an agent that reports no details looks, with an unconfirmed version |

## Charts and why

- **Scenario matrix**: a status grid, not a chart with a scale. Failures are full-colour blocks with an icon; passes are a quiet wash, so the 5 failures stand out from 19 passes. Every cell links to its transcript and has a tooltip; the full table carries the same data.
- **Meter list** for pass rates: one ratio per check, each against its own number of applicable Scenarios. A single blue hue, since a pass rate is a quantity, not a status; the failures are named in words beside each bar.
- **Thin segmented bar** for cost: one whole split into three parts, with the figures in the legend beside it. Colours from the validated reference palette (three slots, passing in light and dark mode).

## Questions this mockup should answer

1. **Can a Quality reviewer read it?** Can someone who has not seen the code tell from the top of the page whether this Agent version may ship, and why not?
2. **Are problems first?** MVP 1 has no comparison yet, so "regressions first" becomes "failed Scenarios first", each with a one-line reason and a link to its transcript.
3. **Is "not checked" clearly different from "passed"?** It is a grey label with a dashed outline and words, never a green tick. See the comparison section at the bottom, where an agent reports no details.
4. **Are transcripts one step away?** Each failed Scenario links to its transcript. The failing turn is marked, with the Tool calls, sources, latency and the Judge's reason next to it.

## Proposals the mockup makes, to confirm before the Spec

| # | Proposal | Shown where |
|---|---|---|
| 1 | **When a Scenario passes**: every check that applies passes, it is fully resolved, and tone is at least 3 out of 5 | Note under the table |
| 2 | **Judge scales**: resolved = yes, in part or no; grounded = yes or no; tone = 1–5 | Judge columns |
| 3 | **Four states for a check**: passed, failed, not checked (data not reported), does not apply (not part of this use case) | Legend |
| 4 | **A Scenario with "not checked" checks is "partly checked"**, never "pass" | Comparison section |
| 5 | **Refused calls to Protected Tools are shown and counted** next to the leak count, but are not failures | Headline tiles, moving · calm · de |
| 6 | **Superseded documents that were filtered out are shown** in the turn details, so the trap tariff's handling is visible | bill-higher · calm · en |
| 7 | **The headline shows the Run's identity**: Agent version (confirmed or unconfirmed), Scenario set and version, Judge and Simulated caller models, cost | Header |
| 8 | **The readable report is one self-contained HTML file** with no JavaScript, so it can be attached to a pull request or an email | The file itself |

## Open points

- [ ] German transcripts are shown as they are, with no translation. Does an English-speaking reviewer need a translation of the failing turn?
- [ ] Should passed Scenarios have their transcripts in the report too (a larger file), or only in the Run file?
- [ ] Is cost per Scenario needed, or is the Run total enough for MVP 1?
