// Reads YAML the way the harness's Python reader does (Spec C1, decision 1).
//
// The runtime and the harness read the same files in two languages and must agree on
// every value. Both follow the YAML 1.2 core schema: a date such as 2026-03-01 and the
// words no, on, yes and off stay plain text, and only true and false are booleans. Both
// refuse a key that is written twice in one map. The harness's half is
// `harness/src/agentproof/plain_yaml.py`.

import { isScalar, LineCounter, parseDocument, visit } from "yaml";

/** The text is not YAML. The message says where and why. */
export class NotYaml extends Error {}

/** Return the data of one YAML document. An empty document is an empty map. */
export function readYaml(text: string): unknown {
  const lineCounter = new LineCounter();
  // Keys are compared here and not by the library, so that the message can name the key.
  const document = parseDocument(text, { lineCounter, uniqueKeys: false, prettyErrors: false });

  const at = (offset: number) => {
    const { line, col } = lineCounter.linePos(offset);
    return `line ${line}, column ${col}`;
  };

  const error = document.errors[0];
  if (error) throw new NotYaml(`${at(error.pos[0])}: ${error.message}`);

  visit(document, {
    Map(_, map) {
      const seen = new Set<unknown>();
      for (const { key } of map.items) {
        if (!isScalar(key)) continue;
        if (seen.has(key.value)) {
          throw new NotYaml(`${at(key.range?.[0] ?? 0)}: the key ${JSON.stringify(key.value)} is written twice`);
        }
        seen.add(key.value);
      }
    },
  });

  const data: unknown = document.toJS();
  return data === null || data === undefined ? {} : data;
}
