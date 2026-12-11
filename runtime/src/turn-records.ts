// The Turn record store: one Turn record per turn, in the runtime's one SQLite file
// (ADR-0007; Spec C1, decision 11).
//
// Turn records hold whole conversations. For a team's own agent they may hold its
// customers' data, so the SQLite file is never kept in git.

import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { DatabaseSync, type StatementSync } from "node:sqlite";
import type { Ended } from "./conversations.ts";

/** What the runtime stores about one turn. */
export type TurnRecord = {
  conversationId: string;
  /** 1 for the first turn of a conversation. A failed turn gets no number and no Turn record. */
  turnNumber: number;
  /** When the turn was answered, in milliseconds since 1970. */
  time: number;
  callerLine: string;
  agentLines: string[];
  ended: Ended;
  /** The id of the model, as the Agent definition names it. */
  model: string;
  agentVersion: string;
  /** Times in milliseconds, by stage name. */
  timings: Record<string, number>;
  /** Absent when the provider did not report it. */
  inputTokens?: number;
  outputTokens?: number;
  /** In US dollars. Absent when the price is not known. */
  cost?: number;
};

// The lists and the timings are stored as JSON text. So a new stage of the timings, such
// as a voice stage, needs no new column and no new table, and SQLite's JSON functions
// can still read one: json_extract(timings, '$.total_ms').
//
// tool_calls, verified, handoff_reason and handoff_summary stay empty until C3, sources
// and filtered_sources until C4. Empty is NULL: nothing was recorded.
const TABLE = `
  CREATE TABLE IF NOT EXISTS turn_records (
    id INTEGER PRIMARY KEY,
    conversation_id TEXT NOT NULL,
    turn_number INTEGER NOT NULL,
    time TEXT NOT NULL,
    caller_line TEXT NOT NULL,
    agent_lines TEXT NOT NULL,
    ended TEXT,
    model TEXT NOT NULL,
    agent_version TEXT NOT NULL,
    timings TEXT NOT NULL,
    input_tokens INTEGER,
    output_tokens INTEGER,
    cost_usd REAL,
    tool_calls TEXT,
    sources TEXT,
    filtered_sources TEXT,
    handoff_reason TEXT,
    handoff_summary TEXT,
    verified INTEGER
  ) STRICT;
  CREATE INDEX IF NOT EXISTS turn_records_by_conversation ON turn_records (conversation_id, turn_number);
  CREATE INDEX IF NOT EXISTS turn_records_by_time ON turn_records (time);
`;

/** A time as it is stored: UTC text such as `2026-03-01T09:30:00.000Z`, which sorts by time. */
function stored(time: number): string {
  return new Date(time).toISOString();
}

export class TurnRecords {
  readonly #database: DatabaseSync;
  readonly #insert: StatementSync;

  /** Open the SQLite file, and make it and its folder when they do not exist yet. */
  constructor(file: string) {
    mkdirSync(dirname(file), { recursive: true });
    this.#database = new DatabaseSync(file);
    // WAL mode lets a Run's conversations write while someone reads the file (ADR-0007).
    // The mode is kept in the file. A write that meets another one waits for it.
    this.#database.exec("PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;");
    this.#database.exec(TABLE);
    this.#insert = this.#database.prepare(`
      INSERT INTO turn_records (
        conversation_id, turn_number, time, caller_line, agent_lines, ended, model,
        agent_version, timings, input_tokens, output_tokens, cost_usd
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);
  }

  write(record: TurnRecord): void {
    this.#insert.run(
      record.conversationId,
      record.turnNumber,
      stored(record.time),
      record.callerLine,
      JSON.stringify(record.agentLines),
      record.ended,
      record.model,
      record.agentVersion,
      JSON.stringify(record.timings),
      record.inputTokens ?? null,
      record.outputTokens ?? null,
      record.cost ?? null,
    );
  }

  /** Delete every Turn record of a turn answered before this time, in milliseconds since 1970. */
  deleteOlderThan(time: number): void {
    this.#database.prepare("DELETE FROM turn_records WHERE time < ?").run(stored(time));
  }

  close(): void {
    this.#database.close();
  }
}
