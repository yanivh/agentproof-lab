// The details every `/turn` answer reports, and the Turn records in the SQLite file
// (Spec C1, decisions 8 and 11; criterion 7).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, sends turns
// with the Fake LLM, then reads the answers and the SQLite file. The Fake LLM reports 40
// input tokens and 8 output tokens for every call.

import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { expect, onTestFinished, test } from "vitest";
import { problems } from "../src/contracts.ts";
import { CannotStart } from "../src/runtime.ts";
import { fakeLlm, refused, SKELETON, start, throwawayFolder, turnRecords } from "./helpers.ts";

/** The Skeleton agent on a model that no price list names. */
const ON_AN_UNKNOWN_MODEL = SKELETON.replace("anthropic:claude-haiku-5-5", "anthropic:claude-not-on-the-list");

/** A price list for the tests, in US dollars per million tokens. */
const PRICES = { "anthropic:claude-haiku-5-5": { input: 2, output: 10 } };

test("every answer reports its timings, its usage and empty lists for Tool calls and sources", async () => {
  const runtime = await start(fakeLlm({ pieces: ["Hello."], afterMs: 20 }), { prices: PRICES });

  const answer = await runtime.turn("conversation-1", "Hello");

  const { details } = answer.body;
  expect(Object.keys(details).sort()).toEqual(["filtered_sources", "sources", "timings", "tool_calls", "usage"]);
  expect(details.tool_calls).toEqual([]);
  expect(details.sources).toEqual([]);
  expect(details.filtered_sources).toEqual([]);
  // 40 tokens at 2 dollars and 8 tokens at 10 dollars per million.
  expect(details.usage).toEqual({
    input_tokens: 40,
    output_tokens: 8,
    model: "anthropic:claude-haiku-5-5",
    cost: 0.00016,
  });
  expect(Object.keys(details.timings)).toEqual(["total_ms"]);
  expect(details.timings.total_ms).toBeGreaterThanOrEqual(19);
  expect(details.timings.total_ms).toBeLessThan(5000);
  expect(problems("adapter", answer.body, "answer")).toEqual([]);
});

test("without a price list of its own, the runtime takes the cost from the price list it ships with", async () => {
  const runtime = await start(fakeLlm(["Hello."]));

  const answer = await runtime.turn("conversation-1", "Hello");

  // Claude Haiku 5.5 costs 0.10 dollars per million input tokens and 0.50 per million output tokens.
  expect(answer.body.details.usage.cost).toBeCloseTo(0.000008, 12);
  expect(runtime.printed.filter((line) => line.includes("price"))).toEqual([]);
});

test("for a model that is not on the price list, the cost is left out, never 0, and the runtime says so once at start", async () => {
  const runtime = await start(fakeLlm(["Hello."], ["Yes."]), { definition: ON_AN_UNKNOWN_MODEL });

  const answers = [await runtime.turn("conversation-1", "Hello"), await runtime.turn("conversation-1", "Still there?")];

  for (const answer of answers) {
    expect(answer.body.details.usage).toEqual({
      input_tokens: 40,
      output_tokens: 8,
      model: "anthropic:claude-not-on-the-list",
    });
    expect(problems("adapter", answer.body, "answer")).toEqual([]);
  }
  expect(runtime.printed.filter((line) => line.includes("price"))).toEqual([
    "The price list has no price for the model anthropic:claude-not-on-the-list, so no turn of this agent reports a cost.",
  ]);
});

test("after a turn, the SQLite file holds a Turn record with everything the runtime knows about it", async () => {
  const llm = fakeLlm(["Hello. ", "How can I help?"], ["You moved in March."]);
  const runtime = await start(llm, { prices: PRICES, now: () => Date.parse("2026-03-01T09:30:00.000Z") });

  const first = await runtime.turn("conversation-1", "Hello");
  const second = await runtime.turn("conversation-1", "When did I move?");

  const records = turnRecords(runtime.sqliteFile);
  expect(records).toEqual([
    {
      id: 1,
      conversation_id: "conversation-1",
      turn_number: 1,
      time: "2026-03-01T09:30:00.000Z",
      caller_line: "Hello",
      agent_lines: ["Hello. How can I help?"],
      ended: null,
      model: "anthropic:claude-haiku-5-5",
      agent_version: runtime.agentVersion,
      timings: first.body.details.timings,
      input_tokens: 40,
      output_tokens: 8,
      cost_usd: 0.00016,
      tool_calls: null,
      sources: null,
      filtered_sources: null,
      handoff_reason: null,
      handoff_summary: null,
      verified: null,
    },
    expect.objectContaining({
      id: 2,
      conversation_id: "conversation-1",
      turn_number: 2,
      caller_line: "When did I move?",
      agent_lines: ["You moved in March."],
      timings: second.body.details.timings,
    }),
  ]);
});

test("the SQLite file is in WAL mode", async () => {
  const runtime = await start(fakeLlm(["Hello."]));
  await runtime.turn("conversation-1", "Hello");

  const database = new DatabaseSync(runtime.sqliteFile, { readOnly: true });
  onTestFinished(() => database.close());

  expect(database.prepare("PRAGMA journal_mode").get()).toEqual({ journal_mode: "wal" });
});

