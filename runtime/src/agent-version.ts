// Computes the Agent version of the one agent the runtime serves (Spec C1, decision 8):
// `<name>@<12 characters of a hash>`, such as `kiezstrom@3f9a1c2b7d4e`.
//
// The hash covers everything that makes up the agent, so two Runs with the same Agent
// version ran the same agent. It is computed once, at start.

import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative, sep } from "node:path";
import type { Tool } from "./mcp.ts";

/**
 * The runtime version, from the runtime's `package.json`. It stands for the Fixed prompt
 * text and for everything else the runtime adds to an agent.
 */
export const RUNTIME_VERSION: string = JSON.parse(
  readFileSync(new URL("../package.json", import.meta.url), "utf8"),
).version;

/** One file of the documents folder. */
export type DocumentFile = {
  /** Its path inside the documents folder, with `/` between the parts. */
  path: string;
  content: Uint8Array;
};

/** Everything the hash covers. */
export type AgentParts = {
  /** The agent's `name`. It is the part of the Agent version before the `@`. */
  name: string;
  /** The whole Agent definition file, frontmatter and body. */
  definition: string;
  /** Every file in the documents folder. */
  documents: DocumentFile[];
  /** The model id, as `provider:model`. */
  model: string;
  runtimeVersion: string;
  /** Every Tool the MCP servers offer. */
  tools: Tool[];
};

/**
 * The Agent version of these parts.
 *
 * The hash is SHA-256 over, in this order: the Agent definition file; the documents,
 * sorted by path, each as its path and its content; the model id; the runtime version; the
 * Tools, sorted by name, each as its name, its description and its argument schema. The
 * order in which documents or Tools are given, and the order of the keys inside an
 * argument schema, do not change it. Every part is written with its length before it, so
 * no two different agents give the same bytes.
 */
export function agentVersion(parts: AgentParts): string {
  const hash = createHash("sha256");
  const add = (part: string | Uint8Array) => {
    const bytes = typeof part === "string" ? Buffer.from(part, "utf8") : part;
    hash.update(`${bytes.length}:`);
    hash.update(bytes);
  };
  const count = (label: string, number: number) => hash.update(`${label}=${number};`);

  add(parts.definition);
  const documents = [...parts.documents].sort((a, b) => compare(a.path, b.path));
  count("documents", documents.length);
  for (const document of documents) {
    add(document.path);
    add(document.content);
  }
  add(parts.model);
  add(parts.runtimeVersion);
  const tools = parts.tools
    .map((tool) => [tool.name, tool.description ?? "", canonicalJson(tool.argumentSchema)] as const)
    .sort((a, b) => compare(a[0], b[0]) || compare(a[1], b[1]) || compare(a[2], b[2]));
  count("tools", tools.length);
  for (const tool of tools) tool.forEach(add);

  return `${parts.name}@${hash.digest("hex").slice(0, 12)}`;
}

/** Order by code unit, which is the same on every computer and in every locale. */
function compare(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

/** JSON with the keys of every object in order, so that the same schema always gives the same text. */
function canonicalJson(value: unknown): string {
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(",")}]`;
  if (typeof value === "object" && value !== null) {
    const fields = Object.entries(value)
      .filter(([, field]) => field !== undefined)
      .sort(([a], [b]) => compare(a, b))
      .map(([key, field]) => `${JSON.stringify(key)}:${canonicalJson(field)}`);
    return `{${fields.join(",")}}`;
  }
  return JSON.stringify(value) ?? "null";
}

/**
 * Read every file in the documents folder, also those in its subfolders. An agent without
 * Knowledge search has no documents folder, and a folder that does not exist yet holds no files.
 */
export function readDocuments(folder: string | undefined): DocumentFile[] {
  if (folder === undefined) return [];
  let entries;
  try {
    entries = readdirSync(folder, { recursive: true, withFileTypes: true });
  } catch (error) {
    if ((error as NodeJS.ErrnoException).code === "ENOENT") return [];
    throw error;
  }
  return entries
    .filter((entry) => entry.isFile())
    .map((entry) => {
      const file = join(entry.parentPath, entry.name);
      return { path: relative(folder, file).split(sep).join("/"), content: readFileSync(file) };
    });
}
