// The price list that ships with the runtime (Spec C1, decision 11): model id to price
// per million input and output tokens, in US dollars. The cost of a turn comes from it.
//
// The list is kept up to date by hand. A model that is not on it has no known price:
// its cost is left out, never reported as 0, and the runtime says so once at start.

import type { Usage } from "./llm.ts";

/** What one model costs, in US dollars per million tokens. */
export type Price = { input: number; output: number };

/** Model id, as `provider:model` in the Agent definition, to its price. */
export type PriceList = Record<string, Price>;

/**
 * Anthropic's prices for its own API, as listed on 2026-11-03. Claude Haiku 5.5 costs
 * more for a prompt above 100,000 tokens; the list holds the price below that.
 */
export const PRICES: PriceList = {
  "anthropic:claude-fable-5-2": { input: 8, output: 40 },
  "anthropic:claude-opus-5-5": { input: 4, output: 20 },
  "anthropic:claude-opus-5": { input: 5, output: 25 },
  "anthropic:claude-sonnet-5-5": { input: 2, output: 10 },
  "anthropic:claude-sonnet-5": { input: 2, output: 10 },
  "anthropic:claude-sonnet-4-6": { input: 3, output: 15 },
  "anthropic:claude-haiku-5-5": { input: 0.1, output: 0.5 },
  "anthropic:claude-haiku-4-5": { input: 1, output: 5 },
};

/**
 * The cost of one turn in US dollars. Nothing when the price is not known, or when the
 * provider did not report the tokens: an unknown cost is never 0.
 */
export function costOf(usage: Usage, price: Price | undefined): number | undefined {
  if (price === undefined || usage.inputTokens === undefined || usage.outputTokens === undefined) return undefined;
  return (usage.inputTokens * price.input + usage.outputTokens * price.output) / 1_000_000;
}
