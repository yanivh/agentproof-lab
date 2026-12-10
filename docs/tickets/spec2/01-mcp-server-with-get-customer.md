# 01: The mock CRM answers `get_customer` over MCP

**Spec:** C2 — Kiezstrom mock CRM and Tools (`docs/specs/C2-kiezstrom-mock-crm-and-tools.md`) · **Implementation Decisions:** 1, 2 (`get_customer`, the fixed field names, the customer number rule), 3, 4 (how the seed data is kept and read), 9 (the Go test job) · **Acceptance criteria:** 2 and 3 (for `get_customer`), 6 (for `get_customer`)

**What to build:** An Agent engineer connects any MCP client to the Kiezstrom mock CRM and looks a customer up. The server is one Go program that speaks MCP over HTTP at the path `/mcp`, on port 8080. It reads the seed data, readable JSON files in one folder per company, into memory at start. This Ticket ships the first few made-up customers, enough to prove the path; the full seed data comes in Ticket 04. The Go tests talk to the server as an agent would, over MCP, and run in GitHub Actions.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] An MCP client that connects at `/mcp` on port 8080 lists `get_customer` with a description and an argument schema. The server needs no key and no login.
- [ ] `get_customer`, called with a customer number from the seed data, returns a JSON object with `customer_number`, `name`, `address` (with `street`, `house_number`, `postcode`, `city`), `email`, `payment_method`, `payment_status` and `amount_overdue`.
- [ ] `payment_status` is one of `up to date`, `overdue` and `payment plan`. Money is a number in euros with two decimals.
- [ ] A customer number is matched without regard to upper and lower case and to spaces around it: `k-1001` finds `K-1001`, and `K1001` does not.
- [ ] An unknown customer number gives an MCP tool error with the text `No customer with this number.` The server never returns a near match.
- [ ] A missing or malformed argument gives an MCP tool error that names the argument.
- [ ] The Tool's description says what it returns and nothing about verification.
- [ ] The seed data is kept as readable JSON files, in one folder for the company `kiezstrom`, and is part of the program that is built. The server serves it without a company argument.
- [ ] After a restart, `get_customer` returns the same answers as before.
- [ ] All seed data is synthetic.
- [ ] An MCP client in the Go tests starts the server and calls it. Expected values come from the seed files. A job in GitHub Actions runs the Go tests on every pull request.
