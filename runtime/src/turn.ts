// The turn logic: one caller line in, the agent's answer out as a stream of pieces
// (ADR-0003; Spec C1, decision 9). `POST /turn` collects the pieces into one message.
// Voice will read the same stream.

import type { LanguageModel } from "ai";
import type { Conversations, Ended, Line } from "./conversations.ts";
import { streamAnswer, temporaryFailure, type Usage } from "./llm.ts";
import { costOf, type Price } from "./prices.ts";
import type { TurnRecord } from "./turn-records.ts";

/** What a turn came to, known once its last piece has been handed out. */
export type TurnOutcome = {
  /** The agent's lines of this turn. */
  messages: string[];
  /** In C1 always `null`. */
  ended: Ended;
  /** The tokens the provider reported for this turn. A number it did not report is absent. */
  usage: Usage;
  /** The id of the model that answered, as the Agent definition names it. */
  model: string;
  /** In US dollars. Absent when the price is not known: an unknown cost is never 0. */
  cost?: number;
  /** Times in milliseconds, by stage name. `total_ms` is the whole turn. */
  timings: Record<string, number>;
};

export type Turn = {
  /** The agent's answer, piece by piece. A failed turn fails here. */
  pieces: AsyncIterable<string>;
  /** Settles when the pieces have been read to the end. A failed turn fails here too. */
  outcome: Promise<TurnOutcome>;
};

export type TurnLogic = (conversationId: string, callerLine: string) => Turn;

/** The conversation has ended, by Handoff or because it was completed. No turn is added to it. */
export class ConversationEnded extends Error {}

/** The LLM could not be reached for now, after every retry. Sending the turn again later may work. */
export class LlmUnavailable extends Error {}

/** The LLM call failed in a way that trying again does not fix. */
export class LlmFailed extends Error {}

function reasonOf(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

/** Build the turn logic from what it depends on: the LLM, the prompt, the stores and the limits. */
export function turnLogic(dependencies: {
  model: LanguageModel;
  /** The id of the model, as the Agent definition names it. */
  modelId: string;
  /** What the model costs. Absent when its price is not known. */
  price?: Price;
  /** The Agent version that answers. Every Turn record names it. */
  agentVersion: string;
  /** Stores the Turn record of a turn that was answered. */
  record: (record: TurnRecord) => void;
  /** The clock, in milliseconds since 1970. */
  now: () => number;
  /** The full prompt: Fixed prompt text, Skills' guidance, body of the Agent definition. */
  prompt: string;
  conversations: Conversations;
  /** How long to wait before each retry of a failed LLM call. Its length is the number of retries. */
  retryDelaysMs: number[];
  /** How long one LLM call may take. */
  llmTimeLimitMs: number;
}): TurnLogic {
  /** One LLM call with its retries. A call that has handed out a piece is not tried again. */
  async function* answer(conversation: Line[]): AsyncGenerator<string, Usage> {
    for (let attempt = 0; ; attempt++) {
      let started = false;
      try {
        const pieces = streamAnswer({
          model: dependencies.model,
          prompt: dependencies.prompt,
          conversation,
          timeLimitMs: dependencies.llmTimeLimitMs,
        });
        for (;;) {
          const next = await pieces.next();
          if (next.done) return next.value;
          started = true;
          yield next.value;
        }
      } catch (error) {
        const temporary = temporaryFailure(error);
        if (temporary === undefined) throw new LlmFailed(`The LLM call failed: ${reasonOf(error)}`);
        const delay = dependencies.retryDelaysMs[attempt];
        if (started || delay === undefined) {
          throw new LlmUnavailable(
            started
              ? `The LLM call failed part-way through the answer: ${temporary}. Send the turn again later.`
              : `The LLM did not answer after ${attempt + 1} tries: ${temporary}. Send the turn again later.`,
          );
        }
        await new Promise((resolve) => setTimeout(resolve, delay));
      }
    }
  }

  async function* run(conversationId: string, callerLine: string): AsyncGenerator<string, TurnOutcome> {
    const startedAt = performance.now();
    const conversation = dependencies.conversations.open(conversationId);
    const leave = await dependencies.conversations.enter(conversation);
    try {
      if (conversation.ended !== null) {
        throw new ConversationEnded(
          `The conversation ${JSON.stringify(conversationId)} has ended (${conversation.ended}). ` +
            "Start a new conversation under a new conversation_id.",
        );
      }
      const pieces = answer([...conversation.history, { role: "user", content: callerLine }]);
      let text = "";
      let usage: Usage;
      for (;;) {
        const next = await pieces.next();
        if (next.done) {
          usage = next.value;
          break;
        }
        text += next.value;
        yield next.value;
      }
      if (text.trim() === "") throw new LlmFailed("The LLM call failed: the LLM gave an empty answer.");
      const cost = costOf(usage, dependencies.price);
      const outcome: TurnOutcome = {
        messages: [text],
        ended: conversation.ended,
        usage,
        model: dependencies.modelId,
        ...(cost === undefined ? {} : { cost }),
        // The whole turn, with the wait behind an earlier turn of the same conversation.
        timings: { total_ms: Math.round(performance.now() - startedAt) },
      };
      // Stored before the turn is added, so a turn that could not be stored is a failed turn.
      dependencies.record({
        conversationId,
        turnNumber: conversation.history.length / 2 + 1,
        time: dependencies.now(),
        callerLine,
        agentLines: outcome.messages,
        ended: outcome.ended,
        model: outcome.model,
        agentVersion: dependencies.agentVersion,
        timings: outcome.timings,
        ...usage,
        ...(cost === undefined ? {} : { cost }),
      });
      // Only a whole turn is added: a failed turn leaves the conversation as it was.
      conversation.history.push({ role: "user", content: callerLine }, { role: "assistant", content: text });
      return outcome;
    } finally {
      leave();
    }
  }

  return (conversationId, callerLine) => {
    let settle!: (outcome: TurnOutcome) => void;
    let fail!: (error: unknown) => void;
    const outcome = new Promise<TurnOutcome>((resolve, reject) => ((settle = resolve), (fail = reject)));
    // Whoever reads the pieces sees the failure there, so nobody has to read it here.
    outcome.catch(() => {});

    async function* pieces(): AsyncGenerator<string, void> {
      try {
        const turn = run(conversationId, callerLine);
        for (;;) {
          const next = await turn.next();
          if (next.done) return settle(next.value);
          yield next.value;
        }
      } catch (error) {
        fail(error);
        throw error;
      }
    }
    return { pieces: pieces(), outcome };
  };
}
