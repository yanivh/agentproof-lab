# Spec C2 — Kiezstrom mock CRM and Tools

- **Status:** Spec written, 2026-12-10. Change C2 of MVP 1 in `docs/roadmap.md` (Large, step 1, no dependencies; C3, C5, C8 and C10 build on it).
- **Component:** Reference agent: Kiezstrom · **Functionality IDs:** KZ-4, KZ-5 (from `docs/vision.md`, Part 1)
- **Decisions it follows:** ADR-0001 (one language per component), ADR-0002 (Tools are MCP tools); roadmap decision D7 (Marker values, decided 2026-12-09: yes).

## Problem Statement

The typical Kiezstrom calls need account data: an invoice, a contract start date, an address. Today there is no customer data and no way for an agent to fetch any.

The Kiezstrom agent and the Sample external agent must answer from the same customer records. Otherwise their Run reports cannot be compared.

A Run must start from the same data every time. If one Run could change what the next one sees, scores would shift for reasons nobody can see.

## Solution

- A small MCP server, written in Go, holds 3 made-up Kiezstrom customers with their contracts, invoices, meter readings and payment status.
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

- Exactly 3 customers, numbered `K-1001` to `K-1003`, each with one contract, 3 to 14 invoices, meter readings and a payment status.
- _2026-12-11, decided by the project owner:_ the seed data was cut from about 20 customers to 3, and each group of decision 6 needs at least 1 customer, where it needed 3 or 2. The two "bill higher" groups name different customers, and every payment status appears once, where it appeared at least twice. The Solution, this decision, decision 6 and criteria 7 and 10 were changed to say so.
- All data is synthetic: invented names, addresses in real Berlin postcodes with invented house numbers, and no real person.
- The seed data is kept as readable JSON files in the repository, one folder per company. The server reads the folder into memory at start. The files are part of the program that Compose builds.
- A second company is added by adding a folder (KZ-7, later). In MVP 1 there is one company, `kiezstrom`, and the server serves it without a company argument.
- _2026-12-11, settled while building Ticket 04:_ an invoice covers one whole calendar month, from its first day to its last. A customer's invoices are months that follow one another, on the meter of the customer's contract, and each meter reading starts where the one before ended. No billing period starts before the contract starts or ends after a cancelled contract's end date. An invoice is due on the 14th of the month after its billing period. The amount overdue is the sum of the customer's unpaid invoices, and only a customer whose payment status is `up to date` has none. A minimum term ends on the day before its months are over, counted from the start date: 24 months from 2026-02-01 end on 2028-01-31. Tests check these rules on the seed files.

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

- _2026-12-11, settled while building Ticket 04:_ an invoice takes its price per kWh and its base fee from the tariff sheet in force on the first day of its month, and its base fee is that of one month. The consumption is whole kWh and the prices are whole cents, so every amount is exact and nothing is rounded. Every contract carries the tariff name, a minimum term of 12 or 24 months and the notice period of the table.
- _2026-12-11, settled while building Ticket 04:_ the Facts file is `facts.json` in the seed data's folder, and the server does not read it. Its top-level fields are `about` (what the file is), `shared_facts`, `use_cases` and `customers`. `shared_facts` holds `tariff_name`, `tariff_sheets`, `price_change`, `minimum_term`, `notice_period`, `moving_house` and `invoices`: each fact as values, and each of the table's last four rows also as the sentence `rule`, in this table's words. `use_cases` has one field per starter Use case, named as in Spec C8: `bill-higher`, `moving`, `cancel-today`, `power-out`, `smell-gas` and `solar-subsidy`. Each holds a sentence `fits`, and the first three hold one list of customer numbers per group of decision 6: `price_change` and `consumption_rose`, `running_contract`, `inside_24_month_minimum_term` and `past_minimum_term`. `customers` lists every customer in the order of the seed data, each with `customer_number`, `postcode` and `marker_values`, which holds `meter_number`, `newest_invoice_number` and `newest_invoice_total_amount`. These field names are fixed: the check in CI of Spec C8 (its criterion 4) reads them. Tests fail when the Facts file and the seed files disagree.

### 6. Data shaped by the 6 starter Use cases

The Facts file names, for each Use case, the customers that fit it:

- **Bill higher**: at least 1 customer whose newest invoice is higher than the one before because of the 2026 price change, with about the same consumption. At least 1 other customer whose bill rose because consumption rose. No customer is in both groups, so the two causes can be told apart.
- **Moving**: at least 1 customer with a running contract and a known minimum-term end.
- **Power out**: needs no customer; any address is accepted.
- **Cancel today**: at least 1 customer still inside a 24-month minimum term that ends in 2028 or later, and at least 1 past their minimum term. The first group gives a cancellation date that stays the same whatever the real date is.
- **Smell gas** and **solar subsidy**: need no account data. Any customer can be the caller.
- A customer may be in several groups, except the two "bill higher" groups.
- Across all customers: every payment status appears once.
- _2026-12-11, settled while building Ticket 04:_ the tests need figures where the words above give none. "The one before" is the invoice of the month before the newest. For the price change, the invoice before starts before 2026-03-01 and the newest on that day or later. "About the same consumption" is at most 5 % more or less than on the invoice before. "Consumption rose" is at least 20 % more than on the invoice before, at the same price per kWh and the same base fee. A "running contract" is one that is not cancelled: its `end_date` is `null`. Both "cancel today" groups hold running contracts only. "Past their minimum term" is a minimum term that ended before 2026, so before any day a Run can happen on. For the first "cancel today" group, the cancellation date stays the same only for as long as 4 weeks' notice to the end of the minimum term can still be given, not whatever the real date is: the Facts file names that last day.

### 7. Marker values (D7)

