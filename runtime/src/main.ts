#!/usr/bin/env node
// The command that starts the Agent runtime: `agentproof-runtime <Agent definition>`.
//
// It serves the one agent with the real LLM providers. There is no option and no
// environment variable that puts a stand-in for the LLM in their place (Spec C1, decision 14).

import { parseArgs } from "node:util";
import { InvalidAgentDefinition, loadAgentDefinition } from "./agent-definition.ts";
import { providerLlm } from "./llm.ts";
import { buildPrompt } from "./prompt.ts";
import { CannotStart, MCP_TIME_LIMIT_MS, SQLITE_FILE, startRuntime, TURN_RECORD_DAYS } from "./runtime.ts";

const USAGE = `Usage: agentproof-runtime <Agent definition> [--show-prompt] [--port <number>] [--host <address>]
                          [--sqlite-file <file>]

  <Agent definition>  The path of the one Agent definition to serve. It, and every path in
                      it, is read relative to the folder the command is started from.
                      Every MCP server it names must be running: the runtime asks each
                      for its Tools at start, for up to ${MCP_TIME_LIMIT_MS / 1000} seconds.
  --show-prompt       Print the full prompt the LLM would be sent, and stop.
  --port <number>     The port to listen on. Default: 8000.
  --host <address>    The address to listen on. Default: 127.0.0.1, this computer only.
                      POST /turn has no login, so do not open it to a network you do not trust.
  --sqlite-file <file>  The runtime's SQLite file, which holds the Turn records. Default:
                      ${SQLITE_FILE} in the folder the command is started from.
                      Turn records are whole conversations: never keep this file in git.

  The environment variable TURN_RECORD_DAYS sets how many days Turn records are kept.
  Older ones are deleted at each start. Default: ${TURN_RECORD_DAYS}.
`;

function wrongCommandLine(problem: string): never {
  process.stderr.write(`${problem}\n\n${USAGE}`);
  process.exit(2);
}

let options;
try {
  options = parseArgs({
    allowPositionals: true,
    options: {
      "show-prompt": { type: "boolean", default: false },
      port: { type: "string", default: "8000" },
      host: { type: "string", default: "127.0.0.1" },
      "sqlite-file": { type: "string", default: SQLITE_FILE },
      help: { type: "boolean", short: "h", default: false },
    },
  });
} catch (error) {
  wrongCommandLine((error as Error).message);
}
const { values, positionals } = options;
if (values.help) {
  process.stdout.write(USAGE);
  process.exit(0);
}
const [agentDefinition, ...others] = positionals;
if (agentDefinition === undefined) wrongCommandLine("The path of an Agent definition is missing.");
if (others.length > 0) wrongCommandLine("The runtime serves one Agent definition. More than one was given.");
const port = Number(values.port);
if (!Number.isInteger(port) || port < 0 || port > 65535) {
  wrongCommandLine(`--port must be a whole number from 0 to 65535, got ${JSON.stringify(values.port)}.`);
}
// Unset or empty means the default, so a Compose file can pass the variable on as it is.
const days = process.env.TURN_RECORD_DAYS || String(TURN_RECORD_DAYS);
if (!/^[1-9][0-9]*$/.test(days)) {
  wrongCommandLine(`TURN_RECORD_DAYS must be a whole number of days, 1 or more, got ${JSON.stringify(days)}.`);
}

const folder = process.cwd();
try {
  if (values["show-prompt"]) {
    process.stdout.write(buildPrompt(loadAgentDefinition(agentDefinition, folder)) + "\n");
  } else {
    const runtime = await startRuntime({
      agentDefinition,
      folder,
      llm: providerLlm(process.env),
      environment: process.env,
      print: (line) => process.stdout.write(line + "\n"),
      port,
      host: values.host,
      sqliteFile: values["sqlite-file"],
      turnRecordDays: Number(days),
    });
    for (const signal of ["SIGINT", "SIGTERM"] as const) {
      process.once(signal, () => void runtime.close().then(() => process.exit(0)));
    }
  }
} catch (error) {
  if (!(error instanceof InvalidAgentDefinition || error instanceof CannotStart)) throw error;
  process.stderr.write(error.message + "\n");
  process.exit(1);
}