test("a timing is read from the Turn record by its stage name", async () => {
  const runtime = await start(fakeLlm(["Hello."]));
  const answer = await runtime.turn("conversation-1", "Hello");

  const database = new DatabaseSync(runtime.sqliteFile, { readOnly: true });
  onTestFinished(() => database.close());

  expect(database.prepare("SELECT json_extract(timings, '$.total_ms') AS total_ms FROM turn_records").all()).toEqual([
    { total_ms: answer.body.details.timings.total_ms },
  ]);
});

test("for a model that is not on the price list, the Turn record's cost is empty, never 0", async () => {
  const runtime = await start(fakeLlm(["Hello."]), { definition: ON_AN_UNKNOWN_MODEL });

  await runtime.turn("conversation-1", "Hello");

  expect(turnRecords(runtime.sqliteFile)).toEqual([
    expect.objectContaining({ model: "anthropic:claude-not-on-the-list", input_tokens: 40, output_tokens: 8, cost_usd: null }),
  ]);
});

test("a turn that failed gets no Turn record, and the next turn takes its number", async () => {
  const llm = fakeLlm(["Hello."], refused(), ["Yes, I am still here."], ["Good morning."]);
  const runtime = await start(llm);

  await runtime.turn("conversation-1", "Hello");
  const failed = await runtime.turn("conversation-1", "My customer number is 1234");
  await runtime.turn("conversation-1", "Are you still there?");
  await runtime.turn("conversation-2", "Good morning");

  expect(failed.status).toBe(502);
  expect(
    turnRecords(runtime.sqliteFile).map((record) => [record.conversation_id, record.turn_number, record.caller_line]),
  ).toEqual([
    ["conversation-1", 1, "Hello"],
    ["conversation-1", 2, "Are you still there?"],
    ["conversation-2", 1, "Good morning"],
  ]);
});

const DAY = 24 * 60 * 60 * 1000;
const MARCH_1 = Date.parse("2026-03-01T09:30:00.000Z");

/** Start the runtime at each of the times in turn, on one SQLite file, and send one turn each time. */
async function oneTurnAtEachStart(times: number[], options: { turnRecordDays?: number } = {}) {
  const sqliteFile = join(throwawayFolder(), "runtime.sqlite");
  for (const time of times) {
    const runtime = await start(fakeLlm(["Hello."]), { sqliteFile, now: () => time, ...options });
    await runtime.turn("conversation-1", `Hello at ${new Date(time).toISOString()}`);
    await runtime.close();
  }
  return turnRecords(sqliteFile).map((record) => record.time);
}

test("at each start the runtime deletes the Turn records older than 30 days, and keeps the others", async () => {
  const kept = await oneTurnAtEachStart([MARCH_1, MARCH_1 + DAY + 1000, MARCH_1 + 30 * DAY + 1000]);

  // At the third start the first Turn record is older than 30 days and the second is not.
  expect(kept).toEqual(["2026-03-02T09:30:01.000Z", "2026-03-31T09:30:01.000Z"]);
});

test("how many days Turn records are kept is a setting", async () => {
  const kept = await oneTurnAtEachStart([MARCH_1, MARCH_1 + 6 * DAY, MARCH_1 + 7 * DAY + 1000], { turnRecordDays: 7 });

  expect(kept).toEqual(["2026-03-07T09:30:00.000Z", "2026-03-08T09:30:01.000Z"]);
});

test("unless a setting says otherwise, the SQLite file is .agentproof/runtime.sqlite in the folder the runtime is started from", async () => {
  const runtime = await start(fakeLlm(["Hello."]));
  await runtime.turn("conversation-1", "Hello");

  const startedFrom = dirname(dirname(join(runtime.sqliteFile)));
  expect(runtime.sqliteFile).toBe(join(startedFrom, ".agentproof", "runtime.sqlite"));
  expect(existsSync(join(startedFrom, "agents", "agent.md"))).toBe(true);
  expect(turnRecords(runtime.sqliteFile)).toHaveLength(1);
});

test("a SQLite file that cannot be opened stops the start with a message that names it", async () => {
  // The folder it should be in is a file.
  const started = start(fakeLlm(), { files: { "data": "Not a folder." }, sqliteFile: "data/runtime.sqlite" });

  await expect(started).rejects.toBeInstanceOf(CannotStart);
  await expect(started).rejects.toThrow(/^The SQLite file \S+\/data\/runtime\.sqlite cannot be opened: /);
});

test("the SQLite file is git-ignored where the runtime puts it, and so are the files SQLite keeps next to it", () => {
  const top = join(import.meta.dirname, "..", "..");
  const paths = [".agentproof/runtime.sqlite", "data/runtime.sqlite", "runtime.sqlite-wal", "runtime.sqlite-shm"];

  const ignored = spawnSync("git", ["check-ignore", ...paths], { cwd: top, encoding: "utf8" });

  expect(ignored.stdout.trim().split("\n")).toEqual(paths);
});
