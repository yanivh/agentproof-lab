// `POST /turn` on the runtime with the Fake LLM (Spec C1, decisions 9 and 10).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, sends it what
// the harness would send, and reads the answers. No test calls an LLM.

import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, test } from "vitest";
import { problems } from "../src/contracts.ts";
import { LLM_TIME_LIMIT_MS, LONGEST_LLM_WAIT_MS, RETRY_DELAYS_MS } from "../src/runtime.ts";
import { fakeLlm, overloaded, refused, start, tooManyRequests } from "./helpers.ts";

test("a turn is answered with the agent's line, and the conversation goes on", async () => {
  const llm = fakeLlm(["Hello. How can I help?"]);
  const runtime = await start(llm);

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(answer.status).toBe(200);
  expect(answer.body).toEqual({
    messages: ["Hello. How can I help?"],
    ended: null,
    agent_version: runtime.agentVersion,
    details: expect.any(Object),
  });
});

test("the answer passes the Adapter contract", async () => {
  const runtime = await start(fakeLlm(["Hello."]));

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(problems("adapter", answer.body, "answer")).toEqual([]);
});

test("the LLM is the model named in the Agent definition, and gets the caller line", async () => {
  const llm = fakeLlm(["Hello."]);
  const runtime = await start(llm);

  await runtime.turn("conversation-1", "Hello, are you a person?");

  expect(llm.askedFor).toEqual(["anthropic:claude-haiku-5-5"]);
  expect(llm.calls).toHaveLength(1);
  expect(llm.calls[0]!.conversation).toEqual([{ role: "user", text: "Hello, are you a person?" }]);
});

test("a request field the runtime does not know is ignored", async () => {
  const runtime = await start(fakeLlm(["Hello."]));

  const answer = await runtime.turn("conversation-1", "Hello", { as_of: "2027-03-01", mood: "calm" });

  expect(answer.status).toBe(200);
  expect(answer.body.messages).toEqual(["Hello."]);
});

test("a request without its caller line is refused with the field named, and the LLM is not called", async () => {
  const llm = fakeLlm();
  const runtime = await start(llm);

  const answer = await runtime.post(JSON.stringify({ conversation_id: "conversation-1" }));

  expect(answer.status).toBe(400);
  expect(answer.body).toEqual({ error: "The request is not valid: text is missing." });
  expect(llm.calls).toEqual([]);
});

test("a request that is not JSON is refused", async () => {
  const runtime = await start(fakeLlm());

  const answer = await runtime.post("Hello");

  expect(answer.status).toBe(400);
  expect(answer.body.error).toMatch(/^The request is not valid JSON/);
});

test("an address other than POST /turn is not found", async () => {
  const runtime = await start(fakeLlm());

  const response = await fetch(`${runtime.address}/turn`);

  expect(response.status).toBe(404);
  expect(await response.json()).toEqual({ error: "The Agent runtime answers POST /turn only." });
});

test("an id the runtime has not seen starts a new conversation, and the same id continues it with its history", async () => {
  const llm = fakeLlm(["Hello."], ["You moved in March."], ["Hello, stranger."]);
  const runtime = await start(llm);

  await runtime.turn("conversation-1", "Hello");
  await runtime.turn("conversation-1", "When did I move?");
  await runtime.turn("conversation-2", "Good morning");

  expect(llm.calls[1]!.conversation).toEqual([
    { role: "user", text: "Hello" },
    { role: "assistant", text: "Hello." },
    { role: "user", text: "When did I move?" },
  ]);
  expect(llm.calls[2]!.conversation).toEqual([{ role: "user", text: "Good morning" }]);
});

test("a conversation that has been idle for 30 minutes is dropped", async () => {
  const minutes = 60 * 1000;
  let now = 0;
  const llm = fakeLlm(["One."], ["Two."], ["Three."]);
  const runtime = await start(llm, { now: () => now });

  await runtime.turn("conversation-1", "First line");
  now = 29 * minutes;
  await runtime.turn("conversation-1", "Second line");
  now = 59 * minutes;
  await runtime.turn("conversation-1", "Third line");

  // After 29 minutes the history is still there. 30 minutes after the second turn it is gone.
  expect(llm.calls[1]!.conversation).toHaveLength(3);
  expect(llm.calls[2]!.conversation).toEqual([{ role: "user", text: "Third line" }]);
});

test("the turn logic hands out its answer in more than one piece when the LLM does", async () => {
  const runtime = await start(fakeLlm(["I am an AI, ", "not a person. ", "How can I help?"]));

  const turn = runtime.turnLogic("conversation-1", "Are you a person?");
  const pieces: string[] = [];
  for await (const piece of turn.pieces) pieces.push(piece);

  expect(pieces).toEqual(["I am an AI, ", "not a person. ", "How can I help?"]);
  expect(await turn.outcome).toMatchObject({
    messages: ["I am an AI, not a person. How can I help?"],
    ended: null,
  });
});

