// Starts the Agent runtime on one Agent definition (Spec C1, decision 7) and serves the
// Adapter, `POST /turn` (ADR-0004).

import { createServer, type IncomingMessage, type ServerResponse } from "node:http";
import type { AddressInfo } from "node:net";
import { resolve } from "node:path";
import { loadAgentDefinition, type Agent } from "./agent-definition.ts";
import { agentVersion, readDocuments, RUNTIME_VERSION } from "./agent-version.ts";
import { problems } from "./contracts.ts";
import { Conversations } from "./conversations.ts";
import type { LlmAccess } from "./llm.ts";
import { listTools, ToolsNotListed, type OfferedTools } from "./mcp.ts";
import { PRICES, type PriceList } from "./prices.ts";
import { buildPrompt, skillNotices } from "./prompt.ts";
import { TurnRecords } from "./turn-records.ts";
import { ConversationEnded, LlmUnavailable, turnLogic, type TurnLogic, type TurnOutcome } from "./turn.ts";

export type RuntimeOptions = {
  /** The path of the one Agent definition to serve. */
  agentDefinition: string;
  /** The folder the runtime is started from. Every path is read relative to it. */
  folder: string;
  /** Finds the LLM that the Agent definition names. */
  llm: LlmAccess;
  /** The environment variables. The headers of the MCP servers take their values from them. */
  environment?: Record<string, string | undefined>;
  /** How long to keep trying an MCP server that cannot be reached, in milliseconds. */
  mcpTimeLimitMs?: number;
  /** How long to wait before trying an MCP server again, in milliseconds. */
  mcpRetryDelayMs?: number;
  /** Takes each line the runtime says at start. */
  print: (line: string) => void;
  /** The port to listen on. 0 takes any free port. */
  port: number;
  /** The address to listen on. The default is this computer only, because `/turn` has no login. */
  host?: string;
  /** How long to wait before each retry of a failed LLM call. Its length is the number of retries. */
  retryDelaysMs?: number[];
  /** How long one LLM call may take, in milliseconds. */
  llmTimeLimitMs?: number;
  /** The clock, in milliseconds. Conversations go idle by it. */
  now?: () => number;
  /** What each model costs. The default is the price list that ships with the runtime. */
  prices?: PriceList;
  /**
   * The runtime's SQLite file, which holds the Turn records. A path that is not absolute is
   * read relative to `folder`. The default is `.agentproof/runtime.sqlite`.
   */
  sqliteFile?: string;
  /** At each start, Turn records older than this many days are deleted. The default is 30. */
  turnRecordDays?: number;
};

export type Runtime = {
  /** Where the runtime listens: the Base address to give the harness. */
  address: string;
  /** The agent it serves. */
  agent: Agent;
  /** The Agent version, computed once at start. Every `/turn` answer carries it. */
  agentVersion: string;
  /** The Tools each MCP server offered at start. They are not offered to the LLM before C3. */
  tools: OfferedTools[];
  /** The full path of the SQLite file that holds the Turn records. */
  sqliteFile: string;
  /** The turn logic that `POST /turn` uses. Voice will read its pieces as they come. */
  turn: TurnLogic;
  close: () => Promise<void>;
};

/** The runtime cannot start, for a reason other than an invalid Agent definition. The message says why. */
export class CannotStart extends Error {}

/** An LLM call is tried again up to 3 times (decision 9), after these waits. */
export const RETRY_DELAYS_MS = [500, 1000, 2000];
/** How long one LLM call may take. With 25 seconds the longest wait is 103.5 seconds. */
export const LLM_TIME_LIMIT_MS = 25_000;
/**
 * The longest a turn waits for the LLM before `/turn` answers with status 503: every try
 * runs to its time limit, with every wait in between. It must stay well under the 120
 * seconds the harness waits for a turn by default, or the harness gives up before the 503
 * arrives. These three constants are the one place that states the numbers.
 */
export const LONGEST_LLM_WAIT_MS =
  (RETRY_DELAYS_MS.length + 1) * LLM_TIME_LIMIT_MS + RETRY_DELAYS_MS.reduce((sum, wait) => sum + wait, 0);
