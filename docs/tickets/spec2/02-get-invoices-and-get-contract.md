# 02: `get_invoices` and `get_contract`

**Spec:** C2 — Kiezstrom mock CRM and Tools (`docs/specs/C2-kiezstrom-mock-crm-and-tools.md`) · **Implementation Decisions:** 2 (`get_invoices`, `get_contract`, units and dates), 3 · **Acceptance criteria:** 2 and 3 (for both Tools)

**What to build:** An agent can fetch a customer's invoices and contract through MCP. `get_invoices` returns the newest invoices first, and `get_contract` returns the tariff, the dates and the terms. The field names of both results are fixed in their result schemas.

**Blocked by:** 01 (The mock CRM answers `get_customer` over MCP).

**Status:** ready-for-agent

- [ ] `get_invoices(customer_number, limit)` returns the newest invoices first. `limit` is optional and defaults to 3.
- [ ] Each invoice has: invoice number, billing period (from, to), meter number, meter reading at the start and at the end, consumption in kWh, tariff name, price per kWh, base fee, total amount, due date and whether it is paid.
- [ ] `get_contract(customer_number)` returns: tariff name, energy type, start date, minimum term in months, the date the minimum term ends, notice period in weeks, the end date if the contract has already been cancelled, the meter number and the monthly advance payment.
- [ ] Money is a number in euros with two decimals; prices per kWh are in cents; dates are ISO dates such as `2026-03-01`.
- [ ] Every result is a JSON object whose field names are fixed in the Tool's result schema.
- [ ] Both Tools follow the customer number rule of `get_customer`, and give the same `No customer with this number.` error for an unknown number.
- [ ] A missing or malformed argument gives an MCP tool error that names the argument.
- [ ] Both descriptions say what the Tool returns and nothing about verification.
- [ ] The Go tests call both Tools over MCP and compare the answers with the seed files.
