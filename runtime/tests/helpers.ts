// What every test of the runtime shares: a throwaway folder with an Agent definition, a
// Fake LLM, and a runtime started on both (Spec C1, decision 14 and "Testing Decisions").

import { mkdirSync, mkdtempSync, realpathSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join } from "node:path";
import { DatabaseSync } from "node:sqlite";
import { APICallError, type LanguageModel } from "ai";
import { MockLanguageModelV4 } from "ai/test";
import { onTestFinished } from "vitest";
import { startRuntime, type Runtime, type RuntimeOptions } from "../src/runtime.ts";

export const SKELETON = `---
name: skeleton
description: A small agent with no Skills and no Tools.
model: anthropic:claude-haiku-5-5
languages: [en]
---

You help the callers of a fictional company. Keep your answers short.
`;

/** A new folder that is removed when the test ends. `files` maps a path in it to the file's text. */
export function throwawayFolder(files: Record<string, string> = {}): string {
  // The real path, because a command started in the folder names it that way.
  const folder = realpathSync(mkdtempSync(join(tmpdir(), "agentproof-runtime-")));
  onTestFinished(() => rmSync(folder, { recursive: true, force: true }));
  for (const [path, text] of Object.entries(files)) {
    mkdirSync(dirname(join(folder, path)), { recursive: true });
    writeFileSync(join(folder, path), text);
  }
  return folder;
}

/**
 * One step of the Fake LLM's script: the pieces of one answer, the same after a wait, a
 * failure, or a call that never answers.
 */
export type Step = string[] | { pieces: string[]; afterMs: number } | Error | "never answers";

/** What the Fake LLM was sent in one call. */
export type FakeLlmCall = {
  /** The prompt: the text that tells the LLM how to behave. */
  prompt: string;
  /** The conversation so far, ending with the caller line of this turn. */
  conversation: { role: string; text: string }[];
  /** The names of the Tools the LLM was offered. */
  tools: string[];
};

export type FakeLlm = {
  /** Hand this to the runtime in place of LLM access. */
  access: (model: string) => LanguageModel;
  /** The models the runtime asked for, by the name in the Agent definition. */
  askedFor: string[];
  calls: FakeLlmCall[];
};

/**
 * A stand-in for the LLM that follows a script, one step per call. A call after the
 * script has run out fails the test.
 */
export function fakeLlm(...script: Step[]): FakeLlm {
  const calls: FakeLlmCall[] = [];
  const askedFor: string[] = [];
  const steps = [...script];

  const model = new MockLanguageModelV4({
    provider: "fake",
    modelId: "fake-llm",
    doStream: async (options) => {
      let prompt = "";
      const conversation: FakeLlmCall["conversation"] = [];
      for (const message of options.prompt) {
        if (message.role === "system") prompt += message.content;
        else {
          const text = message.content.map((part) => (part.type === "text" ? part.text : "")).join("");
          conversation.push({ role: message.role, text });
        }
      }
      calls.push({ prompt, conversation, tools: (options.tools ?? []).map((tool) => tool.name) });

      const step = steps.shift();
      if (step === undefined) throw new Error("The Fake LLM was called more often than its script has steps.");
      if (step instanceof Error) throw step;
      if (step === "never answers") {
        return new Promise((_, reject) => {
          options.abortSignal?.addEventListener("abort", () => reject(options.abortSignal?.reason));
        });
      }
      const pieces = Array.isArray(step) ? step : step.pieces;
      if (!Array.isArray(step)) await new Promise((resolve) => setTimeout(resolve, step.afterMs));
      return {
        stream: new ReadableStream({
          start(controller) {
            controller.enqueue({ type: "text-start", id: "1" });
            for (const piece of pieces) controller.enqueue({ type: "text-delta", id: "1", delta: piece });
            controller.enqueue({ type: "text-end", id: "1" });
            controller.enqueue({
              type: "finish",
              finishReason: { unified: "stop", raw: undefined },
              usage: {
                inputTokens: { total: 40, noCache: 40, cacheRead: undefined, cacheWrite: undefined },
                outputTokens: { total: 8, text: 8, reasoning: undefined },
              },
            });
            controller.close();
          },
        }),
      };
    },
  });

  return {
    access: (name) => {
      askedFor.push(name);
      return model;
    },
    askedFor,
    calls,
  };
}

function providerFailure(statusCode: number, message: string): Error {
  return new APICallError({ message, statusCode, url: "https://llm.invalid/", requestBodyValues: {} });
}

/** The provider limits requests. */
export const tooManyRequests = () => providerFailure(429, "Too many requests");
/** The provider is overloaded. */
export const overloaded = () => providerFailure(529, "Overloaded");
/** The provider refuses the call for good, as with a wrong API key. */
export const refused = () => providerFailure(401, "Invalid API key");

/**
 * Read every Turn record from a runtime's SQLite file, oldest first, as someone would who
 * opens the file with any SQLite tool. The columns that hold JSON are parsed.
 */
export function turnRecords(sqliteFile: string): Record<string, unknown>[] {
  const database = new DatabaseSync(sqliteFile, { readOnly: true });
  try {
    return database
      .prepare("SELECT * FROM turn_records ORDER BY id")
      .all()
      .map((row) => {
        const record: Record<string, unknown> = { ...row };
        for (const column of ["agent_lines", "timings", "tool_calls", "sources", "filtered_sources"]) {
          if (typeof record[column] === "string") record[column] = JSON.parse(record[column]);
        }
        return record;
      });
  } finally {
    database.close();
  }
}

export type Started = Omit<Runtime, "turn"> & {
  /** The turn logic itself, which hands out an answer piece by piece. */
  turnLogic: Runtime["turn"];
  /** Every line the runtime printed at start. */
  printed: string[];
  /** Send one caller line to `POST /turn`. `extra` adds fields to the request. */
  turn: (conversationId: string, text: string, extra?: object) => Promise<{ status: number; body: any }>;
  /** Send any body to `POST /turn`. */
  post: (body: string) => Promise<{ status: number; body: any }>;
};

/**
 * Start the runtime on an Agent definition in a throwaway folder, with the Fake LLM.
 * It is stopped when the test ends.
 */
export async function start(
  llm: FakeLlm,
  options: Partial<RuntimeOptions> & { definition?: string; files?: Record<string, string> } = {},
): Promise<Started> {
  const { definition = SKELETON, files = {}, ...rest } = options;
  const folder = throwawayFolder({ "agents/agent.md": definition, ...files });
  const printed: string[] = [];
  const runtime = await startRuntime({
    agentDefinition: "agents/agent.md",
    folder,
    llm: llm.access,
    print: (line) => printed.push(line),
    port: 0,
    retryDelaysMs: [0, 0, 0],
    ...rest,
  });
  onTestFinished(() => runtime.close());

  const post = async (body: string) => {
    const response = await fetch(`${runtime.address}/turn`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Agentproof-Adapter": "0" },
      body,
    });
    return { status: response.status, body: await response.json() };
  };
  return {
    address: runtime.address,
    agent: runtime.agent,
    agentVersion: runtime.agentVersion,
    tools: runtime.tools,
    sqliteFile: runtime.sqliteFile,
    close: runtime.close,
    turnLogic: runtime.turn,
    printed,
    post,
    turn: (conversationId, text, extra = {}) =>
      post(JSON.stringify({ conversation_id: conversationId, text, ...extra })),
  };
}
