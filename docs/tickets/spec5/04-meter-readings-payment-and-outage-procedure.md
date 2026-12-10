# 04: Meter readings, payment and the outage procedure

**Spec:** C5 — Kiezstrom starter documents (`docs/specs/C5-kiezstrom-starter-documents.md`) · **Implementation Decisions:** 1 (documents 5, 6 and 8), 2, 5 · **Acceptance criteria:** 4 (what to do when the power is out), 5 (for these documents)

**What to build:** A Caller can be told how to send a meter reading, how payment works and what to do when the power is out. Three documents, each written once in German and once in English: the FAQs "Meter readings" and "Payment", and the "Outage procedure". Six files.

**Blocked by:** Spec C2, Ticket 04 (The full seed data, the Facts file and the Marker values); Spec C4, Ticket 01 (The Knowledge document format, and a wrong document stops the runtime).

**Status:** ready-for-agent

- [ ] "Meter readings" (`type: faq`) says when and how to send a reading, and what happens with an estimated reading.
- [ ] "Payment" (`type: faq`) covers the payment methods, the monthly advance payment and the due dates.
- [ ] "Outage procedure" (`type: procedure`) says what to check first, how to report an outage, and what to do in danger: leave the building, call the emergency number.
- [ ] All are valid from 2026-01-01 with `company: kiezstrom`. Each Subject is used by exactly two documents, one per language.
- [ ] A reviewer finds in them what to do when the power is out (criterion 4, in part).
- [ ] Every figure that the Facts file of the mock CRM also holds matches it, in both languages.
- [ ] Each document is one to two pages, with several headings, in plain language. German uses the formal "Sie", and the English document is a faithful version.
- [ ] Each file's name ends in its language. The documents hold no account data, no customer numbers, no hardship, bereavement or complaint procedure, and nothing about solar.
