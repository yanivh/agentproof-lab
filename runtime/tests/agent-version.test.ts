// The Agent version (Spec C1, decision 8; criteria 2 and 3).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, with the Fake
// LLM and, where the agent has Tools, a stand-in MCP server. A restart is a second start.

import { writeFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "vitest";
import { agentVersion, RUNTIME_VERSION, type AgentParts } from "../src/agent-version.ts";
import { fakeLlm, SKELETON, start } from "./helpers.ts";
import { standInMcp, TOOLS, type OfferedTool, type StandInMcp } from "./stand-in-mcp.ts";

/** An agent with a documents folder and one MCP server: every part the hash covers. */
const full = (mcp: StandInMcp) => `---
name: full
description: A small agent with documents and Tools.
model: anthropic:claude-haiku-5-5
languages: [en]
skills:
  knowledge_search:
    documents: knowledge/documents
    company: a fictional company
    embedding_model: openai:text-embedding-3-small
tools:
  - mcp: ${mcp.address}
---

You help the callers of a fictional company. Keep your answers short.
Never promise a refund.
`;

// Synthetic documents of a fictional company.
const DOCUMENTS = {
  "knowledge/documents/prices-2026.md": "# Prices 2026\n\nThe basic price is 9.90 euros a month.\n",
  "knowledge/documents/moving/moving-house.md": "# Moving house\n\nTell us four weeks before you move.\n",
};

/** Start the full agent and return its Agent version, as a turn's answer carries it. */
async function versionOf(definition: string, files: Record<string, string> = DOCUMENTS): Promise<string> {
  const runtime = await start(fakeLlm(["Hello."]), { definition, files });
  const answer = await runtime.turn("conversation-1", "Hello");
  expect(answer.body.agent_version).toMatch(/^full@[0-9a-f]{12}$/);
  return answer.body.agent_version;
}

test("every /turn answer carries the Agent version: the agent's name, @, and 12 characters of a hash", async () => {
  const runtime = await start(fakeLlm(["Hello."], ["Hello again."], ["Good morning."]));

  const answers = [
    await runtime.turn("conversation-1", "Hello"),
    await runtime.turn("conversation-1", "Hello?"),
    await runtime.turn("conversation-2", "Good morning"),
  ];

  expect(answers[0]!.body.agent_version).toMatch(/^skeleton@[0-9a-f]{12}$/);
  expect(answers.map((answer) => answer.body.agent_version)).toEqual(Array(3).fill(answers[0]!.body.agent_version));
});

test("with nothing changed, two starts give the same Agent version", async () => {
  const mcp = await standInMcp();

  const first = await versionOf(full(mcp));
  const second = await versionOf(full(mcp));

  expect(second).toBe(first);
});

test("after one line of the Agent definition changed, the Agent version differs", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp).replace("Never promise a refund.", "Never promise a refund or a discount."));

  expect(after).not.toBe(before);
});

test("after a line of the frontmatter changed, the Agent version differs", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp).replace("languages: [en]", "languages: [en, de]"));

  expect(after).not.toBe(before);
});

test("after a document in the documents folder changed, the Agent version differs", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp), {
    ...DOCUMENTS,
    "knowledge/documents/prices-2026.md": "# Prices 2026\n\nThe basic price is 10.90 euros a month.\n",
  });

  expect(after).not.toBe(before);
});

test("after a document in a subfolder changed, the Agent version differs", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp), {
    ...DOCUMENTS,
    "knowledge/documents/moving/moving-house.md": "# Moving house\n\nTell us six weeks before you move.\n",
  });

  expect(after).not.toBe(before);
});

test("after a document was added, or one was renamed, the Agent version differs", async () => {
  const mcp = await standInMcp();
  const { "knowledge/documents/prices-2026.md": prices, ...others } = DOCUMENTS;

  const before = await versionOf(full(mcp));
  const added = await versionOf(full(mcp), { ...DOCUMENTS, "knowledge/documents/prices-2027.md": "# Prices 2027\n" });
  const renamed = await versionOf(full(mcp), { ...others, "knowledge/documents/prices.md": prices });

  expect(added).not.toBe(before);
  expect(renamed).not.toBe(before);
  expect(renamed).not.toBe(added);
});

test("a file outside the documents folder is no part of the Agent version", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp), { ...DOCUMENTS, "knowledge/notes.md": "Not a document.\n" });

  expect(after).toBe(before);
});

test("after the model changed, the Agent version differs", async () => {
  const mcp = await standInMcp();

  const before = await versionOf(full(mcp));
  const after = await versionOf(full(mcp).replace("anthropic:claude-haiku-5-5", "anthropic:claude-sonnet-5"));

  expect(after).not.toBe(before);
});

test("after an MCP server offers a different Tool, the Agent version differs", async () => {
  const mcp = await standInMcp();
  const [getCustomer, getTariff] = TOOLS as [OfferedTool, OfferedTool];
  const versions = [await versionOf(full(mcp))];

  const others: OfferedTool[][] = [
    // One Tool more, one Tool fewer, another name, another description, another argument schema.
    [...TOOLS, { name: "open_ticket", description: "Open a ticket.", inputSchema: { type: "object" } }],
    [getCustomer],
    [getCustomer, { ...getTariff, name: "read_tariff" }],
    [getCustomer, { ...getTariff, description: "Read the tariff and the price of a contract." }],
    [getCustomer, { ...getTariff, inputSchema: { type: "object", properties: { contract_id: { type: "integer" } } } }],
  ];
  for (const tools of others) {
    mcp.offer(tools);
    versions.push(await versionOf(full(mcp)));
  }

  expect(new Set(versions).size).toBe(versions.length);
});