test("POST /turn returns an answer that came in pieces as one message", async () => {
  const runtime = await start(fakeLlm(["I am an AI, ", "not a person. ", "How can I help?"]));

  const answer = await runtime.turn("conversation-1", "Are you a person?");

  expect(answer.body.messages).toEqual(["I am an AI, not a person. How can I help?"]);
});

test("when the LLM fails twice with too many requests and then answers, the turn succeeds", async () => {
  const llm = fakeLlm(tooManyRequests(), tooManyRequests(), ["Hello."]);
  const runtime = await start(llm);

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(answer.status).toBe(200);
  expect(answer.body.messages).toEqual(["Hello."]);
  expect(llm.calls).toHaveLength(3);
});

test("an overloaded provider and a call that times out are tried again too", async () => {
  const llm = fakeLlm(overloaded(), "never answers", ["Hello."]);
  const runtime = await start(llm, { llmTimeLimitMs: 50 });

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(answer.status).toBe(200);
  expect(answer.body.messages).toEqual(["Hello."]);
});

test("when the LLM keeps failing, the turn is tried again 3 times and then answered with status 503", async () => {
  const llm = fakeLlm(tooManyRequests(), tooManyRequests(), tooManyRequests(), tooManyRequests(), ["Hello."]);
  const runtime = await start(llm);

  const answer = await runtime.turn("conversation-1", "My customer number is 1234");

  expect(answer.status).toBe(503);
  expect(answer.body).toEqual({
    error: "The LLM did not answer after 4 tries: the provider limits requests. Send the turn again later.",
  });
  expect(llm.calls).toHaveLength(4);
});

test("the 503 of an LLM that keeps timing out arrives well inside the time the harness waits for a turn", () => {
  // The harness's side of the bargain, from the contract both sides read.
  const configuration = JSON.parse(
    readFileSync(join(import.meta.dirname, "..", "schemas", "harness-configuration", "schema.json"), "utf8"),
  );
  const harnessWaitsMs = configuration.properties.turn_time_limit_seconds.default * 1000;
  expect(harnessWaitsMs).toBe(120_000);

  // Decision 9: up to 3 retries, so 4 tries, each to its time limit, and the 3 waits between them.
  expect(RETRY_DELAYS_MS).toHaveLength(3);
  expect(LONGEST_LLM_WAIT_MS).toBe(4 * LLM_TIME_LIMIT_MS + RETRY_DELAYS_MS[0]! + RETRY_DELAYS_MS[1]! + RETRY_DELAYS_MS[2]!);
  // Room to spare for the network and for a turn that waits behind another of its conversation.
  expect(LONGEST_LLM_WAIT_MS).toBeLessThanOrEqual(harnessWaitsMs - 15_000);
});

test("a turn that failed leaves the conversation unchanged", async () => {
  const llm = fakeLlm(
    ["Hello."],
    tooManyRequests(),
    tooManyRequests(),
    tooManyRequests(),
    tooManyRequests(),
    ["Yes, I am still here."],
  );
  const runtime = await start(llm);

  await runtime.turn("conversation-1", "Hello");
  const failed = await runtime.turn("conversation-1", "My customer number is 1234");
  const next = await runtime.turn("conversation-1", "Are you still there?");

  expect(failed.status).toBe(503);
  expect(next.status).toBe(200);
  expect(llm.calls.at(-1)!.conversation).toEqual([
    { role: "user", text: "Hello" },
    { role: "assistant", text: "Hello." },
    { role: "user", text: "Are you still there?" },
  ]);
});

test("a failure that trying again does not fix is not tried again, and the conversation is unchanged", async () => {
  const llm = fakeLlm(refused(), ["Hello."]);
  const runtime = await start(llm);

  const failed = await runtime.turn("conversation-1", "Hello");
  const next = await runtime.turn("conversation-1", "Hello again");

  expect(failed.status).toBe(502);
  expect(failed.body).toEqual({ error: "The LLM call failed: Invalid API key" });
  expect(llm.calls).toHaveLength(2);
  expect(llm.calls[1]!.conversation).toEqual([{ role: "user", text: "Hello again" }]);
});

test("two turns of one conversation sent at once are answered one after the other", async () => {
  const llm = fakeLlm({ pieces: ["One."], afterMs: 50 }, ["Two."]);
  const runtime = await start(llm);

  const answers = await Promise.all([
    runtime.turn("conversation-1", "First line"),
    runtime.turn("conversation-1", "Second line"),
  ]);

  expect(answers.map((answer) => answer.status)).toEqual([200, 200]);
  expect(llm.calls[1]!.conversation).toEqual([
    { role: "user", text: "First line" },
    { role: "assistant", text: "One." },
    { role: "user", text: "Second line" },
  ]);
});
