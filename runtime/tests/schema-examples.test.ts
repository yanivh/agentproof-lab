// The schema checks of Spec C1 on the runtime's side (criteria 19 and 20).
//
// The runtime and the harness read the same files in two languages. Both run every
// example file in `schemas/` and must agree on which pass and which fail. The harness's
// half is `harness/tests/test_schema_examples.py`.

import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { describe, expect, test } from "vitest";
import { readAgentDefinition } from "../src/agent-definition.ts";
import { problems } from "../src/contracts.ts";
import { readYaml } from "../src/plain-yaml.ts";

const REPOSITORY = join(import.meta.dirname, "..", "..");
const SCHEMAS = join(REPOSITORY, "schemas");
const CONTRACTS = ["adapter", "agent-definition", "harness-configuration", "run-file", "scenario-set"];

// The problem line of every invalid Agent definition, word for word as the harness prints it
// (`INVALID_EXAMPLES` in `harness/tests/test_schema_examples.py`).
const INVALID_AGENT_DEFINITIONS: Record<string, string> = {
  "name-with-capital-letters.md": 'name may hold only small letters, digits and hyphens, got "Skeleton_Agent".',
  "model-without-provider.md": 'model must name a model as provider:model, got "claude-haiku-5-5".',
  "max-failures-as-text.md": 'skills.caller_verification.max_failures must be a whole number, got "two".',
  "header-with-its-value.md": "tools[0].headers.Authorization must be an object, got text.",
  "mcp-address-with-a-password.md":
    "tools[0].mcp must not hold a user name, a password, a query part or a fragment. " +
    "A secret goes in headers, which names the environment variable that holds it.",
  "empty-body.md": "the body must not be empty. It is the agent's prompt.",
  "key-written-twice.md": 'the frontmatter is not valid YAML: line 5, column 1: the key "model" is written twice.',
};

function examples(verdict: "valid" | "invalid"): string[] {
  return CONTRACTS.flatMap((contract) =>
    readdirSync(join(SCHEMAS, contract, "examples", verdict)).map((file) =>
      join(contract, "examples", verdict, file),
    ),
  ).sort();
}

function problemsOf(example: string): string[] {
  const contract = example.split("/")[0]!;
  const text = readFileSync(join(SCHEMAS, example), "utf8");
  if (example.endsWith(".md")) return readAgentDefinition(text).problems;
  return problems(contract, example.endsWith(".json") ? JSON.parse(text) : readYaml(text));
}

function filesUnder(folder: string): Record<string, string> {
  const files = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile());
  return Object.fromEntries(
    files.map((file) => {
      const path = join(file.parentPath, file.name);
      return [relative(folder, path), readFileSync(path, "utf8")];
    }),
  );
}

describe("the example files of every contract", () => {
  test("there are examples of both verdicts for each contract", () => {
    expect(examples("valid").length).toBeGreaterThanOrEqual(CONTRACTS.length);
    expect(examples("invalid").length).toBeGreaterThanOrEqual(CONTRACTS.length);
  });

  test.each(examples("valid"))("%s passes, as it does in the harness", (example) => {
    expect(problemsOf(example)).toEqual([]);
  });

  test.each(examples("invalid"))("%s fails, as it does in the harness", (example) => {
    expect(problemsOf(example)).not.toEqual([]);
  });

  test("every invalid Agent definition is listed with its problem", () => {
    const listed = Object.keys(INVALID_AGENT_DEFINITIONS).sort();

    expect(readdirSync(join(SCHEMAS, "agent-definition", "examples", "invalid")).sort()).toEqual(listed);
  });

  test.each(Object.entries(INVALID_AGENT_DEFINITIONS))(
    "the invalid Agent definition %s gives the harness's problem line",
    (file, problem) => {
      expect(problemsOf(join("agent-definition", "examples", "invalid", file))).toEqual([problem]);
    },
  );

  test("an unquoted date stays text", () => {
    const example = readFileSync(join(SCHEMAS, "scenario-set/examples/valid/personas-and-checks.yaml"), "utf8");
    expect(example).toContain("\nversion: 2026-12-10\n");

    expect(readYaml(example)).toMatchObject({ version: "2026-12-10" });
  });

  test("a word that YAML 1.1 reads as false stays text", () => {
    const example = readFileSync(join(SCHEMAS, "agent-definition/examples/valid/all-fields.md"), "utf8");

    expect(readAgentDefinition(example).definition?.languages).toEqual(["no", "en"]);
  });

  test("the Kiezstrom Agent definition passes", () => {
    const text = readFileSync(join(REPOSITORY, "kiezstrom/agents/kiezstrom.md"), "utf8");

    expect(readAgentDefinition(text).problems).toEqual([]);
  });
});

test("the runtime carries the same schema files as schemas/", () => {
  const source = Object.fromEntries(
    Object.entries(filesUnder(SCHEMAS)).filter(([path]) => path.endsWith("schema.json")),
  );

  expect(filesUnder(join(REPOSITORY, "runtime", "schemas"))).toEqual(source);
});
