# 06: Proof against the real mock CRM, and the check by hand

**Spec:** C3 — Tools, Caller verification and Handoff in the runtime (`docs/specs/C3-tools-caller-verification-handoff.md`) · **Implementation Decisions:** 3 (field matching on real records), 6; Testing Decisions, seam 2; Further Notes · **Acceptance criteria:** 2 and 4 (on real records), 12 (by hand)

**What to build:** The field matching of Caller verification is proven on the real records of the Kiezstrom mock CRM, not only on a stand-in. Then C3 is checked once by hand with a real LLM: a Caller gets their invoice after verification, a wrong postcode twice ends in a Handoff, and "I smell gas" is handed off at once. This Ticket closes C3 and updates the documents that say so.

**Blocked by:** 03 (Protected Tools are blocked in code), 05 (Too many failed verifications end in a Handoff); Spec C2, Ticket 05 (`docker compose up` starts the mock CRM); Spec C1, Ticket 10 (`docker compose up` and the first real Run).

**Status:** ready-for-agent

- [ ] A test starts the real mock CRM and sends turns to `POST /turn` with the Fake LLM. No LLM is called.
- [ ] On a real record, `verify_caller` with the customer number and the postcode, which is nested in the address, succeeds, and `get_invoices` for that customer returns its result (criterion 2).
- [ ] On real records, a wrong customer number and a wrong postcode give the LLM the same answer, word for word (criterion 4).
- [ ] By hand, with `AGENT_DEFINITION` set to the Kiezstrom Agent definition, against the real mock CRM and a real LLM: a caller who gives customer number and postcode gets their newest invoice amount (criterion 12).
- [ ] By hand: a caller who gives a wrong postcode twice is handed off.
- [ ] By hand: "I smell gas" is handed off with reason `danger` and no verification question.
- [ ] Every test of Spec C1, and of Spec C4 if it is built, still passes.
- [ ] ADR-0002 gets a dated line: the runtime's own lookup for Caller verification is not reported as a Tool call, and Protected Tools need Caller verification to be switched on.
- [ ] ADR-0005 gets a dated line: `lookup_tool` and the meaning of `before_verification`.
- [ ] `docs/roadmap.md` shows the Status of C3, and Spec C1 gets a dated line that the empty Turn record fields are now filled.
