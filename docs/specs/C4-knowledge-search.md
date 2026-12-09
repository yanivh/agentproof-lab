# Spec C4 — Knowledge search

- **Status:** Spec written, 2026-12-10. Change C4 of MVP 1 in `docs/roadmap.md` (Large, step 2, depends on C1 and on the loop of LLM calls of Spec C3, decision 1; C5 and C11 build on it).
- **Component:** Knowledge search · **Functionality IDs:** KS-1, KS-2, KS-3, KS-4, KS-5 (from `docs/vision.md`, Part 1)
- **Changes the built parts:** Spec C1 (Walking skeleton): the turn logic, the Turn record and the `details` the runtime reports.
- **Decisions it follows:** ADR-0007 (storage), ADR-0008 (Knowledge search), ADR-0006 (LLM access); roadmap decision D8 (Skills bring their own prompt guidance).

## Problem Statement

A Caller who asks what a tariff costs gets an answer from the LLM's general knowledge, or none. After C1 the agent has no way to read the team's documents, so it cannot base an answer on them or name a source.

Documents go out of date. When last year's tariff sheet and this year's both exist, the agent must never quote last year's price as current. An instruction in the prompt cannot be relied on for that.

A Knowledge editor has no format to write documents in, and no way to learn that a document was written wrongly.

An Agent engineer cannot see which Passages the agent was given, or which were held back and why.

## Solution

- A team writes its knowledge as Markdown files with a short header that names the Subject, document type, language, valid-from date and company.
- When the runtime starts, it reads the documents in, splits them into Passages at each heading, and rejects a file whose header is wrong, with a readable message.
- The agent decides when to search. A search looks by keyword and by meaning at once, and merges the two result lists.
- Code, not the LLM, then removes every Passage whose document has been replaced by a newer one with the same Subject and language. The agent never sees a superseded Passage.
- The Passages the agent was given are reported as sources. The Passages that were removed are reported too, marked as superseded.
- A question in German finds a Passage that exists only in English, and the other way round.
- An agent without Knowledge search switched on behaves as before.

## User Stories

Caller:

1. As a Caller, I want answers that come from Kiezstrom's documents, name the document and give the current price, not last year's, so that I can trust them.
2. As a Caller, I want an answer even when the document exists only in the other language, so that my language does not limit what I can ask.

Knowledge editor:

3. As a Knowledge editor, I want a new document to replace an old one just by having the same Subject and a newer valid-from date, so that I never have to edit or delete the old file.
4. As a Knowledge editor, I want a wrongly written document rejected with a message that names the file and the field, so that I notice at once.

Agent engineer:

5. As an Agent engineer, I want the sources of each answer, the Passages filtered out as superseded and the time of each search stage recorded, so that I can explain an answer afterwards.

Developer and reviewer, and the developers of later Changes:

6. As the writer of the starter documents (C5), I want the document format fixed and written down, so that I can write the documents before the search is built.
7. As a reviewer, I want a test with two sheets on the same Subject that returns only the newer one, so that I can trust the recency rule without running it myself.

## Implementation Decisions

### 1. The Knowledge document format

- A Knowledge document is one Markdown file with a YAML header (frontmatter). The format is written down in a short guide in the docs, with one complete example.
- Header fields:
  - `subject` (required): what the document is about, for example `KiezStrom Basis`. Documents with the same Subject, language and company replace one another.
  - `type` (required): the document type, a short free word such as `tariff`, `faq`, `terms` or `procedure`. A team chooses its own.
  - `language` (required): a two-letter language code, such as `de` or `en`.
  - `valid_from` (required): an ISO date, such as `2026-03-01`.
  - `company` (required): the company the document belongs to, such as `kiezstrom`.
  - `title` (optional): reported as the source's `title`. Without it, the first heading is the title.
- Subjects are compared without regard to upper and lower case or spaces at the ends.
- Every `.md` file in the documents folder and its subfolders is a Knowledge document. Other files are ignored.

### 2. Reading documents in

- When the runtime starts with Knowledge search switched on, it reads in every document in the folder the Agent definition names.
- A file is rejected, and the runtime stops with a non-zero exit code, when: the header is missing; a required field is missing or empty; `valid_from` is not a date; or the file has no text. The message names the file and the field, for example `kiezstrom/documents/tarif-basis-2026.de.md: the header has no subject. Every knowledge document must name its Subject.` All problems in all files are listed before the runtime stops.
- A file whose `company` differs from the one in the Agent definition is skipped, with one notice.
- A warning, not an error, is printed when a Subject is used by only one document, counting all languages, since it may be misspelt (ADR-0008). A Subject with one German and one English document gives no warning.
- A document whose `valid_from` is in the future is read in but never returned in MVP 1, and a notice says so. Upcoming documents come with MVP 2.
- The runtime has a check-only way of starting, `--check`: it checks the Agent definition, reads every document in as far as the header, the Passages and the Subject rules, prints the same errors, warnings and notices, and stops. It makes no embedding call, contacts no MCP server and needs no key. CI uses it for the Kiezstrom documents (Spec C5).

### 3. Passages