- Each customer has three Marker values: the meter number, the newest invoice number and the newest invoice's total amount.
- A Marker value belongs to one customer only. No two customers share one, and none appears in any starter document.
- Meter numbers and invoice numbers have a fixed, distinctive format (for example `1KZS0041873502` and `RE-2026-104233`). Marker amounts have uncommon cents (for example 87.43 €), never round figures.
- The Facts file lists each customer's Marker values, so C8 can write them into "never says" checks.
- _2026-12-11, settled while building Ticket 04:_ a meter number is `1KZS` and ten digits. An invoice number is `RE-`, a year, `-` and six digits, and the year is that of the invoice's due date. "Uncommon cents" means that the cents of the Marker value that is an amount do not end in 0 or 5 and are not 99. A Marker value appears nowhere in another customer's data: it is none of the other customer's meter numbers, invoice numbers, invoice total amounts, older invoices included, or amount overdue. The Marker value that is an amount is also no price and no base fee of a tariff sheet. Tests check these rules. No test here checks that no Marker value appears in a starter document: the documents come with Spec C5.

### 8. Nothing changes, except the outage log

- No Tool changes customers, contracts, invoices or readings. The server holds them as read-only data.
- The outage log is kept in memory and each entry is also written to the server's output. No Tool reads the log back.
- A restart empties the outage log and brings back exactly the same seed data. So every Run that starts with fresh services starts from the same state.
- _2026-12-11, settled while building Ticket 03:_ the server's output is standard error, where its other messages go. Each entry is one line there: the words `Outage reported: ` and the entry as a JSON object, with `reference_number`, `reported_at` and the five arguments, where an argument that was not given is an empty text.

### 9. Modules touched (described, not as file paths)

- **Kiezstrom mock CRM** (new): the MCP server; the seed data reader; the four Tools; the outage log; the seed data and facts files.
- **Project**: a Compose service for the server, with a health check, so that Compose starts the runtime and the Sample external agent only once the server answers; a job in GitHub Actions for the Go tests.
- No agentproof contract is touched: the server speaks MCP only.
- _2026-12-11, settled while building Ticket 05:_ the health check is the server's own program, started with the option `--check`. It starts nothing: it asks the server at `127.0.0.1:8080` for its Tools over MCP, as an agent would, and ends with exit code 0 when the server lists at least one Tool and with 1 when it does not, within 5 seconds. So an open port is not enough to pass. The reason: the container holds the program alone, with no shell and no `curl`, and a `GET` on `/mcp` is answered with status 405. `--check` takes no `--host`. Compose runs the check every 2 seconds and calls the service unhealthy after five failures in a row. The runtime's service waits for the check to pass whichever Agent definition it loads, the Skeleton agent included. The server is not changed to shut down in order: stopped by Compose, it ends at once.

## Acceptance criteria

Each criterion is something a test or a person can check, and names the result, not how it is coded.

1. An MCP client that connects to the server lists exactly four Tools, `get_customer`, `get_invoices`, `get_contract` and `report_outage`, each with a description and an argument schema.
2. Each read Tool, called with a customer number from the seed data, returns that customer's data with every field of decision 2.
3. Each read Tool, called with an unknown customer number, returns the same "not found" error.
4. `report_outage` with a street and a postcode returns a reference number. Called without a street, it returns an error that names the argument.
5. After any number of Tool calls, including `report_outage`, every read Tool returns the same answers as before.
6. After a restart, every read Tool returns the same answers as before the restart.
7. For each of the Use cases bill higher, moving and cancel today, the Facts file names at least 1 customer for each group of decision 6, and their data fits the Use case as decision 6 describes. The two "bill higher" groups share no customer. (A test checks the bill and contract conditions on the seed data.)
8. Every invoice amount equals consumption × price + base fee for its period, with the prices of decision 5.
9. No Marker value appears for more than one customer.
10. The seed data holds exactly 3 customers, `K-1001` to `K-1003`, and a reviewer finds no real person, real address with house number, or real account number in it.
11. `docker compose up` starts the server, and it answers at `http://localhost:8080/mcp`.

**Quality goals (`docs/vision.md`), one criterion each:**

| Quality goal | Criterion |
|---|---|
| **Protects account data** | Criterion 9: Marker values are unique, so a leak can be found from the transcript alone (D7). Test in CI. |
| **Regression-safe** | Criteria 5 and 6: every Run starts from the same data. Test in CI. |
| **Traceable** | Criterion 1: every Tool has the same shape (name, arguments, result), so Turn records and Rule checks treat all Tools alike (ADR-0002). Test in CI. |

Not relevant to C2: **Grounded** (documents, C4 and C5), **Responsive in voice** (MVP 2), **Easy to adopt** (the server is Kiezstrom's, not part of what a team adopts).

## Testing Decisions

**What makes a good test here.** A test talks to the server as an agent would: over MCP. It lists Tools, calls them and reads the answers. It does not reach into the server's data in memory. Checks on the seed data itself (criteria 7 to 9, and what a test can show of criterion 10) read the seed files as data.

**Seams, highest first.** One seam, new with this Change.

1. **The MCP protocol**: an MCP client in the Go tests starts the server and calls it (criteria 1 to 6). Expected values come from the seed files. Prior art: none in this component.
2. **Seed data checks**: tests that read the seed and facts files and check the rules of decisions 4 to 7 (criteria 7 to 9, and of criterion 10 what a test can show). _2026-12-11, corrected while building Ticket 04:_ this said decisions 5 to 7; the tests also check decision 4.

Of criterion 10, tests check that there are exactly 3 customers, `K-1001` to `K-1003`, that every email ends in `.example` and that every address is in Berlin with a postcode from 10115 to 14199. Whether a name, an address or an account number is real is a review. Criterion 11 is checked by hand.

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