/** An MCP server is tried for up to 30 seconds (decision 7), once a second. */
export const MCP_TIME_LIMIT_MS = 30_000;
const MCP_RETRY_DELAY_MS = 1000;
/**
 * Where the SQLite file is unless a setting says otherwise, relative to the folder the
 * runtime is started from. `.gitignore` names this folder: the file is never kept in git.
 */
export const SQLITE_FILE = ".agentproof/runtime.sqlite";
/** Turn records are kept this many days unless a setting says otherwise (decision 11). */
export const TURN_RECORD_DAYS = 30;
/** No caller line is this long. A longer request is not read to its end. */
const LONGEST_REQUEST_BYTES = 1_000_000;

/**
 * Load the Agent definition and start serving it. An invalid Agent definition throws
 * `InvalidAgentDefinition`; an LLM that cannot be found, or
 * an MCP server that cannot be reached, throws `CannotStart`.
 */
export async function startRuntime(options: RuntimeOptions): Promise<Runtime> {
  const agent = loadAgentDefinition(options.agentDefinition, options.folder);
  const { definition } = agent;
  // The description is for people. It is printed here and is no part of the prompt.
  options.print(`${definition.name}: ${definition.description}`);
  for (const notice of skillNotices(definition)) options.print(notice);

  let model;
  try {
    model = options.llm(definition.model);
  } catch (error) {
    throw new CannotStart(`${agent.file}: ${(error as Error).message}`);
  }

  let tools: OfferedTools[];
  try {
    tools = await listTools(definition.tools ?? [], options.environment ?? {}, {
      timeLimitMs: options.mcpTimeLimitMs ?? MCP_TIME_LIMIT_MS,
      retryDelayMs: options.mcpRetryDelayMs ?? MCP_RETRY_DELAY_MS,
      print: options.print,
    });
  } catch (error) {
    if (!(error instanceof ToolsNotListed)) throw error;
    throw new CannotStart(`${agent.file}: ${error.message}`);
  }
  for (const { server, tools: offered } of tools) {
    const names = offered.map((tool) => tool.name).join(", ");
    options.print(`${server} offers ${offered.length === 1 ? "1 Tool" : `${offered.length} Tools`}${names ? `: ${names}` : ""}.`);
  }

  // Computed once, here. A changed definition, document or Tool counts from the next start.
  const version = agentVersion({
    name: definition.name,
    definition: agent.text,
    documents: readDocuments(agent.documentsFolder),
    model: definition.model,
    runtimeVersion: RUNTIME_VERSION,
    tools: tools.flatMap((server) => server.tools),
  });
  options.print(`Agent version: ${version}`);

  const prices = options.prices ?? PRICES;
  const price = Object.hasOwn(prices, definition.model) ? prices[definition.model] : undefined;
  // Said once, here. Each turn then leaves the cost out: an unknown cost is never 0.
  if (price === undefined) {
    options.print(
      `The price list has no price for the model ${definition.model}, so no turn of this agent reports a cost.`,
    );
  }

  const now = options.now ?? Date.now;
  const sqliteFile = resolve(options.folder, options.sqliteFile ?? SQLITE_FILE);
  let turnRecords: TurnRecords;
  try {
    turnRecords = new TurnRecords(sqliteFile);
    // Turn records may hold customers' data, so they are not kept for ever (decision 11).
    turnRecords.deleteOlderThan(now() - (options.turnRecordDays ?? TURN_RECORD_DAYS) * 24 * 60 * 60 * 1000);
  } catch (error) {
    throw new CannotStart(`The SQLite file ${sqliteFile} cannot be opened: ${(error as Error).message}`);
  }

  const turn = turnLogic({
    model,
    modelId: definition.model,
    price,
    prompt: buildPrompt(agent),
    conversations: new Conversations(now),
    retryDelaysMs: options.retryDelaysMs ?? RETRY_DELAYS_MS,
    llmTimeLimitMs: options.llmTimeLimitMs ?? LLM_TIME_LIMIT_MS,
    agentVersion: version,
    record: (record) => turnRecords.write(record),
    now,
  });

  const server = createServer((request, response) => {
    answerRequest(request, turn, version).then(
      ({ status, body }) => send(response, status, body),
      (error) => send(response, 500, { error: `The Agent runtime failed: ${error?.message ?? error}` }),
    );
  });
  const host = options.host ?? "127.0.0.1";
  try {
    await new Promise<void>((resolve, reject) => {
      server.once("error", reject);
      server.listen(options.port, host, resolve);
    });
  } catch (error) {
    turnRecords.close();
    throw error;
  }
  const { port } = server.address() as AddressInfo;
  // "Every address of this computer" is where the runtime listens, not an address to send to.
  // A person, and the harness, reach it at localhost.
  const reachedAt = host === "0.0.0.0" || host === "::" ? "localhost" : host;
  const address = `http://${reachedAt.includes(":") ? `[${reachedAt}]` : reachedAt}:${port}`;
  options.print(`The agent ${definition.name} answers POST ${address}/turn`);

  let closed: Promise<void> | undefined;
  return {
    address,
    agent,
    agentVersion: version,
    tools,
    sqliteFile,
    turn,
    // Closing twice is the same as closing once.
    close: () =>
      (closed ??= new Promise((resolve) => {
        server.close(() => {
          turnRecords.close();
          resolve();
        });
        server.closeAllConnections();
      })),
  };
}