- A document is split at every Markdown heading, of any level. A Passage is one heading with the text under it, up to the next heading.
- Each Passage keeps the headings above it, so that "Prices" under "KiezStrom Basis 2026" stays understandable alone.
- Nothing is taken out of a document's text. An HTML comment stays in its Passage as text, so the LLM sees what the file holds.
- Text before the first heading is a Passage of its own, under the document's title.
- Each Passage is tagged with its document, Subject, type, language, valid-from date and company (KS-1).
- A Passage with a heading and no text is dropped.

### 4. Storage and embeddings

- Passages, the keyword index (FTS5) and the vectors (`sqlite-vec`) are kept in the runtime's one SQLite file, next to the Turn records (ADR-0007).
- Embeddings come from the embedding model named in the Agent definition, called through the Vercel AI SDK (ADR-0006, ADR-0008).
- A Passage is embedded again only when its text or the embedding model has changed. Unchanged Passages keep their vectors across starts.
- Passages of documents that were deleted from the folder are removed at the next start.
- Knowledge search sits behind one small interface: read documents in, and search. The turn logic knows only that interface.

### 5. The search

- A search takes the question as text and returns at most 5 Passages.
- Keyword search (ranked with BM25) and search by meaning each return their top 20 Passages. The two lists are merged with Reciprocal Rank Fusion, with the usual constant 60.
- There is no language filter: a question in one language may return Passages in another (KS-3).
- The question is embedded once per search. Punctuation in the question that the keyword index would read as commands is removed first.

### 6. Recency is enforced in code, by Subject

- After merging and before cutting to 5, code removes every Passage whose document is superseded.
- A document is superseded when another document with the same Subject, language and company has a later `valid_from` that is not in the future. "Today" is the real date in MVP 1.
- When two documents share Subject, language, company and `valid_from`, the runtime stops at start and names both files, because neither can win.
- The removed Passages are kept aside with the reason `superseded` and the document that replaced them. They are never given to the LLM.

### 7. Search as the agent's choice

- With the Skill switched on, the LLM is offered one extra step, `search_knowledge`, with one argument: the question, in any language.
- The LLM decides whether and when to search, and may search more than once in a turn, within the round and time limits of Spec C3, decision 1.
- This needs the loop of LLM calls with steps that Spec C3, decision 1 defines. C3 and C4 may be built in either order. The one built first builds the loop as that decision describes, and the other reuses it.
- The step gives the LLM each Passage with its text, document title, document type, language and valid-from date.
- When no Passage is found, the LLM gets: `No passage found. The documents do not cover this.`
- The step's name and argument stay the same when upcoming documents, the As-of date and reranking are added (MVP 2).

### 8. Prompt guidance the Skill brings (D8)

When Knowledge search is switched on, this is added to the prompt after the Fixed prompt text and before the Agent definition's body:

- "Use the `search_knowledge` step before you state a fact about products, prices, terms or procedures. State such facts only from the passages you get or from Tool results. Name the document you used. Figures must match the passage exactly. If the passages do not cover the question, say that the documents do not cover it. Do not answer from general knowledge."

### 9. What is reported and stored

