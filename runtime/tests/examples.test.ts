// The Skeleton agent's Agent definition, `examples/agents/skeleton.md` at the top of the
// repository (Spec C1, decisions 16 and 18). It is the agent `docker compose up` starts,
// so the runtime must accept the file as it is, and the harness must agree (criterion 20:
// the schema job checks the same file with `agentproof check`).

import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "vitest";
import { fakeLlm, start } from "./helpers.ts";

const REPOSITORY = join(import.meta.dirname, "..", "..");
const SKELETON_AGENT = "examples/agents/skeleton.md";

test("the runtime starts on the Skeleton agent's Agent definition and answers a turn", async () => {
  const llm = fakeLlm(["I am an AI."]);
  const runtime = await start(llm, { definition: readFileSync(join(REPOSITORY, SKELETON_AGENT), "utf8") });

  const answer = await runtime.turn("conversation-1", "Are you a person?");

  // No Skill notice and no Tool line: the description, the Agent version, and where it answers.
  expect(runtime.printed).toHaveLength(3);
  expect(runtime.printed[0]).toMatch(/^skeleton: /);
  expect(runtime.printed[1]).toMatch(/^Agent version: skeleton@[0-9a-f]{12}$/);
  expect(answer.status).toBe(200);
  expect(answer.body.messages).toEqual(["I am an AI."]);
  expect(llm.askedFor).toEqual(["anthropic:claude-haiku-5-5"]);
});

test("started from the top of the repository, as Compose starts it, the command finds the Skeleton agent", () => {
  const result = spawnSync(
    process.execPath,
    [join(REPOSITORY, "runtime", "src", "main.ts"), SKELETON_AGENT, "--show-prompt"],
    { cwd: REPOSITORY, encoding: "utf8", timeout: 20_000, env: { PATH: process.env.PATH ?? "", NODE_NO_WARNINGS: "1" } },
  );

  expect(result.status).toBe(0);
  expect(result.stdout).toContain("You are an AI. If anyone asks whether they are talking to a person, say plainly");
  expect(result.stdout).toContain("Answer in the caller's language when it is one of:");
  expect(result.stdout).toContain("Beispielwerk");
});
