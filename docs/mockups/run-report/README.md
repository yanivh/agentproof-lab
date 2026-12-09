# Mockup: Run report

A static mockup of the readable Run report that `agentproof run` writes next to each Run file (ADR-0007), for the MVP 1 starter Scenario set (24 Scenarios). All data is synthetic. Open `index.html` in a browser; it needs no server and no JavaScript.

## Questions this mockup should answer

1. **Can a Quality reviewer read it?** Can someone who has not seen the code tell from the top of the page whether this Agent version may ship, and why not?
2. **Are problems first?** MVP 1 has no comparison yet, so "regressions first" becomes "failed Scenarios first", each with a one-line reason and a link to its transcript.
3. **Is "not checked" clearly different from "passed"?** It is a hatched grey label with words, never a green tick. See the comparison section at the bottom, where an agent reports no details.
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
