# 02: The price change notice and the cancellation terms

**Spec:** C5 — Kiezstrom starter documents (`docs/specs/C5-kiezstrom-starter-documents.md`) · **Implementation Decisions:** 1 (documents 3 and 7), 2, 5 · **Acceptance criteria:** 4 (why a bill rose; when a contract can be cancelled), 5 (for these documents)

**What to build:** A Caller can be told why a bill rose in 2026 and when a contract can be cancelled. Two documents, each written once in German and once in English: the notice "Price change 2026" and the "Cancellation terms". Four files.

**Blocked by:** Spec C2, Ticket 04 (The full seed data, the Facts file and the Marker values); Spec C4, Ticket 01 (The Knowledge document format, and a wrong document stops the runtime).

**Status:** ready-for-agent

- [ ] "Price change 2026" (`type: terms`, valid from 2026-01-15) says why the price changes, from when (2026-03-01), the old and the new price, and what it means for a typical bill.
- [ ] "Cancellation terms" (`type: terms`, valid from 2026-01-01) gives the minimum term of 12 or 24 months, the notice period of 4 weeks, and how to cancel.
- [ ] Each Subject is used by exactly two documents, one per language. All have `company: kiezstrom`.
- [ ] Prices, terms, notice periods and dates match the Facts file of the mock CRM, in both languages. Only the number format follows the language.
- [ ] A reviewer finds in them why a bill rose in 2026 and when a contract can be cancelled (criterion 4, in part).
- [ ] Each document is one to two pages, with several headings, in plain language. German uses the formal "Sie", and the English document is a faithful version.
- [ ] Each file's name ends in its language. The documents hold no account data, no customer numbers and nothing about solar.
