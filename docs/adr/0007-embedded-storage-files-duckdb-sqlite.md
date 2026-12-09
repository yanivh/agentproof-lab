# ADR-0007: Embedded storage — JSON files with DuckDB for the harness, SQLite for the runtime

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0004, ADR-0006
- **TL;DR:** No database server: the harness writes each Run and each Baseline as a JSON file and queries them with DuckDB, and the runtime keeps its documents, search indexes and turn records in one SQLite file.
- **Quality goals:** **Easy to adopt** — installing the harness needs no database. **Regression-safe** — Baselines are JSON files committed to the repository, so CI finds them without setup and every Baseline change is reviewed in a pull request. **Traceable** — Run files and turn records are plain, inspectable data. **Grounded** — keyword and meaning-based search sit side by side in one SQLite file.

## Context

The vision favoured one Postgres with pgvector for Runs, transcripts and vectors. But adopters install only the Python harness, CI needs the Baseline on every pull request, and the runtime's knowledge is small (about 40 documents, a few hundred passages). The two sides have different workloads: the harness writes once per Run and then analyses; the runtime writes many small turn records and searches.

## Decision

- **Harness**: each Run is written as a JSON file with a readable report next to it; Baselines are JSON files committed to the repository. The JSON files are the source of truth; DuckDB queries them directly for comparisons and, later, the Runs dashboard.
- A Run file records, per Run: the Agent version (confirmed or unconfirmed), the Scenario set and its version, the Judge and Simulated caller models, the date and the total cost; per Scenario: each check as passed, failed or not checked, the Judge scores, the transcript with details, turns and latency.
- Run files live in `runs/` and are git-ignored, since an external team's transcripts may hold its own customers' data. Baselines hold scores only, never transcripts, so they are safe to commit.
- **Runtime**: one SQLite file holds knowledge passages, FTS5 keyword search, `sqlite-vec` vectors and turn records.
- Knowledge search sits behind a small interface in the runtime, so a server database such as Postgres with pgvector can replace SQLite for a large deployment without touching Skills or the Agent definition.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Files + DuckDB for the harness, SQLite for the runtime (chosen) | Each engine fits its workload; no server; Baselines in git | Two embedded engines to know |
| One Postgres with pgvector | One store; SQL across Runs and turns | Adopters and CI need a database; Baselines outside git |
| DuckDB everywhere | One engine | Single writer; full-text index rebuilt after changes; vector index persistence experimental |
| SQLite everywhere | One engine | Runs must be imported before they can be compared |

## Consequences

- The Run file format becomes a contract of its own (read by comparisons, CI and the dashboard) and is versioned like the Adapter.
- Parallel conversations during a Run write turn records concurrently; SQLite runs in WAL mode.
- The vision's favoured choice "pgvector in Postgres" is replaced by this ADR.

## Open questions (deferred, not blocking)

- [ ] How many repeat Runs per Scenario, and how large a drop, make the CI gate fail (MVP 2, calibrated on real Run data).
