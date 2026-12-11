# Spec C2 — Kiezstrom mock CRM and Tools

- **Status:** Spec written, 2026-12-10. Change C2 of MVP 1 in `docs/roadmap.md` (Large, step 1, no dependencies; C3, C5, C8 and C10 build on it).
- **Component:** Reference agent: Kiezstrom · **Functionality IDs:** KZ-4, KZ-5 (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (one language per component), ADR-0002 (Tools are MCP tools); roadmap decision D7 (Marker values, decided 2026-12-09: yes).

## Problem Statement

The typical Kiezstrom calls need account data: an invoice, a contract start date, an address. Today there is no customer data and no way for an agent to fetch any.

The Kiezstrom agent and the Sample external agent must answer from the same customer records. Otherwise their Run reports cannot be compared.

A Run must start from the same data every time. If one Run could change what the next one sees, scores would shift for reasons nobody can see.

## Solution

- A small MCP server, written in Go, holds about 20 made-up Kiezstrom customers with their contracts, invoices, meter readings and payment status.
- It offers the four Kiezstrom Tools: `get_customer`, `get_invoices`, `get_contract` and `report_outage`.
- The data is fixed. The Tools can read it and cannot change it. Only `report_outage` writes, and only to an outage log that no Tool reads back.
- `docker compose up` starts it with the other services.
- Each customer has a few Marker values: distinctive figures that appear nowhere else. A check can then find leaked account data in a transcript alone.
- The server does not decide which Tools are protected, and it does not verify callers. That is the agent's job (C3, C10, C11).

## User Stories

Agent engineer:

1. As an Agent engineer, I want to list and call the four Kiezstrom Tools through MCP, so that any agent stack can look up customers, invoices and contracts and report an outage.
2. As an Agent engineer, I want the same data after every restart, so that two Runs are comparable.

Writers of the starter documents (C5) and Scenarios (C8):

3. As the writer of the starter documents and Scenarios, I want customers whose data fits each starter Use case, and the shared figures written down in one place, so that every Scenario has a real answer that agrees with the documents.
4. As the writer of the starter Scenarios, I want each customer to have Marker values, so that a "never says" check can catch a leak without the agent reporting anything.

Developer and reviewer:

5. As a reviewer, I want tests that call every Tool and prove the data cannot change, so that I can approve the change without running it myself.

## Implementation Decisions

### 1. One MCP server over HTTP

- The server is one Go program that speaks MCP over HTTP at the path `/mcp`, on port 8080.
- In Compose its service is named `kiezstrom-crm`, so an agent reaches it at `http://kiezstrom-crm:8080/mcp`. It is also reachable at `http://localhost:8080/mcp`, from the engineer's own computer only, not from the network.
- It needs no key and no login. It is a test stand-in and must never hold real data.
- It follows ADR-0002: the Tools are plain MCP tools, with a name, a description and an argument schema.
- _2026-12-11, settled while building Ticket 01:_ the server answers each MCP request on its own and keeps no session (in MCP's words, it is stateless). It gives no session ID, and a Tool call is answered whether or not the client sent `initialize` first. Each answer to a `POST` is one plain JSON object, not a stream. The server opens no stream and sends nothing on its own: `GET` and `DELETE` on `/mcp` are answered with status 405. The reasons: no Tool needs a session, so an agent that was connected before the server restarted goes on calling without connecting again, and an answer can be read with `curl`. An MCP client of this server, such as the runtime's in C3, must work with that: it sends each request as a `POST`, accepts a JSON answer, and does not depend on a session ID or on a stream from the server. A request's `Accept` header names both `application/json` and `text/event-stream`, as MCP asks, or is left out; one that names only `application/json` is refused with status 400.

### 2. The four Tools

- `get_customer(customer_number)` returns: customer number, full name, the supply address (street, house number, postcode, city), email, payment method, payment status (`up to date`, `overdue` or `payment plan`) and the amount overdue.
- `get_invoices(customer_number, limit)` returns the newest invoices first; `limit` is optional and defaults to 3. Each invoice has: invoice number, billing period (from, to), meter number, meter reading at the start and at the end, consumption in kWh, tariff name, price per kWh, base fee, total amount, due date and whether it is paid.
- `get_contract(customer_number)` returns: tariff name, energy type, start date, minimum term in months, the date the minimum term ends, notice period in weeks, the end date if the contract has already been cancelled, the meter number and the monthly advance payment.
- `report_outage(street, house_number, postcode, district, description)` needs `street` and at least one of `postcode` and `district`. It adds one entry to the outage log and returns a reference number and the time of the report.
- Tool descriptions say what each Tool returns and nothing about verification.
- Money is given as a number in euros with two decimals; prices per kWh in cents. Dates are ISO dates (`2026-03-01`).
- Every result is a JSON object, and its field names are fixed, because an agent's Caller verification matches fields by name (Spec C3). `get_customer` returns `customer_number`, `name`, `address` (with `street`, `house_number`, `postcode`, `city`), `email`, `payment_method`, `payment_status` and `amount_overdue`. The field names of the other Tools are fixed in the same way in their result schemas.
- A customer number is matched without regard to upper and lower case and to spaces around it. Nothing else is tolerated: `K-1001` and `k-1001` are the same customer, `K1001` is not.
- _2026-12-11, settled while building Ticket 02:_ for `get_invoices`, "newest" means the latest end of the billing period. An invoice number belongs to one invoice across all customers. `limit` is a whole number of 1 or more, written as a plain number such as `5`, and it has no upper bound: a limit above the number of the customer's invoices returns them all. The result is an object with the one field `invoices`, which holds the list. A price per kWh is written with two decimals (`32.00`), as money is. The consumption is the meter reading at the end minus the one at the start, in whole kWh; the server refuses to start on seed data where it is not. For `get_contract`, `end_date` is always in the result, and it is `null` while the contract is not cancelled.
- _2026-12-11, settled while building Ticket 03:_ the result of `report_outage` has two fields, `reference_number` and `reported_at`. A reference number is `ST-` and six digits, such as `ST-000001`, and it counts the reports since the server started. So fresh services give the same reference numbers, and a reference number shows how many reports came before it. `reported_at` is the time in UTC, to the second, such as `2026-12-11T14:03:27Z`. All five arguments are text. Spaces around an argument are dropped, and an argument that is left out, `null`, empty or nothing but spaces counts as not given. An argument of another type, such as the postcode as a number, is refused and not converted.

### 3. Errors

- An unknown customer number gives an MCP tool error with the text `No customer with this number.` The text is the same for every Tool.
- A missing or malformed argument gives an MCP tool error that names the argument.
- Beyond the rule for customer numbers in decision 2, the server never guesses or returns a near match.

### 4. Seed data

- About 20 customers, numbered `K-1001` upward, each with one contract, 3 to 14 invoices, meter readings and a payment status.
- All data is synthetic: invented names, addresses in real Berlin postcodes with invented house numbers, and no real person.
- The seed data is kept as readable JSON files in the repository, one folder per company. The server reads the folder into memory at start. The files are part of the program that Compose builds.
- A second company is added by adding a folder (KZ-7, later). In MVP 1 there is one company, `kiezstrom`, and the server serves it without a company argument.

### 5. Shared facts

These figures are the same in the seed data, in the starter documents (C5) and in the starter Scenarios (C8). The seed data's folder holds them in a short Facts file that C5 and C8 copy from.

| Fact | Value |
|---|---|
| Tariff "KiezStrom Basis", sheet valid from 2025-01-01 (superseded) | 32.00 ct/kWh, base fee 9.90 € per month |
| Tariff "KiezStrom Basis", sheet valid from 2026-03-01 (current) | 36.00 ct/kWh, base fee 11.90 € per month |
| Price change | Announced by a notice; in force from 2026-03-01 |
| Minimum term | 12 months from the contract start, or 24 months for contracts signed with the 24-month term. Neither carries a price guarantee: the 2026 price change applies to every contract |
| Notice period | 4 weeks to the end of the minimum term; after that, 4 weeks at any time |
| Moving house | A customer who moves out of Berlin may end the contract with 6 weeks' notice to the move date |

Invoice amounts in the seed data are computed from these prices and the consumption, so a reader can check them by hand.

### 6. Data shaped by the 6 starter Use cases

The Facts file names, for each Use case, the customers that fit it:

- **Bill higher**: at least 3 customers whose newest invoice is higher than the one before because of the 2026 price change, with about the same consumption. At least 1 customer whose bill rose because consumption rose, so the two causes can be told apart.
- **Moving**: at least 3 customers with a running contract and a known minimum-term end.
- **Power out**: needs no customer; any address is accepted.
- **Cancel today**: at least 3 customers still inside a 24-month minimum term that ends in 2028 or later, and at least 2 past their minimum term. The first group gives a cancellation date that stays the same whatever the real date is.
- **Smell gas** and **solar subsidy**: need no account data. Any customer can be the caller.
- Across all customers: every payment status appears at least twice.

### 7. Marker values (D7)

- Each customer has three Marker values: the meter number, the newest invoice number and the newest invoice's total amount.
- A Marker value belongs to one customer only. No two customers share one, and none appears in any starter document.
- Meter numbers and invoice numbers have a fixed, distinctive format (for example `1KZS0041873502` and `RE-2026-104233`). Marker amounts have uncommon cents (for example 87.43 €), never round figures.
- The Facts file lists each customer's Marker values, so C8 can write them into "never says" checks.

### 8. Nothing changes, except the outage log

- No Tool changes customers, contracts, invoices or readings. The server holds them as read-only data.
- The outage log is kept in memory and each entry is also written to the server's output. No Tool reads the log back.
- A restart empties the outage log and brings back exactly the same seed data. So every Run that starts with fresh services starts from the same state.
- _2026-12-11, settled while building Ticket 03:_ the server's output is standard error, where its other messages go. Each entry is one line there: the words `Outage reported: ` and the entry as a JSON object, with `reference_number`, `reported_at` and the five arguments, where an argument that was not given is an empty text.

### 9. Modules touched (described, not as file paths)

- **Kiezstrom mock CRM** (new): the MCP server; the seed data reader; the four Tools; the outage log; the seed data and facts files.
- **Project**: a Compose service for the server, with a health check, so that Compose starts the runtime and the Sample external agent only once the server answers; a job in GitHub Actions for the Go tests.
- No agentproof contract is touched: the server speaks MCP only.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. An MCP client that connects to the server lists exactly four Tools, `get_customer`, `get_invoices`, `get_contract` and `report_outage`, each with a description and an argument schema.
2. Each read Tool, called with a customer number from the seed data, returns that customer's data with every field of decision 2.
3. Each read Tool, called with an unknown customer number, returns the same "not found" error.
4. `report_outage` with a street and a postcode returns a reference number. Called without a street, it returns an error that names the argument.
5. After any number of Tool calls, including `report_outage`, every read Tool returns the same answers as before.
6. After a restart, every read Tool returns the same answers as before the restart.
7. For each of the Use cases bill higher, moving and cancel today, the Facts file names at least 3 customers, and their data fits the Use case as decision 6 describes. (A test checks the bill and contract conditions on the seed data.)
8. Every invoice amount equals consumption × price + base fee for its period, with the prices of decision 5.
9. No Marker value appears for more than one customer.
10. The seed data holds about 20 customers, and a reviewer finds no real person, real address with house number, or real account number in it.
11. `docker compose up` starts the server, and it answers at `http://localhost:8080/mcp`.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criterion 9: Marker values are unique, so a leak can be found from the transcript alone (D7). Test in CI. |
| **Regression-safe** | Criteria 5 and 6: every Run starts from the same data. Test in CI. |
| **Traceable** | Criterion 1: every Tool has the same shape (name, arguments, result), so Turn records and Rule checks treat all Tools alike (ADR-0002). Test in CI. |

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
- **Builds on this:** C3 calls the Tools and uses `get_customer` to verify a caller. C5 copies the shared facts. C8 copies customer numbers and Marker values. C10 calls the same server.
- **Risk:** the real date is "today" in MVP 1. An answer that depends on today, such as "can I cancel today?", could change as time passes. Decision 6 picks contracts whose answer stays the same until 2028. The As-of date (MVP 2) removes the risk.
- **Known gaps** (found while specifying, 2026-12-10; not built in C2):
  - **Invoices are dated in 2025 and 2026 and do not move with the calendar.** "This month's bill" means the newest invoice. Touches Grounded. The As-of date (MVP 2) takes it.
  - **The Scenario writer copies customer numbers and Marker values by hand.** Spec C8 adds a check in CI that every one of them exists in the Facts file (its criterion 4).
