// The details every `/turn` answer reports, and the Turn records in the SQLite file
// (Spec C1, decisions 8 and 11; criterion 7).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, sends turns
// with the Fake LLM, then reads the answers and the SQLite file. The Fake LLM reports 40
// input tokens and 8 output tokens for every call.

import { expect, test } from "vitest";
import { problems } from "../src/contracts.ts";
import { fakeLlm, SKELETON, start } from "./helpers.ts";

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
