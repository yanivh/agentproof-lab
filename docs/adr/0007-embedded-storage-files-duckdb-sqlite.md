# ADR-0007: Embedded storage — JSON files with DuckDB for the harness, SQLite for the runtime

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0001, ADR-0004, ADR-0006
- **TL;DR:** There is no database server. The harness writes each Run and each Baseline as a JSON file and queries them with DuckDB. The runtime keeps its documents, search indexes and Turn records in one SQLite file.
- **Quality goals:** **Easy to adopt**: installing the harness needs no database. **Regression-safe**: Baselines are JSON files committed to the repository, so CI (the automatic checks that run on every pull request) finds them without setup, and every change to a Baseline is reviewed in a pull request. **Traceable**: Run files and Turn records are plain data that anyone can open and read. **Grounded**: keyword search and search by meaning sit side by side in one SQLite file.

## Context

"Embedded" storage runs inside the program itself, as a library working on local files, instead of as a separate database server. JSON is a common plain-text data format. DuckDB is an embedded engine for analysing data, and it can query JSON files directly. SQLite is an embedded database stored in a single file.

The vision favoured one Postgres database server with pgvector, its add-on for searching by meaning, to hold Runs, transcripts and vectors. But adopters install only the Python harness, CI needs the Baseline on every pull request, and the runtime's knowledge is small (about 40 documents, a few hundred Passages). The two sides also use storage differently. The harness writes once per Run and then analyses. The runtime writes many small Turn records and searches.

## Decision

- **Harness**: each Run is written as a JSON file, with a readable report next to it. Baselines are JSON files committed to the repository. The JSON files are the source of truth. DuckDB queries them directly for comparisons and, later, for the Runs dashboard.
- A Run file records, for each Run: the Agent version (confirmed or unconfirmed), the Scenario set and its version, the Judge and Simulated caller models, the date and the total cost. For each Scenario it records: each check as passed, failed or not checked, the Judge scores, the transcript with details, the turns and the time taken.
- Run files live in `runs/` and are git-ignored, because an external team's transcripts may hold its own customers' data. Baselines hold scores only, never transcripts, so they are safe to commit.
- **Runtime**: one SQLite file holds the knowledge Passages, the keyword search index (FTS5, SQLite's built-in full-text search), the meaning vectors (`sqlite-vec`, an add-on for searching vectors in SQLite) and the Turn records.
- Knowledge search sits behind a small interface in the runtime. So for a large deployment, a database server such as Postgres with pgvector can replace SQLite without changing Skills or the Agent definition.

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Files + DuckDB for the harness, SQLite for the runtime (chosen) | Each engine fits how its side uses storage; no server; Baselines in git | Two embedded engines to learn |
| One Postgres with pgvector | One place for all data; one query language across Runs and turns | Adopters and CI need a database; Baselines live outside git |
| DuckDB everywhere | One engine | Only one program can write at a time; the full-text index must be rebuilt after changes; saving the vector index is still experimental |
| SQLite everywhere | One engine | Runs must be imported before they can be compared |

## Consequences

- The Run file format becomes a contract of its own, read by comparisons, CI and the dashboard, and it is versioned like the Adapter.
- During a Run, several conversations run at the same time and write Turn records at the same time. SQLite therefore runs in WAL mode (write-ahead logging), which lets reads go on while a write is in progress; writes still happen one at a time.
- This ADR replaces the vision's favoured choice, "pgvector in Postgres".

## Open questions (deferred, not blocking)

- [ ] How many repeat Runs per Scenario, and how large a drop in scores, should make the CI check fail (MVP 2, set using real Run data).