test("the Agent version is computed once, at start: a change takes effect at the next start", async () => {
  const mcp = await standInMcp();
  const runtime = await start(fakeLlm(["Hello."], ["Hello again."]), { definition: full(mcp), files: DOCUMENTS });
  const startedFrom = join(runtime.agent.documentsFolder!, "..", "..");
  const atStart = (await runtime.turn("conversation-1", "Hello")).body.agent_version;

  const changed = full(mcp).replace("Never promise a refund.", "Be kind.");
  const changedDocuments = { ...DOCUMENTS, "knowledge/documents/prices-2026.md": "# Prices 2026\n\nAll prices doubled.\n" };
  writeFileSync(join(startedFrom, "agents/agent.md"), changed);
  writeFileSync(join(startedFrom, "knowledge/documents/prices-2026.md"), changedDocuments["knowledge/documents/prices-2026.md"]);
  mcp.offer([]);
  const afterTheChanges = (await runtime.turn("conversation-1", "Hello?")).body.agent_version;

  expect(afterTheChanges).toBe(atStart);
  expect(runtime.printed).toContain(`Agent version: ${atStart}`);
  expect(await versionOf(changed, changedDocuments)).not.toBe(atStart);
});

test("an agent with no documents folder and no Tools has an Agent version too, the same at every start", async () => {
  const first = await start(fakeLlm());
  const second = await start(fakeLlm());

  expect(first.agentVersion).toMatch(/^skeleton@[0-9a-f]{12}$/);
  expect(second.agentVersion).toBe(first.agentVersion);
});

// The hash itself. A start cannot change the runtime version, so these read the function.

const PARTS: AgentParts = {
  name: "skeleton",
  definition: SKELETON,
  documents: [
    { path: "a.md", content: Buffer.from("A") },
    { path: "b/c.md", content: Buffer.from("C") },
  ],
  model: "anthropic:claude-haiku-5-5",
  runtimeVersion: "0.1.0",
  tools: TOOLS.map(({ name, description, inputSchema }) => ({ name, description, argumentSchema: inputSchema })),
};

test("the hash covers the runtime version, which stands for the Fixed prompt text", () => {
  expect(agentVersion({ ...PARTS, runtimeVersion: "0.1.1" })).not.toBe(agentVersion(PARTS));
});

test("the runtime version in the hash is the one in the runtime's package.json", async () => {
  const { default: packageJson } = await import("../package.json", { with: { type: "json" } });
  const runtime = await start(fakeLlm());
  const parts = { name: "skeleton", definition: SKELETON, documents: [], model: "anthropic:claude-haiku-5-5", tools: [] };

  expect(RUNTIME_VERSION).toBe(packageJson.version);
  expect(runtime.agentVersion).toBe(agentVersion({ ...parts, runtimeVersion: packageJson.version }));
  expect(runtime.agentVersion).not.toBe(agentVersion({ ...parts, runtimeVersion: `${packageJson.version}-next` }));
});

test("the hash covers the model id, each document's path and content, and each Tool's name, description and argument schema", () => {
  const [first, second] = PARTS.tools as [AgentParts["tools"][number], AgentParts["tools"][number]];
  const { description: _, ...withoutDescription } = second;
  const changed: AgentParts[] = [
    { ...PARTS, definition: SKELETON + "\n" },
    { ...PARTS, model: "openai:gpt-6" },
    { ...PARTS, documents: [{ path: "a.md", content: Buffer.from("B") }, PARTS.documents[1]!] },
    { ...PARTS, documents: [{ path: "z.md", content: Buffer.from("A") }, PARTS.documents[1]!] },
    { ...PARTS, documents: [PARTS.documents[0]!] },
    { ...PARTS, tools: [first, { ...second, name: "read_tariff" }] },
    { ...PARTS, tools: [first, withoutDescription] },
    { ...PARTS, tools: [first, { ...second, argumentSchema: { type: "object" } }] },
    { ...PARTS, tools: [first] },
  ];

  const versions = [PARTS, ...changed].map(agentVersion);

  expect(new Set(versions).size).toBe(versions.length);
});

test("the order of the documents, of the Tools and of the keys in an argument schema does not change the hash", () => {
  const reordered: AgentParts = {
    ...PARTS,
    documents: [...PARTS.documents].reverse(),
    tools: [...PARTS.tools].reverse().map((tool) => ({
      ...tool,
      argumentSchema: Object.fromEntries(Object.entries(tool.argumentSchema as object).reverse()),
    })),
  };

  expect(agentVersion(reordered)).toBe(agentVersion(PARTS));
});

test("content cannot move from one part to the next without changing the hash", () => {
  const moved: AgentParts = {
    ...PARTS,
    documents: [
      { path: "a.mdA", content: Buffer.from("") },
      { path: "b/c.md", content: Buffer.from("C") },
    ],
  };

  expect(agentVersion(moved)).not.toBe(agentVersion(PARTS));
});

test("the Agent version starts with the agent's name, which is no part of the hash", () => {
  const renamed = agentVersion({ ...PARTS, name: "kiezstrom" });

  expect(renamed).toMatch(/^kiezstrom@[0-9a-f]{12}$/);
  expect(renamed.split("@")[1]).toBe(agentVersion(PARTS).split("@")[1]);
});