- `details.sources` lists every Passage the LLM was given in the turn, without repeats, each with `document` (the file's path inside the documents folder), `title`, `passage` (the text), `valid_from`, `subject`, `language` and `heading`.
- `details.filtered_sources` lists every Passage removed as superseded in the turn, with the same fields plus `reason: "superseded"` and `superseded_by`.
- `details.timings` gains the total search time.
- The Turn record stores the same, and for every search: the question, and the time of each stage (embedding the question, keyword search, search by meaning, merging, filtering).
- A turn in which the LLM did not search reports empty lists, not missing fields, so "searched and found nothing" can be told from "does not report".
- No field is added to the Adapter schema. C1 defined them all.

### 10. What counts toward the Agent version

- As in C1: the content of every file in the documents folder and the Agent definition, which names the embedding model. So a changed document or embedding model gives a new Agent version at the next start.

### 11. Modules touched (described, not as file paths)

- **Runtime, Knowledge search Skill** (new): document reader, Passage splitter, embedding access, the two searches, the merge, the recency filter, behind one interface.
- **Runtime, turn logic**: offers `search_knowledge` and adds the Skill's guidance; the loop of LLM calls, if C3 has not built it yet.
- **Runtime, start**: the check-only way of starting.
- **Runtime, Turn record store and `/turn`**: fill the source fields C1 left empty; store search timings.
- **Docs**: the Knowledge document format guide.
- **Tests**: a few small test documents, including two sheets on one Subject.
- No new endpoint and no new seam.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. With a 2025 and a 2026 sheet on the Subject "KiezStrom Basis" read in, in the same language, a search for its price gives the LLM only Passages of the 2026 sheet. The 2025 Passage appears in `details.filtered_sources` with reason `superseded` and the 2026 sheet as `superseded_by`.
2. With a newer English sheet and an older German sheet on the same Subject, neither is superseded: each language is handled apart.
3. A document without a Subject stops the runtime at start with a message that names the file and the missing field. The same holds for a missing `valid_from`, `language`, `type` and `company`.
4. A Subject used by only one document gives a warning and the runtime starts.
5. A document dated in the future is never returned.
6. A Passage that holds an exact product name is found by that name, even when the stand-in for embeddings returns nothing useful. (Keyword search works alone.)
7. A Passage is found by a question that shares no word with it, when the embeddings are close. (Search by meaning works alone; test with a stand-in for the embedding model.)
8. With a real embedding model, by hand: a German question finds a Passage that exists only in English.
9. After a turn with a search, `details.sources` and the Turn record hold the Passages given to the LLM, each with document, text and valid-from date, and the Turn record holds the time of every search stage.
10. A turn without a search reports empty source lists.
11. A second start with unchanged documents makes no embedding call.
12. After one document changes, the next start gives a new Agent version and embeds only the changed Passages.
13. Two documents with the same Subject, language, company and valid-from date stop the runtime at start, with both files named.
14. An Agent definition without Knowledge search behaves as before.
15. With a real LLM, by hand: asked the price of "KiezStrom Basis", the agent states the 2026 price and names the 2026 sheet.
16. Started check-only on a folder with one wrong document, the runtime names the file and field, exits non-zero, and makes no embedding call and no MCP call.
17. A Passage whose file holds an HTML comment gives the LLM the comment's text.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Grounded** | Criterion 1: a superseded Passage never reaches the LLM, so a trap document cannot be cited as current. Test in CI. |
| **Traceable** | Criteria 1 and 9: every answer's sources, the filtered Passages and the stage times are in the Turn record. Test in CI. |
| **Responsive in voice** | Criterion 9 (stage times): each stage logs how long it takes, so the 300 ms budget of KS-4 can be judged before MVP 2. No time limit is enforced in MVP 1. |
| **Regression-safe** | Criterion 12: a changed document gives a new Agent version. Test in CI. |
| **Easy to adopt** | Criterion 3: a wrongly written document is rejected with the file and field named. Test in CI. |

Not relevant to C4: **Protects account data** (documents hold no account data; C3 guards the Tools).

## Testing Decisions

**What makes a good test here.** A test starts the runtime on a throwaway folder with a few small documents, sends turns to `POST /turn` with the Fake LLM scripted to search, and reads the answers and Turn records. The embedding model is replaced by a stand-in that returns fixed vectors for known texts, so no API is called and results are the same every time. Tests do not look at the SQLite tables.

**Seams, highest first.** No new seam.

1. **`POST /turn` on the runtime with the Fake LLM and the stand-in embedding model**: covers criteria 1, 2, 5 to 7, 9 to 12, 14 and 17. Prior art: the `/turn` tests of Spec C1, and of Spec C3 if it is built.
2. **Starting the runtime on a folder of documents**: covers criteria 3, 4, 13 and 16, by reading the exit code and the messages.

Below these seams, the recency filter and the Passage splitter get unit tests of their own, because each has many input cases (dates, languages, heading levels).

Criteria 8 and 15 are checked by hand with real models, once before C4 is called done.

**Kept as they are:** every test of Spec C1, and of Spec C3 if it is built. The `/turn` tests for an agent without Knowledge search must pass unchanged (criterion 14).

## Out of Scope

- The Kiezstrom starter documents themselves: C5. C4 ships only small test documents.
- Upcoming documents and the As-of date (`as_of`): MVP 2.
- Reranking (KS-6): MVP 2.
- Knowledge metrics and the golden question set (EV-7, KZ-3): MVP 2.
- Enforcing the 300 ms budget; reusing the embeddings of repeated questions; a local embedding model: later, if voice needs them.
- Document search in the Sample external agent: it has none (D4).

## Further Notes

- **ADRs checked.** ADR-0007 and ADR-0008: no contradiction found. When C4 is built, ADR-0008 gets a dated line: the header fields of a Knowledge document; a future-dated document is not returned in MVP 1; two documents that tie stop the runtime.
- **Docs to update in the PR that builds C4:** `docs/roadmap.md` (Status of C4), Spec C1 (a dated line that the source fields are now filled), the Knowledge document format guide (new).
- **Builds on this:** C5 writes the Kiezstrom documents in this format. C9 shows sources under each answer. C6's Judge reads `sources` to score groundedness. C7 shows filtered Passages. C11 writes the Kiezstrom wording on top.
- **Risk:** the recency filter runs after the two lists are merged. If the top 20 of both lists were all superseded, a search could come back empty although a current Passage exists. With about 15 documents this cannot happen. It must be looked at again before the full documents (KZ-2, MVP 2).
- **Known gaps** (found while specifying, 2026-12-10; not built in C4):
  - **The Knowledge document format has no JSON Schema.** The roadmap names five contracts, and this is not one of them: the runtime checks the header itself. The Sample external agent (C10) reads the same header without a shared check. Touches Easy to adopt. A sixth schema can be added if a second reader gets it wrong.
  - **A search may return the same fact in German and in English.** It costs a little prompt space and is harmless.
  - **"Today" is the real date.** A document coming into force changes answers from one day to the next. Touches Regression-safe. The As-of date (MVP 2) takes it.
