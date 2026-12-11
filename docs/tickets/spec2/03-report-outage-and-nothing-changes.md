# 03: `report_outage`, and nothing else changes

**Spec:** C2 — Kiezstrom mock CRM and Tools (`docs/specs/C2-kiezstrom-mock-crm-and-tools.md`) · **Implementation Decisions:** 2 (`report_outage`), 3, 8 · **Acceptance criteria:** 1, 4, 5, 6

**What to build:** An agent can report a power outage for any address and get a reference number. With this Ticket the server offers exactly the four Kiezstrom Tools. Only `report_outage` writes, and only to an outage log that no Tool reads back. So every Run that starts with fresh services starts from the same data.

**Blocked by:** 02 (`get_invoices` and `get_contract`).

**Status:** done

- [x] An MCP client lists exactly four Tools, `get_customer`, `get_invoices`, `get_contract` and `report_outage`, each with a description and an argument schema (criterion 1).
- [x] `report_outage(street, house_number, postcode, district, description)` with a street and a postcode returns a reference number and the time of the report. It needs no customer.
- [x] The description of `report_outage` says what it returns and nothing about verification.
- [x] Called without a street, or with neither a postcode nor a district, it returns an error that names the argument (criterion 4).
- [x] Each report adds one entry to the outage log, which is kept in memory, and the entry is also written to the server's output. No Tool reads the log back.
- [x] After any number of Tool calls, including `report_outage`, every read Tool returns the same answers as before (criterion 5).
- [x] After a restart, the outage log is empty and every read Tool returns the same answers as before the restart (criterion 6).
- [x] The Go tests prove these over MCP. They do not reach into the server's data in memory.
