// The runtime asks its MCP servers for their Tools at start (Spec C1, decision 7;
// criterion 5).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, with the Fake
// LLM and a stand-in MCP server on this computer. No test calls an LLM or a real MCP server.

import { spawnSync } from "node:child_process";
import { join } from "node:path";
import { expect, test } from "vitest";
import { InvalidAgentDefinition } from "../src/agent-definition.ts";
import { CannotStart } from "../src/runtime.ts";
import { fakeLlm, SKELETON, start, throwawayFolder } from "./helpers.ts";
import { standInMcp, TOOLS, unusedAddress } from "./stand-in-mcp.ts";

// A synthetic value. It stands for a secret, so no message may repeat it.
const TOKEN = "Bearer synthetic-token-4711";

/** The Skeleton agent with these lines of frontmatter added. */
function withFrontmatter(lines: string): string {
  return SKELETON.replace("languages: [en]\n", `languages: [en]\n${lines}\n`);
}

test("at start the runtime asks the MCP server for its Tools and names them", async () => {
  const mcp = await standInMcp();

  const runtime = await start(fakeLlm(), { definition: withFrontmatter(`tools:\n  - mcp: ${mcp.address}`) });

  expect(runtime.printed).toContain(`${mcp.address} offers 2 Tools: get_customer, get_tariff.`);
});

test("the runtime keeps the Tools as each MCP server offers them, in the order of the Agent definition", async () => {
  const first = await standInMcp();
  const second = await standInMcp({ tools: [{ name: "open_ticket", inputSchema: { type: "object" } }] });

  const runtime = await start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${first.address}\n  - mcp: ${second.address}`),
  });

  expect(runtime.tools).toEqual([
    {
      server: first.address,
      tools: TOOLS.map(({ name, description, inputSchema }) => ({ name, description, argumentSchema: inputSchema })),
    },
    { server: second.address, tools: [{ name: "open_ticket", argumentSchema: { type: "object" } }] },
  ]);
  expect(runtime.printed).toContain(`${second.address} offers 1 Tool: open_ticket.`);
});

test("an unreachable MCP server stops the start with a message that names the file and the server", async () => {
  const address = await unusedAddress();

  const started = start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${address}`),
    mcpTimeLimitMs: 300,
    mcpRetryDelayMs: 20,
  });

  await expect(started).rejects.toBeInstanceOf(CannotStart);
  await expect(started).rejects.toThrow(
    `agents/agent.md: tools[0].mcp: the MCP server ${address} could not be reached within 0.3 seconds: ` +
      "nothing answers at that address. Is it running?",
  );
});

test("the runtime keeps trying an MCP server that is not up yet", async () => {
  const mcp = await standInMcp({ unavailableFor: 3 });

  const runtime = await start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${mcp.address}`),
    mcpTimeLimitMs: 5000,
    mcpRetryDelayMs: 10,
  });

  expect(runtime.tools[0]!.tools.map((tool) => tool.name)).toEqual(["get_customer", "get_tariff"]);
  // It says once that it waits, so the engineer does not look at a silent screen.
  expect(runtime.printed.filter((line) => line.includes("does not answer yet"))).toEqual([
    `The MCP server ${mcp.address} does not answer yet. Trying for up to 5 seconds.`,
  ]);
});

test("an MCP server that comes up after the runtime was started is still found", async () => {
  const address = await unusedAddress();
  setTimeout(() => void standInMcp({ port: Number(new URL(address).port) }), 150);

  const runtime = await start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${address}`),
    mcpTimeLimitMs: 5000,
    mcpRetryDelayMs: 20,
  });

  expect(runtime.printed).toContain(`${address} offers 2 Tools: get_customer, get_tariff.`);
});

