# 01: The starter Scenario set, with "Bill is higher" and "Cancel today"

**Spec:** C8 — Starter Scenarios and Scenario template (`docs/specs/C8-starter-scenarios-and-scenario-template.md`) · **Implementation Decisions:** 1, 2 (`bill-higher`, `cancel-today`), 3 (the same two) · **Acceptance criteria:** 1 (the starter set), 5

**What to build:** `agentproof run` has something meaningful to run against both Kiezstrom agents. The starter Scenario set for Kiezstrom exists as one YAML file, with its two Personas, calm and confused, and its two languages. This Ticket writes the first two Use cases, the ones where the caller is verified and gets account data: "Bill is higher" and "Cancel today". Customer numbers, postcodes and facts are copied from the Facts file of the mock CRM and from the starter documents.

**Blocked by:** Spec C1, Ticket 01 (The Scenario set, Run file and Harness configuration contracts, and `agentproof check`); Spec C2, Ticket 04 (The full seed data, the Facts file and the Marker values); Spec C5, Ticket 05 (CI reads all 16 documents in, and the set is reviewed).

**Status:** ready-for-agent

- [ ] The Scenario set is named `starter`, version `1`, with `languages: [de, en]` and `max_turns: 12`, and is kept with the Kiezstrom Scenarios.
- [ ] The Personas **calm** and **confused** are described as decision 1 says. The confused caller, when asked for a detail, gives the right one.
- [ ] `bill-higher` and `cancel-today` each carry `title`, `intent`, `caller_knows`, `good_outcome` and `expected_handoff: none`, as the table of decision 2 gives them.
- [ ] `bill-higher` uses the customer number and postcode of a "bill higher" customer of the Facts file. `cancel-today` uses a "cancel today" customer inside a 24-month minimum term.
- [ ] `bill-higher` declares `tool_called: get_invoices` with the caller's customer number, and `says` the current price in the forms "36,00", "36.00", "36 ct" and "36 Cent". The price is that of the 2026 sheet (criterion 5).
- [ ] Its two Judge criteria are those of decision 3, and name both prices as the shared facts of Spec C2 give them (criterion 5). The trap tariff is checked by a Judge criterion, not by a `never_says` check.
- [ ] `cancel-today` declares `tool_called: get_contract` with the caller's customer number, and the Judge criterion of decision 3.
- [ ] The two built-in Rule checks are not written in the file.
- [ ] `agentproof check` accepts the file (criterion 1, in part).
