// Asks the MCP servers of an Agent definition for the Tools they offer (ADR-0002; Spec C1,
// decision 7). MCP servers are reached over HTTP only; stdio is not supported.
//
// In C1 the Tools are listed only: they go into the Agent version and are not offered to
// the LLM. C3 offers and calls them.
//
// A header's value comes from an environment variable and may be a secret, so it is never
// put in a message (roadmap decision D5).

import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { StreamableHTTPClientTransport, StreamableHTTPError } from "@modelcontextprotocol/sdk/client/streamableHttp.js";
import type { AgentDefinition } from "./agent-definition.ts";

/** One Tool as its MCP server offers it. */
export type Tool = {
  name: string;
  description?: string;
  /** The JSON Schema of the Tool's arguments. */
  argumentSchema: unknown;
};

/** The Tools of one MCP server, in the order the server lists them. */
export type OfferedTools = {
  /** The server's address, as the Agent definition writes it. */
  server: string;
  tools: Tool[];
};

/** The Tools of an MCP server could not be listed. The message names the field and the server. */
export class ToolsNotListed extends Error {}

export type ListingLimits = {
  /** How long to keep trying one MCP server, in milliseconds. */
  timeLimitMs: number;
  /** How long to wait before trying a server again, in milliseconds. */
  retryDelayMs: number;
  /** Takes the one line that says the runtime is waiting for a server. */
  print: (line: string) => void;
};

type Server = NonNullable<AgentDefinition["tools"]>[number];

/**
 * Ask every MCP server for its Tools. A server that is not up yet is tried again until
 * the time limit, because services started together are not all up at once.
 *
 * `environment` holds the environment variables that the servers' headers name.
 */
export async function listTools(
  servers: Server[],
  environment: Record<string, string | undefined>,
  limits: ListingLimits,
): Promise<OfferedTools[]> {
  // Every header is read before any server is asked, so a missing variable is reported at once.
  const headers = servers.map((server, index) => headersOf(server, index, environment));
  return Promise.all(
    servers.map(async (server, index) => ({
      server: server.mcp,
      tools: await toolsOf(server.mcp, index, headers[index]!, limits),
    })),
  );
}

function headersOf(server: Server, index: number, environment: Record<string, string | undefined>): Record<string, string> {
  const headers: Record<string, string> = {};
  for (const [name, { env }] of Object.entries(server.headers ?? {})) {
    const value = environment[env];
    if (value === undefined || value === "") {
      throw new ToolsNotListed(
        `tools[${index}].headers.${name}: the environment variable ${env} is not set. ` +
          `The MCP server ${server.mcp} is sent its value.`,
      );
    }
    headers[name] = value;
  }
  return headers;
}

async function toolsOf(address: string, index: number, headers: Record<string, string>, limits: ListingLimits): Promise<Tool[]> {
  const deadline = Date.now() + limits.timeLimitMs;
  for (let tries = 1; ; tries++) {
    try {
      return await askOnce(address, headers, Math.max(1, deadline - Date.now()));
    } catch (error) {
      const cause = withoutSecrets(causeOf(error), headers);
      if (refusedForGood(error)) {
        throw new ToolsNotListed(
          `tools[${index}].mcp: the MCP server ${address} refused the runtime: ${cause}. Check the headers it needs.`,
        );
      }
      if (Date.now() + limits.retryDelayMs >= deadline) {
        throw new ToolsNotListed(
          `tools[${index}].mcp: the MCP server ${address} could not be reached within ` +
            `${seconds(limits.timeLimitMs)}: ${cause}. Is it running?`,
        );
      }
      if (tries === 1) {
        limits.print(`The MCP server ${address} does not answer yet. Trying for up to ${seconds(limits.timeLimitMs)}.`);
      }
      await new Promise((resolve) => setTimeout(resolve, limits.retryDelayMs));
    }
  }
}

/** One try: connect, read the whole list of Tools, and leave. */
async function askOnce(address: string, headers: Record<string, string>, timeLimitMs: number): Promise<Tool[]> {
  const client = new Client({ name: "agentproof-runtime", version: "0" });
  const transport = new StreamableHTTPClientTransport(new URL(address), { requestInit: { headers } });
  const limit = { timeout: timeLimitMs };
  try {
    await client.connect(transport, limit);
    const tools: Tool[] = [];
    let cursor: string | undefined;
    do {
      const page = await client.listTools(cursor === undefined ? undefined : { cursor }, limit);
      for (const tool of page.tools) {
        tools.push({
          name: tool.name,
          ...(tool.description === undefined ? {} : { description: tool.description }),
          argumentSchema: tool.inputSchema,
        });
      }
      cursor = page.nextCursor;
    } while (cursor !== undefined);
    return tools;
  } finally {
    await client.close().catch(() => {});
  }
}

/** The server answered and said no: trying again does not change that. */
function refusedForGood(error: unknown): boolean {
  return error instanceof StreamableHTTPError && (error.code === 401 || error.code === 403);
}

/** Why a try failed, in a few words. */
function causeOf(error: unknown): string {
  if (error instanceof StreamableHTTPError && error.code !== undefined && error.code > 0) {
    return `it answered with HTTP status ${error.code}`;
  }
  if (!(error instanceof Error)) return String(error);
  // A failed `fetch` says only "fetch failed"; the reason is in its cause.
  const cause = error.cause as { code?: string; message?: string } | undefined;
  if (cause?.code === "ECONNREFUSED") return "nothing answers at that address";
  if (cause?.code === "ENOTFOUND") return "there is no such host";
  const text = cause?.message ? `${error.message}: ${cause.message}` : error.message;
  return text.replace(/\.$/, "");
}

/** A server may repeat a header in its answer, so every header value is taken out of the text. */
function withoutSecrets(text: string, headers: Record<string, string>): string {
  let clean = text;
  for (const value of Object.values(headers)) clean = clean.replaceAll(value, "***");
  return clean;
}

function seconds(milliseconds: number): string {
  const count = milliseconds / 1000;
  return count === 1 ? "1 second" : `${count} seconds`;
}
