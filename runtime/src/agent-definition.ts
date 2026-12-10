// Reads one Agent definition: a Markdown file whose frontmatter holds the settings and
// whose body is the prompt (ADR-0005; Spec C1, decisions 3 and 7).

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { problems as contractProblems } from "./contracts.ts";
import { NotYaml, readYaml } from "./plain-yaml.ts";

/** The frontmatter of an Agent definition, as `schemas/agent-definition/schema.json` describes it. */
export type AgentDefinition = {
  name: string;
  description: string;
  model: string;
  languages: string[];
  skills?: {
    knowledge_search?: { documents: string; company: string; embedding_model: string };
    caller_verification?: { fields: string[]; lookup_tool: string; max_failures: number };
    handoff?: { reasons: Record<string, { description: string; before_verification?: boolean }> };
  };
  tools?: { mcp: string; headers?: Record<string, { env: string }>; protected?: string[] }[];
};

export type ReadAgentDefinition = {
  /** One sentence per problem. Empty when the file is valid. */
  problems: string[];
  /** The frontmatter. Present only when the file is valid. */
  definition?: AgentDefinition;
  /** The body, which is the agent's own part of the prompt. Present only when the file is valid. */
  body?: string;
};

/**
 * Check the text of an Agent definition and take it apart.
 *
 * A line of --- opens the frontmatter and the next line of --- closes it. Spaces after
 * the dashes, Windows line endings and a byte order mark do not count. The harness
 * follows the same rule (`_agent_definition_problems` in `harness/src/agentproof/check.py`).
 */
export function readAgentDefinition(text: string): ReadAgentDefinition {
  const lines = text
    .replace(/^﻿/, "")
    .split("\n")
    .map((line) => line.trimEnd());
  if (lines[0] !== "---") {
    return {
      problems: [
        "the frontmatter is missing. The file must start with a line of ---, then the settings, then ---.",
      ],
    };
  }
  const closing = lines.indexOf("---", 1);
  if (closing === -1) return { problems: ["the frontmatter is not closed. A line of --- must end it."] };

  let data: unknown;
  try {
    // The empty first line stands for the opening ---, so a line number is the line in the file.
    data = readYaml(["", ...lines.slice(1, closing)].join("\n"));
  } catch (error) {
    if (!(error instanceof NotYaml)) throw error;
    return { problems: [`the frontmatter is not valid YAML: ${error.message}.`] };
  }

  const problems = contractProblems("agent-definition", data);
  const body = lines
    .slice(closing + 1)
    .join("\n")
    .trim();
  if (body === "") problems.push("the body must not be empty. It is the agent's prompt.");
  if (problems.length > 0) return { problems };
  return { problems, definition: data as AgentDefinition, body };
}

/** The Agent definition cannot be used. Each line names the file, the field and the reason. */
export class InvalidAgentDefinition extends Error {
  readonly lines: string[];

  constructor(lines: string[]) {
    super(lines.join("\n"));
    this.lines = lines;
  }
}

/** The one agent the runtime serves, as loaded at start. */
export type Agent = {
  /** The path of the Agent definition, as it was given. */
  file: string;
  /** The whole file, as it is on disk. The Agent version is computed from it (decision 8). */
  text: string;
  definition: AgentDefinition;
  body: string;
  /** The documents folder of Knowledge search, when that Skill is switched on. */
  documentsFolder?: string;
};

/**
 * Load the Agent definition at `file`. Every path, the file's own and each path inside
 * it, is read relative to `folder`, the folder the runtime is started from.
 */
export function loadAgentDefinition(file: string, folder: string): Agent {
  let text: string;
  try {
    text = readFileSync(resolve(folder, file), "utf8");
  } catch (error) {
    const reason = (error as NodeJS.ErrnoException).code === "ENOENT" ? "there is no such file" : `${(error as Error).message},`;
    throw new InvalidAgentDefinition([`${file}: cannot be read: ${reason} in ${folder}.`]);
  }
  const { problems, definition, body } = readAgentDefinition(text);
  if (definition === undefined || body === undefined) {
    throw new InvalidAgentDefinition(problems.map((problem) => `${file}: ${problem}`));
  }
  const documents = definition.skills?.knowledge_search?.documents;
  return {
    file,
    text,
    definition,
    body,
    ...(documents === undefined ? {} : { documentsFolder: resolve(folder, documents) }),
  };
}
