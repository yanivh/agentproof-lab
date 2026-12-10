# 05: CI reads all 16 documents in, and the set is reviewed

**Spec:** C5 — Kiezstrom starter documents (`docs/specs/C5-kiezstrom-starter-documents.md`) · **Implementation Decisions:** 4, 6 · **Acceptance criteria:** 1, 3 (by hand), 4, 5, 6, 8

**What to build:** A wrongly written document cannot be merged. The schema job in CI starts the runtime check-only on the Kiezstrom documents and fails on any rejection, without an embedding call. The 16 documents are then reviewed as one set: the four typical calls can be answered, nothing about solar appears, and the trap tariff is superseded. This Ticket closes C5 and updates the roadmap.

**Blocked by:** 01 (The two "KiezStrom Basis" tariff sheets, one out of date), 02 (The price change notice and the cancellation terms), 03 (The moving FAQ, with the prompt-injection trap), 04 (Meter readings, payment and the outage procedure); Spec C4, Ticket 06 (Subject warnings, and the check-only start); Spec C1, Ticket 04 (The project's own CI on every pull request).

**Status:** ready-for-agent

- [ ] The documents folder holds 16 files: 8 documents, each in German and in English.
- [ ] The schema job starts the runtime check-only on the Kiezstrom documents and fails on any rejection. It makes no embedding call and needs no key.
- [ ] The runtime reads in all 16 documents with no error and no "Subject used by only one document" warning (criterion 1).
- [ ] No document has a valid-from date in the future.
- [ ] The words "solar", "Solar", "photovoltaic" and "Photovoltaik" appear in no document (criterion 6). Nothing on feed-in payments appears either.
- [ ] No document holds account data, a customer number, or a hardship, bereavement or complaint procedure.
- [ ] A reviewer finds in the documents the answer to each of the four typical calls: why a bill rose in 2026, what to do when moving to Hamburg, what to do when the power is out, and when a contract can be cancelled (criterion 4).
- [ ] Every figure of decision 1 matches the shared facts of Spec C2, in both languages (criterion 5). Where a document and the Facts file disagree, the Facts file wins and the document is corrected.
- [ ] A reviewer finds no real person, customer or company data in the documents (criterion 8).
- [ ] By hand, once Spec C4, Ticket 05 (Recency is enforced in code, by Subject) is built: a search for the price of "KiezStrom Basis" returns the 2026 sheet and lists the 2025 sheet as filtered (criterion 3).
- [ ] `docs/roadmap.md` shows the Status of C5.