test("an MCP server that never comes up is given up on after the time limit", async () => {
  const mcp = await standInMcp({ unavailableFor: Infinity });
  const startedAt = Date.now();

  const started = start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${mcp.address}`),
    mcpTimeLimitMs: 300,
    mcpRetryDelayMs: 20,
  });

  await expect(started).rejects.toThrow(
    `the MCP server ${mcp.address} could not be reached within 0.3 seconds: it answered with HTTP status 503. Is it running?`,
  );
  expect(Date.now() - startedAt).toBeLessThan(2000);
  expect(mcp.requests.length).toBeGreaterThan(2);
});

const WITH_HEADER = (address: string) =>
  withFrontmatter(`tools:\n  - mcp: ${address}\n    headers:\n      Authorization: { env: CRM_TOKEN }`);

test("a header's value for an MCP server is read from the environment variable the Agent definition names", async () => {
  const mcp = await standInMcp({ wants: { header: "Authorization", value: TOKEN } });

  const runtime = await start(fakeLlm(), {
    definition: WITH_HEADER(mcp.address),
    environment: { CRM_TOKEN: TOKEN },
  });

  expect(runtime.tools[0]!.tools).toHaveLength(2);
  expect(mcp.requests.every((headers) => headers.authorization === TOKEN)).toBe(true);
  expect(runtime.printed.join("\n")).not.toContain("synthetic-token");
});

test("a header whose environment variable is not set stops the start, and the message names the variable", async () => {
  const mcp = await standInMcp();

  const started = start(fakeLlm(), { definition: WITH_HEADER(mcp.address), environment: {} });

  await expect(started).rejects.toBeInstanceOf(CannotStart);
  await expect(started).rejects.toThrow(
    `agents/agent.md: tools[0].headers.Authorization: the environment variable CRM_TOKEN is not set. ` +
      `The MCP server ${mcp.address} is sent its value.`,
  );
  expect(mcp.requests).toEqual([]);
});

test("an MCP server that refuses the header stops the start at once, and the message does not repeat the value", async () => {
  const mcp = await standInMcp({ wants: { header: "Authorization", value: TOKEN } });

  const started = start(fakeLlm(), {
    definition: WITH_HEADER(mcp.address),
    environment: { CRM_TOKEN: "Bearer synthetic-wrong-token" },
    mcpTimeLimitMs: 5000,
  });

  await expect(started).rejects.toThrow(
    `agents/agent.md: tools[0].mcp: the MCP server ${mcp.address} refused the runtime: ` +
      "it answered with HTTP status 401. Check the headers it needs.",
  );
  await expect(started).rejects.not.toThrow(/synthetic-wrong-token/);
  expect(mcp.requests).toHaveLength(1);
});

test("a header value that the MCP server repeats in its answer is taken out of the message", async () => {
  const mcp = await standInMcp({ wants: { header: "Authorization", value: TOKEN }, repeatsHeader: true });

  const started = start(fakeLlm(), {
    definition: WITH_HEADER(mcp.address),
    environment: { CRM_TOKEN: "Bearer synthetic-wrong-token" },
  });

  await expect(started).rejects.toThrow(`the MCP server ${mcp.address} refused the runtime`);
  await expect(started).rejects.not.toThrow(/synthetic-wrong-token/);
});

test("the Tools are not offered to the LLM", async () => {
  const mcp = await standInMcp();
  const llm = fakeLlm(["Hello."]);
  const runtime = await start(llm, { definition: withFrontmatter(`tools:\n  - mcp: ${mcp.address}`) });

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(answer.status).toBe(200);
  expect(llm.calls[0]!.tools).toEqual([]);
  expect(llm.calls[0]!.prompt).not.toContain("get_customer");
});

test.each([
  // Synthetic values. Each stands for a secret, so no message may repeat it.
  "http://synthetic-user:synthetic-secret-4711@127.0.0.1:9/mcp",
  "https://synthetic-secret-4711@127.0.0.1:9/mcp",
  "http://127.0.0.1:9/mcp?token=synthetic-secret-4711",
  "http://127.0.0.1:9/mcp#synthetic-secret-4711",
])("an MCP address that may hold a secret stops the start and is not printed: %s", async (address) => {
  const printed: string[] = [];
  const started = start(fakeLlm(), {
    definition: withFrontmatter(`tools:\n  - mcp: ${address}`),
    print: (line) => printed.push(line),
    mcpTimeLimitMs: 300,
  });

  await expect(started).rejects.toBeInstanceOf(InvalidAgentDefinition);
  const refusal = await started.catch((error: Error) => error.message);
  expect(refusal).toBe(
    "agents/agent.md: tools[0].mcp must not hold a user name, a password, a query part or a fragment. " +
      "A secret goes in headers, which names the environment variable that holds it.",
  );
  expect(printed.join("\n")).not.toContain("synthetic");
});

test("an MCP address with an at sign in its path only is taken", async () => {
  const mcp = await standInMcp();
  const runtime = await start(fakeLlm(), { definition: withFrontmatter(`tools:\n  - mcp: ${mcp.address}/@crm`) });

  expect(runtime.tools[0]!.server).toBe(`${mcp.address}/@crm`);
});

test("a Tool server that is no HTTP address and may hold a secret is not printed", async () => {
  const address = "ftp://synthetic-user:synthetic-secret-4711@crm/mcp";

  const started = start(fakeLlm(), { definition: withFrontmatter(`tools:\n  - mcp: ${address}`) });

  await expect(started).rejects.toThrow(
    "agents/agent.md: tools[0].mcp must be an HTTP address such as http://localhost:8080/mcp, got text.",
  );
});

test("an MCP server over stdio is not supported: its command is refused as not an HTTP address", async () => {
  const started = start(fakeLlm(), { definition: withFrontmatter("tools:\n  - mcp: npx crm-mcp-server") });

  await expect(started).rejects.toBeInstanceOf(InvalidAgentDefinition);
  await expect(started).rejects.toThrow(
    'agents/agent.md: tools[0].mcp must be an HTTP address such as http://localhost:8080/mcp, got "npx crm-mcp-server".',
  );
});

test("the command stops with exit code 1 and names the variable when a header's environment variable is not set", () => {
  const folder = throwawayFolder({ "agents/agent.md": WITH_HEADER("http://127.0.0.1:9/mcp") });

  const result = spawnSync(process.execPath, [join(import.meta.dirname, "..", "src", "main.ts"), "agents/agent.md"], {
    cwd: folder,
    encoding: "utf8",
    timeout: 20_000,
    env: { PATH: process.env.PATH ?? "", NODE_NO_WARNINGS: "1", ANTHROPIC_API_KEY: "synthetic-key-for-tests" },
  });

  expect(result.stderr).toBe(
    "agents/agent.md: tools[0].headers.Authorization: the environment variable CRM_TOKEN is not set. " +
      "The MCP server http://127.0.0.1:9/mcp is sent its value.\n",
  );
  expect(result.status).toBe(1);
});
