# Start the Kiezstrom mock CRM

**You need this when** you want the Kiezstrom Tools on your own computer: to call them by hand, or to point an agent of your own at them. It is also how the check by hand of Spec C2 is made, criterion 11. The project's own CI starts no container, so only a person can make this check.

**You end with** the Kiezstrom mock CRM running in Docker Compose, marked `healthy`, and answering over MCP at `http://localhost:8080/mcp`, from your own computer only.

The mock CRM calls no LLM and needs no API key, so this costs nothing. Its data is synthetic: 3 made-up customers, `K-1001` to `K-1003`.

## Before you start

- Docker with Compose is installed and running: `docker compose version` prints a version.
- Nothing else uses port 8080 on your computer. `lsof -nP -iTCP:8080 -sTCP:LISTEN` prints nothing.

Run every command from the top of the repository, in a terminal of your own.

## Steps

### 1. Start the mock CRM

```sh
docker compose up --build --detach kiezstrom-crm
```

The first start builds the container and takes a minute or two. Naming the service starts the mock CRM alone, and that needs no `.env`.

Without the name, `docker compose up --build --detach` starts the mock CRM and then the Agent runtime. The runtime needs an API key: see [Make the first real Run](first-real-run.md). Without a key the runtime stops with a message that names the key, and the mock CRM runs all the same.

### 2. Check that it is healthy

```sh
docker compose ps kiezstrom-crm
```

After a few seconds the `STATUS` column says `Up ... (healthy)`. The health check is the program itself, started with `--check` every 2 seconds: it asks the mock CRM for its Tools over MCP.

```sh
docker compose logs kiezstrom-crm
```

It prints one line:

```
kiezstrom-crm-1  | The Kiezstrom mock CRM offers its Tools over MCP at http://0.0.0.0:8080/mcp
```

`0.0.0.0` is the address inside the container. Step 3 checks who can reach it from outside.

### 3. Check that only your own computer can reach it

```sh
docker compose port kiezstrom-crm 8080
```

It prints `127.0.0.1:8080`. The mock CRM has no login, so if it prints `0.0.0.0:8080`, stop with step 7 and do not go on.

### 4. Ask it for its Tools (criterion 11)

```sh
curl -s http://localhost:8080/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'
```

The answer is one JSON object. Criterion 11 holds when its `result.tools` names exactly four Tools: `get_contract`, `get_customer`, `get_invoices` and `report_outage`.

To see one customer's data:

```sh
curl -s http://localhost:8080/mcp \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_customer", "arguments": {"customer_number": "K-1001"}}}'
```

The answer holds the customer `K-1001`, with a name, an address in Berlin and a payment status.

A browser, or `curl` without `-d`, sends a `GET` and gets status 405, `Method Not Allowed`. That is expected: the mock CRM answers `POST` only (Spec C2, decision 1).

### 5. Check that the runtime waits for it

```sh
docker compose config --no-interpolate
```

This prints the Compose file as Compose reads it, without the keys of `.env`. Under `runtime:` it shows:

```
    depends_on:
      kiezstrom-crm:
        condition: service_healthy
```

So Compose starts the runtime only once the mock CRM answers. Never run `docker compose config` without `--no-interpolate`: it prints the keys.

### 6. Tick the box

If steps 2 to 4 showed what they should, tick the box that starts with "By hand" in [`docs/tickets/spec2/05-compose-service-with-health-check.md`](../tickets/spec2/05-compose-service-with-health-check.md) and set its Status to `done`. An AI coding agent does not tick this box by default: it ticks it only when you, having made the check, ask it to.

### 7. Stop everything

```sh
docker compose down
```

This stops and removes the mock CRM, and the runtime if it was started. The mock CRM keeps nothing: its outage log is in memory, so the next start begins with the same data and an empty log. `docker compose ps --all` then lists no container, and port 8080 is free again.

## If something goes wrong

| What you see | What to do |
|---|---|
| `docker compose up` says the port is already allocated, or `address already in use` | Another program uses port 8080, perhaps a mock CRM started with `go run .`. `lsof -nP -iTCP:8080 -sTCP:LISTEN` names it. Stop it and run step 1 again. |
| The `STATUS` column says `(health: starting)` | Wait a few seconds and run step 2 again. The first check runs 2 seconds after the start. |
| The `STATUS` column says `(unhealthy)` | The mock CRM did not answer five checks in a row. `docker inspect --format '{{json .State.Health.Log}}' agentproof-kiezstrom-crm-1` prints what the last checks said, and `docker compose logs kiezstrom-crm` what the mock CRM said. Run step 7 and then step 1 again. If it stays unhealthy, open an issue with both outputs. |
| `docker compose ps kiezstrom-crm` lists no container | The mock CRM stopped. `docker compose logs kiezstrom-crm` says why: a seed file that breaks a rule is named there with the rule. |
| `curl` prints `Connection refused` | The mock CRM is not running. Run step 2 to see its state. |
| `curl` prints `Accept must contain both 'application/json' and 'text/event-stream'` | The `Accept` header must name both `application/json` and `text/event-stream`, as in step 4. |
| `curl` prints `Method Not Allowed` | The request was a `GET`. Add the `-d` line of step 4, which makes it a `POST`. |
| `docker compose up` without a service name ends with the runtime's message about `ANTHROPIC_API_KEY` | The mock CRM is running and only the runtime stopped. For the runtime, follow [Add an API key](add-an-api-key.md). |
