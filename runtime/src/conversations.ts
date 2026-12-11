// Keeps each conversation's state and history in memory, by `conversation_id`
// (ADR-0004; Spec C1, decision 10).

/** One caller line (`user`) or one of the agent's lines (`assistant`), as the LLM is sent it. */
export type Line = { role: "user" | "assistant"; content: string };

/** How a conversation ended, as the Adapter contract names it. `null` while it goes on. */
export type Ended = null | "handoff" | "completed";

export type Conversation = {
  /** The caller lines and the agent's lines so far, in order. */
  history: Line[];
  /** In C1 it never changes; C3 sets it. */
  ended: Ended;
  lastActiveAt: number;
  /** Settles when the turn that is running, and every turn waiting behind it, is over. */
  busy: Promise<void>;
};

const IDLE_LIMIT_MS = 30 * 60 * 1000;

export class Conversations {
  readonly #byId = new Map<string, Conversation>();
  readonly #now: () => number;

  constructor(now: () => number) {
    this.#now = now;
  }

  /** The conversation with this id. An id that is not known, or was dropped, starts a new one. */
  open(id: string): Conversation {
    this.#dropIdle();
    let conversation = this.#byId.get(id);
    if (!conversation) {
      conversation = { history: [], ended: null, lastActiveAt: this.#now(), busy: Promise.resolve() };
      this.#byId.set(id, conversation);
    }
    return conversation;
  }

  /**
   * Wait for this conversation's turn. Turns of the same conversation run one after the
   * other, so two requests at once cannot mix up its history. Call the function that is
   * returned when the turn is over.
   */
  async enter(conversation: Conversation): Promise<() => void> {
    const before = conversation.busy;
    let done!: () => void;
    conversation.busy = new Promise((resolve) => (done = resolve));
    await before;
    conversation.lastActiveAt = this.#now();
    return () => {
      conversation.lastActiveAt = this.#now();
      done();
    };
  }

  #dropIdle(): void {
    const now = this.#now();
    for (const [id, conversation] of this.#byId) {
      if (now - conversation.lastActiveAt >= IDLE_LIMIT_MS) this.#byId.delete(id);
    }
  }
}
