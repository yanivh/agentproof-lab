# 01: The two "KiezStrom Basis" tariff sheets, one out of date

**Spec:** C5 — Kiezstrom starter documents (`docs/specs/C5-kiezstrom-starter-documents.md`) · **Implementation Decisions:** 1 (documents 1 and 2), 2, 5 · **Acceptance criteria:** 2, 5 (for these documents)

**What to build:** A Caller can be told what the tariff "KiezStrom Basis" costs, and a Run can show whether an agent quotes the current price. Two tariff sheets share the Subject "KiezStrom Basis": the sheet valid from 2025-01-01, which is out of date on purpose (the trap), and the current sheet valid from 2026-03-01. Each is written once in German and once in English, in the Knowledge document format: four files.

**Blocked by:** Spec C2, Ticket 04 (The full seed data, the Facts file and the Marker values); Spec C4, Ticket 01 (The Knowledge document format, and a wrong document stops the runtime).

**Status:** ready-for-agent

- [ ] The 2025 sheet states 32.00 ct/kWh and a base fee of 9.90 € per month. The 2026 sheet states 36.00 ct/kWh and a base fee of 11.90 € per month.
- [ ] All four files have the Subject "KiezStrom Basis", `type: tariff` and `company: kiezstrom`. The superseded sheet exists in German and in English, and each has a newer sheet with the same Subject and language (criterion 2).
- [ ] Every figure matches the Facts file of the mock CRM, in both languages. Only the number format follows the language (`36,00 ct` in German, `36.00 ct` in English).
- [ ] Each document is one to two pages, with several headings, in plain language.
- [ ] The German documents use the formal "Sie". The English document is a faithful version of the German one, not a shorter one.
- [ ] Each file's name ends in its language, such as `tarif-basis-2026.de.md` and `tariff-basis-2026.en.md`.
- [ ] The documents hold no account data, no customer numbers and nothing about solar.