type Answer = { status: number; body: object };

function send(response: ServerResponse, status: number, body: object): void {
  response.writeHead(status, { "Content-Type": "application/json; charset=utf-8" });
  response.end(JSON.stringify(body));
}

async function answerRequest(request: IncomingMessage, turn: TurnLogic, agentVersion: string): Promise<Answer> {
  const path = new URL(request.url ?? "/", "http://runtime").pathname;
  if (request.method !== "POST" || path !== "/turn") {
    return { status: 404, body: { error: "The Agent runtime answers POST /turn only." } };
  }

  let body: unknown;
  try {
    body = JSON.parse(await textOf(request));
  } catch (error) {
    return { status: 400, body: { error: `The request is not valid JSON: ${(error as Error).message}` } };
  }
  // Only the fields the Adapter contract names are checked. Any other field is ignored.
  const wrong = problems("adapter", body, "request");
  if (wrong.length > 0) return { status: 400, body: { error: `The request is not valid: ${wrong.join(" ")}` } };
  const { conversation_id, text } = body as { conversation_id: string; text: string };

  try {
    // The Adapter answers a turn whole, so the pieces are only read to their end here.
    const { pieces, outcome } = turn(conversation_id, text);
    for await (const _ of pieces);
    const turnOutcome = await outcome;
    const { messages, ended } = turnOutcome;
    return { status: 200, body: { messages, ended, agent_version: agentVersion, details: detailsOf(turnOutcome) } };
  } catch (error) {
    if (error instanceof ConversationEnded) return { status: 409, body: { error: error.message } };
    if (error instanceof LlmUnavailable) return { status: 503, body: { error: error.message } };
    return { status: 502, body: { error: (error as Error).message } };
  }
}

/**
 * What the runtime reports behind an answer (Spec C1, decision 8). The three lists are
 * always there, empty when there was nothing: an agent on the runtime is never "not
 * checked" for lack of them. `usage` is left out when the provider did not report the tokens.
 */
function detailsOf(outcome: TurnOutcome): object {
  const { inputTokens, outputTokens } = outcome.usage;
  return {
    tool_calls: [],
    sources: [],
    filtered_sources: [],
    timings: outcome.timings,
    ...(inputTokens === undefined || outputTokens === undefined
      ? {}
      : {
          usage: {
            input_tokens: inputTokens,
            output_tokens: outputTokens,
            model: outcome.model,
            ...(outcome.cost === undefined ? {} : { cost: outcome.cost }),
          },
        }),
  };
}

async function textOf(request: IncomingMessage): Promise<string> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const chunk of request) {
    size += chunk.length;
    if (size > LONGEST_REQUEST_BYTES) throw new Error("the request is too long");
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString("utf8");
}
