// `POST /turn` on the runtime with the Fake LLM (Spec C1, decisions 9 and 10).
//
// Each test starts the runtime on an Agent definition in a throwaway folder, sends it what
// the harness would send, and reads the answers. No test calls an LLM.

import { expect, test } from "vitest";
import { problems } from "../src/contracts.ts";
import { fakeLlm, start } from "./helpers.ts";

test("a turn is answered with the agent's line, and the conversation goes on", async () => {
  const llm = fakeLlm(["Hello. How can I help?"]);
  const runtime = await start(llm);

  const answer = await runtime.turn("conversation-1", "Hello");

  expect(answer.status).toBe(200);
  expect(answer.body).toEqual({ messages: ["Hello. How can I help?"], ended: null });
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
