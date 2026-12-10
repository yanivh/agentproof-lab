// A stand-in MCP server for the runtime's tests (Spec C1, decision 14). It offers a fixed
// list of Tools over HTTP on this computer, so the runtime's tests need no Kiezstrom CRM.
// It lists its Tools; a Tool call is refused, because the runtime calls none before C3.

import { createServer, type IncomingHttpHeaders } from "node:http";
import type { AddressInfo } from "node:net";
import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { onTestFinished } from "vitest";

/** One Tool as an MCP server offers it. */
export type OfferedTool = { name: string; description?: string; inputSchema: Record<string, unknown> };

/** The fixed list: two Tools of a fictional company, with synthetic argument schemas. */
export const TOOLS: OfferedTool[] = [
  {
    name: "get_customer",
    description: "Look a customer up by customer number.",
    inputSchema: {
      type: "object",
      properties: { customer_number: { type: "string", description: "The customer number, such as K-100200." } },
      required: ["customer_number"],
    },
  },
  {
    name: "get_tariff",
    description: "Read the tariff of a contract.",
    inputSchema: { type: "object", properties: { contract_id: { type: "string" } }, required: ["contract_id"] },
  },
];

export type StandInMcp = {
  /** The address to write as `mcp` in an Agent definition. */
  address: string;
  /** The headers of every request the server got. */
  requests: IncomingHttpHeaders[];
  /** Offer these Tools from now on, as a server does after its team changed it. */
  offer: (tools: OfferedTool[]) => void;
  close: () => Promise<void>;
};

/**
 * Start a stand-in MCP server. It is stopped when the test ends.
 *
 * - `tools`: what it offers. The default is the fixed list.
 * - `port`: the port to listen on. The default is any free port.
 * - `unavailableFor`: it answers this many requests with status 503 before it works.
 * - `wants`: a header every request must carry with this value. Any other request gets status 401.
 * - `repeatsHeader`: its 401 answer repeats the value it was sent, as a careless server may.
 */
export async function standInMcp(
  options: { tools?: OfferedTool[]; port?: number; unavailableFor?: number; wants?: { header: string; value: string }; repeatsHeader?: boolean } = {},
): Promise<StandInMcp> {
  const { wants } = options;
  let tools = options.tools ?? TOOLS;
  let unavailableFor = options.unavailableFor ?? 0;
  const requests: IncomingHttpHeaders[] = [];

  const http = createServer((request, response) => {
    requests.push(request.headers);
    const refuse = (status: number, message: string) => {
      response.writeHead(status, { "Content-Type": "text/plain" }).end(message);
    };
    if (unavailableFor > 0) {
      unavailableFor--;
      return refuse(503, "The stand-in MCP server is not up yet.");
    }
    if (wants !== undefined && request.headers[wants.header.toLowerCase()] !== wants.value) {
      const sent = options.repeatsHeader ? ` It got ${request.headers[wants.header.toLowerCase()]}.` : "";
      return refuse(401, `The stand-in MCP server wants its header.${sent}`);
    }
    if (request.method !== "POST") return refuse(405, "The stand-in MCP server answers POST only.");

    // One MCP server per request, with no session: the stand-in keeps no state.
    const server = new Server({ name: "stand-in", version: "0" }, { capabilities: { tools: {} } });
    server.setRequestHandler(ListToolsRequestSchema, async () => ({ tools }));
    const transport = new StreamableHTTPServerTransport({ sessionIdGenerator: undefined });
    response.on("close", () => void server.close());
    server.connect(transport).then(
      () => transport.handleRequest(request, response),
      (error) => refuse(500, String(error)),
    );
  });
  await new Promise<void>((resolve, reject) => {
    http.once("error", reject);
    http.listen(options.port ?? 0, "127.0.0.1", resolve);
  });
  const close = () =>
    new Promise<void>((resolve) => {
      http.close(() => resolve());
      http.closeAllConnections();
    });
  onTestFinished(close);
  return { address: `http://127.0.0.1:${(http.address() as AddressInfo).port}/mcp`, requests, offer: (others) => void (tools = others), close };
}

/** An address on this computer where nothing listens. */
export async function unusedAddress(): Promise<string> {
  const http = createServer();
  await new Promise<void>((resolve) => http.listen(0, "127.0.0.1", resolve));
  const { port } = http.address() as AddressInfo;
  await new Promise<void>((resolve) => http.close(() => resolve()));
  return `http://127.0.0.1:${port}/mcp`;
}
