# ADR-0008: Knowledge search is a thin hybrid pipeline of our own, with recency enforced in code

- **Status:** Accepted
- **Date:** 2026-12-09
- **Deciders:** Yaniv
- **Related:** ADR-0002, ADR-0006, ADR-0007
- **TL;DR:** The runtime finds Passages by combining keyword search with search by meaning in SQLite, merges the two result lists by rank, and removes outdated Passages before the agent sees them. It does this with a few steps of our own code, not with a ready-made framework.
- **Quality goals:** **Grounded**: keyword search catches exact product names, embeddings that work across languages let German questions find English documents, and code removes superseded Passages, so trap documents cannot be cited as current. **Traceable**: every stage (keyword, vector, merge, recency filter) is our own code and can report its own results and time taken. **Responsive in voice** pays a cost: calling the embedding service adds network time to each search.

## Context

Search by meaning works with embeddings: a model turns each Passage, and each question, into a list of numbers (a vector) so that texts with similar meaning get similar numbers. "Hybrid" search combines this with ordinary keyword search, and a "pipeline" is a fixed series of steps.

Knowledge search must be hybrid (KS-2), work across languages (KS-3), cite sources and prefer the newest valid document (KS-5), all within about 300 ms in voice (KS-4). Storage is SQLite with FTS5 (its built-in keyword search) and `sqlite-vec` (an add-on for vector search) (ADR-0007). Models are reached through the AI SDK (ADR-0006).

## Decision

- No RAG framework, meaning no ready-made library for retrieval-augmented generation (finding Passages and handing them to the LLM). Instead, a small pipeline in the TypeScript runtime.
- Documents are split at each Markdown heading. Each Passage is tagged with its document type, language, valid-from date and company.
- Keyword search (FTS5, ranked with BM25, a standard formula for scoring keyword matches) and search by meaning (`sqlite-vec`) run side by side. Their results are merged with Reciprocal Rank Fusion, a simple method that ranks a Passage higher the nearer it is to the top of each list.
- Embeddings come from an embedding service that works across languages, called through the AI SDK. The embedding model can be changed in the settings.
- After merging, code removes Passages that a newer valid document has superseded, before the agent sees them. Which document supersedes which is decided by **Subject**. Every document names its Subject in its frontmatter (the settings block at the top of the file). Among documents with the same Subject and language, the one with the newest valid-from date that is already in force wins.

Rules by situation:

| Situation | What Knowledge search does | MVP |
|---|---|---|
| Two documents, same Subject, both in force | Only the one with the newest valid-from date is returned | 1 |
| Same Subject in German and English | Each language is handled separately; the newest in each language wins | 1 |
| A Subject used by only one document | Returned normally; loading the document gives a warning, since the Subject may be misspelt | 1 |
| A document without a Subject | Loading the document fails | 1 |
| Valid-from date in the future | Returned, labelled **upcoming**, never as current | 2 |
| Which day is "today" | MVP 1: the real date. From MVP 2: the Run's **As-of date**, sent as `as_of` on `/turn`, so Baselines do not shift when a document comes into force | 2 |

## Options considered

| Option | Pros | Cons |
|---|---|---|
| Our own pipeline, embedding service (chosen) | Every stage visible and measurable; strong embeddings across languages; nothing to host | Network time for each search; an API key is needed even when running locally |
| Our own pipeline, embedding model running locally | Tens of milliseconds, free, works offline | Somewhat lower quality; the model must be downloaded |
| LangChain or LlamaIndex (popular ready-made frameworks) | Ready-made parts | Hides the stages we want to measure; its own way of handling Tools and agents conflicts with ADR-0002 |

## Consequences

- The embedding model is part of the Agent version. Changing it means loading all documents again, and it changes the Agent version hash (ADR-0004).
- The time to compute each question's embedding is logged for every search. If voice is too slow, the first fixes to try are reusing the embeddings of repeated questions or switching to a local model; since the model is a setting, switching is only a configuration change.
- The only extra duty for the person who edits the knowledge is to name the Subject consistently. A new document then wins automatically, and there is no link to the old document that someone could forget to update.
