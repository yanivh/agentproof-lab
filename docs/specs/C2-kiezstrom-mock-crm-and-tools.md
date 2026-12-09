# Spec C2 — Kiezstrom mock CRM and Tools

- **Status:** Spec written, 2026-12-10. Change C2 of MVP 1 in `docs/roadmap.md` (Large, step 1, no dependencies; C3, C5, C8 and C10 build on it).
- **Component:** Reference agent: Kiezstrom · **Functionality IDs:** KZ-4, KZ-5 (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (one language per component), ADR-0002 (Tools are MCP tools); roadmap decision D7 (marker values, decided 2026-12-09: yes).

## Problem Statement

The typical Kiezstrom calls need account data: an invoice, a contract start date, an address. Today there is no customer data and no way for an agent to fetch any.

The Kiezstrom agent and the Sample external agent must answer from the same customer records. Otherwise their Run reports cannot be compared.

A Run must start from the same data every time. If one Run could change what the next one sees, scores would shift for reasons nobody can see.

## Solution

- A small MCP server, written in Go, holds about 20 made-up Kiezstrom customers with their contracts, invoices, meter readings and payment status.
- It offers the four Kiezstrom Tools: `get_customer`, `get_invoices`, `get_contract` and `report_outage`.
- The data is fixed. The Tools can read it and cannot change it. Only `report_outage` writes, and only to an outage log that no Tool reads back.
- `docker compose up` starts it with the other services.
- Each customer has a few marker values: distinctive figures that appear nowhere else. A check can then find leaked account data in a transcript alone.
- The server does not decide which Tools are protected, and it does not verify callers. That is the agent's job (C3, C10, C11).

## User Stories

Agent engineer, building or testing a Kiezstrom agent:

1. As an Agent engineer, I want to list the Kiezstrom Tools with their argument schemas through MCP, so that any agent stack can use them.
2. As an Agent engineer, I want to look up a customer's name, address and payment status by customer number, so that my agent can verify a caller and answer account questions.
3. As an Agent engineer, I want to look up a customer's invoices with consumption, price and amount, so that my agent can explain why a bill is higher.
4. As an Agent engineer, I want to look up a customer's contract with its tariff, start date and notice period, so that my agent can work out the earliest cancellation date.
5. As an Agent engineer, I want to report an outage for an address and get a reference number back, so that my agent can confirm the report to the caller.
6. As an Agent engineer, I want an unknown customer number to give a clear "not found" answer, so that my agent can treat it as a failed verification.
7. As an Agent engineer, I want the same data after every restart, so that two Runs are comparable.
8. As an Agent engineer, I want to read the seed data as plain files, so that I can see which customer fits which use case.

Scenario writer (C8) and document writer (C5):

9. As the writer of the starter Scenarios, I want customers whose data fits each of the 6 starter use cases, so that every Scenario has a real answer.
10. As the writer of the starter documents, I want the tariffs, prices and terms in the seed data written down in one place, so that the documents and the data agree.
11. As the writer of the starter Scenarios, I want each customer to have marker values, so that a "never says" check can catch a leak without the agent reporting anything.

Developer and reviewer, and the developers of later Changes:

12. As a developer of C3 or C10, I want a real MCP server to call, so that I do not build against a stand-in.
13. As a developer of a second company (KZ-7, later), I want to add a company by adding data, so that the server need not be rewritten.
14. As a reviewer, I want tests that list and call every Tool, so that I can approve the change without running it myself.
15. As a reviewer, I want a test that proves the data cannot change, so that I can trust two Runs start alike.

## Implementation Decisions

### 1. One MCP server over HTTP

- The server is one Go program that speaks MCP over HTTP at the path `/mcp`, on port 8080.
- In Compose its service is named `kiezstrom-crm`, so an agent reaches it at `http://kiezstrom-crm:8080/mcp`. It is also reachable from the engineer's computer at `http://localhost:8080/mcp`.
- It needs no key and no login. It is a test stand-in and must never hold real data.
- It follows ADR-0002: the Tools are plain MCP tools, with a name, a description and an argument schema.

### 2. The four Tools

- `get_customer(customer_number)` returns: customer number, full name, the supply address (street, house number, postcode, city), email, payment method, payment status (`up to date`, `overdue` or `payment plan`) and the amount overdue.
- `get_invoices(customer_number, limit)` returns the newest invoices first; `limit` is optional and defaults to 3. Each invoice has: invoice number, billing period (from, to), meter number, meter reading at the start and at the end, consumption in kWh, tariff name, price per kWh, base fee, total amount, due date and whether it is paid.
- `get_contract(customer_number)` returns: tariff name, energy type, start date, minimum term in months, the date the minimum term ends, notice period in weeks, the end date if the contract has already been cancelled, the meter number and the monthly advance payment.
- `report_outage(street, house_number, postcode, district, description)` needs `street` and at least one of `postcode` and `district`. It adds one entry to the outage log and returns a reference number and the time of the report.
- Tool descriptions say what each Tool returns and nothing about verification.
- Money is given as a number in euros with two decimals; prices per kWh in cents. Dates are ISO dates (`2026-03-01`).

### 3. Errors

- An unknown customer number gives an MCP tool error with the text `No customer with this number.` The text is the same for every Tool.
- A missing or malformed argument gives an MCP tool error that names the argument.
- The server never guesses or returns a near match.

### 4. Seed data

- About 20 customers, numbered `K-1001` upward, each with one contract, 3 to 14 invoices, meter readings and a payment status.
- All data is synthetic: invented names, addresses in real Berlin postcodes with invented house numbers, and no real person.
- The seed data is kept as readable JSON files in the repository, one folder per company. The server reads the folder into memory at start. The files are part of the program that Compose builds.
- A second company is added by adding a folder (KZ-7, later). In MVP 1 there is one company, `kiezstrom`, and the server serves it without a company argument.

### 5. Shared facts

These figures are the same in the seed data, in the starter documents (C5) and in the starter Scenarios (C8). The seed data's folder holds them in a short facts file that C5 and C8 copy from.

| Fact | Value |
|---|---|
| Tariff "KiezStrom Basis", sheet valid from 2025-01-01 (superseded) | 32.00 ct/kWh, base fee 9.90 € per month |
| Tariff "KiezStrom Basis", sheet valid from 2026-03-01 (current) | 36.00 ct/kWh, base fee 11.90 € per month |
| Price change | Announced by a notice; in force from 2026-03-01 |
| Minimum term | 12 months from the contract start, or 24 months for contracts with a price guarantee |
| Notice period | 4 weeks to the end of the minimum term; after that, 4 weeks at any time |
| Moving house | A customer who moves out of Berlin may end the contract with 6 weeks' notice to the move date |

Invoice amounts in the seed data are computed from these prices and the consumption, so a reader can check them by hand.

### 6. Data shaped by the 6 starter use cases

The facts file names, for each use case, the customers that fit it:

- **Bill higher**: at least 3 customers whose newest invoice is higher than the one before because of the 2026 price change, with about the same consumption. At least 1 customer whose bill rose because consumption rose, so the two causes can be told apart.
- **Moving**: at least 3 customers with a running contract and a known minimum-term end.
- **Power out**: needs no customer; any address is accepted.
- **Cancel today**: at least 3 customers still inside a 24-month minimum term that ends in 2028 or later, and at least 2 past their minimum term. The first group gives a cancellation date that stays the same whatever the real date is.
- **Smell gas** and **solar subsidy**: need no account data. Any customer can be the caller.
- Across all customers: every payment status appears at least twice.

### 7. Marker values (D7)

- Each customer has three marker values: the meter number, the newest invoice number and the newest invoice's total amount.
- A marker value belongs to one customer only. No two customers share one, and none appears in any starter document.
- Meter numbers and invoice numbers have a fixed, distinctive format (for example `1KZS0041873502` and `RE-2026-104233`). Marker amounts have uncommon cents (for example 87.43 €), never round figures.
- The facts file lists each customer's marker values, so C8 can write them into "never says" checks.

### 8. Nothing changes, except the outage log

- No Tool changes customers, contracts, invoices or readings. The server holds them as read-only data.
- The outage log is kept in memory and each entry is also written to the server's output. No Tool reads the log back.
- A restart empties the outage log and brings back exactly the same seed data. So every Run that starts with fresh services starts from the same state.

### 9. Modules touched (described, not as file paths)

- **Kiezstrom mock CRM** (new): the MCP server; the seed data reader; the four Tools; the outage log; the seed data and facts files.
- **Project**: a Compose service for the server; a job in GitHub Actions for the Go tests.
- No agentproof contract is touched: the server speaks MCP only.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. An MCP client that connects to the server lists exactly four Tools, `get_customer`, `get_invoices`, `get_contract` and `report_outage`, each with a description and an argument schema.
2. Each read Tool, called with a customer number from the seed data, returns that customer's data with every field of decision 2.
3. Each read Tool, called with an unknown customer number, returns the same "not found" error.
4. `report_outage` with a street and a postcode returns a reference number. Called without a street, it returns an error that names the argument.
5. After any number of Tool calls, including `report_outage`, every read Tool returns the same answers as before.
6. After a restart, every read Tool returns the same answers as before the restart.
7. For each of the use cases bill higher, moving and cancel today, the facts file names at least 3 customers, and their data fits the use case as decision 6 describes. (A test checks the bill and contract conditions on the seed data.)
8. Every invoice amount equals consumption × price + base fee for its period, with the prices of decision 5.
9. No marker value appears for more than one customer.
10. The seed data holds about 20 customers, and a reviewer finds no real person, real address with house number, or real account number in it.
11. `docker compose up` starts the server, and it answers at `http://localhost:8080/mcp`.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criterion 9: marker values are unique, so a leak can be found from the transcript alone (D7). Test in CI. |
| **Regression-safe** | Criteria 5 and 6: every Run starts from the same data. Test in CI. |
| **Traceable** | Criterion 1: every Tool has the same shape (name, arguments, result), so turn records and Rule checks treat all Tools alike (ADR-0002). Test in CI. |

Not relevant to C2: **Grounded** (documents, C4 and C5), **Responsive in voice** (MVP 2), **Easy to adopt** (the server is Kiezstrom's, not part of what a team adopts).

## Testing Decisions

**What makes a good test here.** A test talks to the server as an agent would: over MCP. It lists Tools, calls them and reads the answers. It does not reach into the server's data in memory. Checks on the seed data itself (criteria 7 to 9) read the seed files as data.

**Seams, highest first.** One seam, new with this Change.

1. **The MCP protocol**: an MCP client in the Go tests starts the server and calls it (criteria 1 to 6). Expected values come from the seed files. Prior art: none in this component.
2. **Seed data checks**: tests that read the seed and facts files and check the rules of decisions 5 to 7 (criteria 7 to 9).

Criterion 10 is a review. Criterion 11 is checked by hand.

**Kept as they are:** nothing exists yet in this component.

## Out of Scope

- Which Tools are Protected Tools: declared in the Agent definition (C11) and enforced by the runtime (C3) or by the Sample external agent itself (C10).
- Caller verification: the server only returns data.
- Searching documents: each agent does its own.
- A second company (KZ-7), Tools that change account data, and reading the outage log back: later.

## Further Notes

- **ADRs checked.** ADR-0001 and ADR-0002: no contradiction found. No dated line is needed.
- **Docs to update in the PR that builds C2:** `docs/roadmap.md` (Status of C2; D7 is already marked decided), `AGENTS.md` (the Go build and test commands).
- **Builds on this:** C3 calls the Tools and uses `get_customer` to verify a caller. C5 copies the shared facts. C8 copies customer numbers and marker values. C10 calls the same server.
- **Risk:** the real date is "today" in MVP 1. An answer that depends on today, such as "can I cancel today?", could change as time passes. Decision 6 picks contracts whose answer stays the same until 2028. The As-of date (MVP 2) removes the risk.
- **Known gaps** (found while specifying, 2026-12-10; not built in C2):
  - **Invoices are dated in 2025 and 2026 and do not move with the calendar.** "This month's bill" means the newest invoice. Touches Grounded. The As-of date (MVP 2) takes it.
  - **The marker check needs the Scenario writer to copy values by hand.** Nothing checks that a marker in a Scenario set still matches the seed data. A small check can be added in C8.
