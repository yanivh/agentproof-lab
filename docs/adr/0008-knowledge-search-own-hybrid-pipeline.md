# ADR-0008: Knowledge search is a thin hybrid pipeline of our own, with recency enforced in code

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002, ADR-0006, ADR-0007
- **TL;DR:** The runtime finds passages by combining keyword search and meaning-based search (using an embedding API) in SQLite, merges them by rank, and removes outdated passages before the agent sees them, without a RAG framework.
- **Quality goals:** **Grounded** — keyword search catches exact product names, multilingual embeddings let German questions find English documents, and superseded passages are filtered in code so trap documents cannot be cited as current. **Traceable** — every stage (keyword, vector, merge, recency filter) is ours and can report its own results and latency. **Responsive in voice** is a cost: the embedding API adds network time to each search.

## Context

Knowledge search must be hybrid (KS-2), multilingual (KS-3), cite sources and prefer the newest valid document (KS-5), within about 300 ms in voice (KS-4). Storage is SQLite with FTS5 and `sqlite-vec` (ADR-0007); models are reached through the AI SDK (ADR-0006).

## Decision

- No RAG framework: a small pipeline in the TypeScript runtime.
- Documents are split by Markdown heading; each passage is tagged with document type, language, valid-from date and company.
- Keyword search (FTS5, BM25) and meaning-based search (`sqlite-vec`) run side by side; results are merged with Reciprocal Rank Fusion.
- Embeddings come from a multilingual embedding API through the AI SDK; the embedding model is configurable.
- After merging, passages superseded by a newer valid document are removed in code, before the agent sees them. Which document supersedes which is decided by **Subject**: every document names its Subject in its frontmatter, and among documents with the same Subject and language, the one with the newest valid-from date that is already in force wins.

Rules by situation:

| Situation | What Knowledge search does | MVP |
|---|---|---|
| Two documents, same Subject, both in force | Only the newest valid-from date is returned | 1 |
| Same Subject in German and English | Each language is resolved separately; the newest in each wins | 1 |
| A Subject used by only one document | Returned normally; ingestion warns, since it may be a typo | 1 |
| A document without a Subject | Ingestion rejects it | 1 |
| Valid-from date in the future | Returned, labelled **upcoming**, never as current | 2 |
| Which day is "today" | MVP 1: the real date. From MVP 2: the Run's **As-of date**, sent as `as_of` on `/turn`, so Baselines do not shift when a document comes into force | 2 |

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Own pipeline, embedding API (chosen) | Every stage visible and measurable; strong multilingual embeddings; nothing to host | Network time per query; an API key needed even locally |
| Own pipeline, local embedding model | Tens of milliseconds, free, offline | Somewhat lower quality; model download |
| LangChain or LlamaIndex | Ready-made components | Hides the stages we want to measure; its Tool and agent abstractions clash with ADR-0002 |

## Consequences

- The embedding model is part of the Agent version: changing it requires re-ingesting documents and changes the Agent version hash (ADR-0004).
- Query embedding time is logged per search; if voice misses its budget, caching query embeddings or switching to a local model is the first lever, and the configurable model makes that a configuration change.
- The Knowledge editor's only extra duty is naming the Subject consistently; a new document then wins automatically, with no link to the old one to forget.
