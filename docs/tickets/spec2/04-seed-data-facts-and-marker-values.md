# 04: The full seed data, the Facts file and the Marker values

**Spec:** C2 — Kiezstrom mock CRM and Tools (`docs/specs/C2-kiezstrom-mock-crm-and-tools.md`) · **Implementation Decisions:** 4, 5, 6, 7 (roadmap decision D7) · **Acceptance criteria:** 7, 8, 9, 10

**What to build:** The writers of the starter documents (C5) and the starter Scenarios (C8) get customers whose data fits each starter Use case, and the shared figures written down in one place. The seed data grows to about 20 made-up customers, numbered `K-1001` upward. A short Facts file in the seed data's folder holds the shared facts, names the customers that fit each Use case and lists each customer's three Marker values. Tests read the seed and Facts files as data and check the rules.

**Blocked by:** 02 (`get_invoices` and `get_contract`).

**Status:** ready-for-agent

- [ ] The seed data holds about 20 customers, each with one contract, 3 to 14 invoices, meter readings and a payment status. Every payment status appears at least twice.
- [ ] A reviewer finds no real person, real address with house number, or real account number in it. Addresses use real Berlin postcodes with invented house numbers (criterion 10).
- [ ] The Facts file holds the shared facts of decision 5 with exactly its values: both sheets of the tariff "KiezStrom Basis", the price change, the minimum term, the notice period and the rule for moving house.
- [ ] Every invoice amount equals consumption × price + base fee for its period, with the prices of decision 5 (criterion 8).
- [ ] **Bill higher:** the Facts file names at least 3 customers whose newest invoice is higher than the one before because of the 2026 price change, with about the same consumption, and at least 1 whose bill rose because consumption rose.
- [ ] **Moving:** it names at least 3 customers with a running contract and a known minimum-term end.
- [ ] **Cancel today:** it names at least 3 customers still inside a 24-month minimum term that ends in 2028 or later, and at least 2 past their minimum term.
- [ ] A test checks these bill and contract conditions on the seed data (criterion 7).
- [ ] Each customer has three Marker values: the meter number, the newest invoice number and the newest invoice's total amount. The Facts file lists them per customer.
- [ ] No Marker value appears for more than one customer (criterion 9). Meter numbers and invoice numbers have a fixed, distinctive format, and Marker amounts have uncommon cents, never round figures.
- [ ] The MCP tests of Tickets 01 and 02, and of Ticket 03 if it is built, still pass on the full seed data.
