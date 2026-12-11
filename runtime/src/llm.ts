// LLM access through the Vercel AI SDK (ADR-0006; Spec C1, decision 9).
//
// A model is a `provider:model` name in the Agent definition. This module finds the
// model, makes one call that streams its answer, and says which failures are worth
// trying again.

import { anthropic } from "@ai-sdk/anthropic";
import { openai } from "@ai-sdk/openai";
import { APICallError, createProviderRegistry, streamText, type LanguageModel, type ModelMessage } from "ai";

/** Finds the LLM for a `provider:model` name. It throws a readable error when it cannot. */
export type LlmAccess = (model: string) => LanguageModel;

/** The providers this runtime version can reach, each with the environment variable of its API key. */
const PROVIDERS = {
  anthropic: { provider: anthropic, key: "ANTHROPIC_API_KEY" },
  openai: { provider: openai, key: "OPENAI_API_KEY" },
} as const;

/** LLM access for a shipped runtime: the real providers, with their API keys from the environment. */
export function providerLlm(environment: NodeJS.ProcessEnv): LlmAccess {
  // The one list of providers is PROVIDERS: the registry is built from it.
  const registry = createProviderRegistry(
    Object.fromEntries(Object.entries(PROVIDERS).map(([name, { provider }]) => [name, provider])),
  );
  return (model) => {
    const provider = model.slice(0, model.indexOf(":"));
    if (!(provider in PROVIDERS)) {
      const known = Object.keys(PROVIDERS).join(", ");
      throw new Error(`model: this runtime version cannot reach the provider "${provider}". It can reach: ${known}.`);
    }
    const { key } = PROVIDERS[provider as keyof typeof PROVIDERS];
    if (!environment[key]) {
      throw new Error(`model: ${model} needs an API key in the environment variable ${key}, and it is not set.`);
    }
    return registry.languageModel(model as `${string}:${string}`);
  };
}

/** The token usage the provider reported for one call. A number it did not report is absent. */
export type Usage = { inputTokens?: number; outputTokens?: number };

/**
 * Make one LLM call and hand out its answer piece by piece. Returns the usage when the
 * answer is complete. A failure is thrown as it came from the AI SDK; nothing is retried here.
 */
export async function* streamAnswer(call: {
  model: LanguageModel;
  prompt: string;
  conversation: ModelMessage[];
  timeLimitMs: number;
}): AsyncGenerator<string, Usage> {
  const result = streamText({
    model: call.model,
    instructions: call.prompt,
    messages: call.conversation,
    // The turn logic does the retries, so that it can count them and report them.
    maxRetries: 0,
    abortSignal: AbortSignal.timeout(call.timeLimitMs),
    // Failures come as parts of the stream. Without this the AI SDK also prints them.
    onError: () => {},
  });
  let usage: Usage = {};
  for await (const part of result.stream) {
    if (part.type === "text-delta") {
      if (part.text !== "") yield part.text;
    } else if (part.type === "error") {
      throw part.error;
    } else if (part.type === "abort") {
      throw new DOMException("The LLM call was stopped.", "TimeoutError");
    } else if (part.type === "finish") {
      const { inputTokens, outputTokens } = part.totalUsage;
      usage = {
        ...(inputTokens === undefined ? {} : { inputTokens }),
        ...(outputTokens === undefined ? {} : { outputTokens }),
      };
    }
  }
  return usage;
}

/**
 * Say why an LLM call failed, when the failure is one that may pass: the provider limits
 * requests, is overloaded or cannot be reached, or the call timed out. Returns nothing
 * for a failure that trying again will not fix, such as a wrong API key.
 */
export function temporaryFailure(error: unknown): string | undefined {
  if (error instanceof Error && (error.name === "TimeoutError" || error.name === "AbortError")) {
    return "the call timed out";
  }
  if (APICallError.isInstance(error)) {
    if (error.statusCode === 429) return "the provider limits requests";
    if (error.statusCode === 408 || error.statusCode === 504) return "the call timed out";
    if (error.statusCode !== undefined && error.statusCode >= 500) return "the provider is overloaded";
    if (error.isRetryable) return "the provider cannot be reached";
    return undefined;
  }
  // A failure the provider reports after the answer has begun, such as "overloaded".
  if (typeof error === "object" && error !== null && "isRetryable" in error && error.isRetryable === true) {
    return "the provider is overloaded";
  }
  return undefined;
}
