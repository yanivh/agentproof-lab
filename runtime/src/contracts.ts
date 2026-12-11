// Checks data against a contract and says what is wrong in plain words.
//
// A contract is one JSON Schema. `schemas/` at the top of the repository is the one
// source; the runtime carries a copy in `runtime/schemas/` (Spec C1, decisions 1 and 18).
//
// Each problem is one sentence that starts with the field, such as
// `skills.caller_verification.max_failures must be a whole number, got "two".`
// The sentences are worded as the harness words them (`harness/src/agentproof/contracts.py`),
// so an Agent engineer reads the same message from both.

import { readFileSync } from "node:fs";
import { Ajv2020, type ErrorObject, type ValidateFunction } from "ajv/dist/2020.js";

const SCHEMAS = new URL("../schemas/", import.meta.url);

type Step = string | number;

const validators = new Map<string, ValidateFunction>();

function validator(contract: string, part?: string): ValidateFunction {
  const key = `${contract}#${part ?? ""}`;
  let validate = validators.get(key);
  if (!validate) {
    let schema = JSON.parse(readFileSync(new URL(`${contract}/schema.json`, SCHEMAS), "utf8"));
    if (part !== undefined) {
      // The part keeps the whole schema's definitions, because it may refer to them.
      schema = { $schema: schema.$schema, $ref: `#/$defs/${part}`, $defs: schema.$defs };
    }
    // Not strict: each schema carries a top-level "version", which is not a JSON Schema keyword.
    validate = new Ajv2020({ strict: false, allErrors: true, verbose: true }).compile(schema);
    validators.set(key, validate);
  }
  return validate;
}

/**
 * Return one sentence per problem of `data` under the contract.
 *
 * `part` names one definition of the contract to check against in place of the whole,
 * such as the `request` of the Adapter contract.
 */
export function problems(contract: string, data: unknown, part?: string): string[] {
  const validate = validator(contract, part);
  if (validate(data)) return [];
  const sentences: string[] = [];
  for (const error of validate.errors ?? []) {
    const sentence = sentenceOf(error, data);
    if (sentence !== undefined && !sentences.includes(sentence)) sentences.push(sentence);
  }
  // A schema rule without a sentence of its own must still fail the file.
  return sentences.length > 0 ? sentences : ["the file does not match its contract."];
}

/** The steps from the top of the data to the value a JSON pointer names. */
function stepsOf(pointer: string, data: unknown): Step[] {
  const steps: Step[] = [];
  let value = data;
  for (const part of pointer.split("/").slice(1)) {
    const name = part.replaceAll("~1", "/").replaceAll("~0", "~");
    if (Array.isArray(value)) {
      steps.push(Number(name));
      value = value[Number(name)];
    } else {
      steps.push(name);
      value = (value as Record<string, unknown> | undefined)?.[name];
    }
  }
  return steps;
}

function fieldOf(steps: Step[]): string {
  let field = "";
  for (const step of steps) {
    if (typeof step === "number") field += `[${step}]`;
    else field += field ? `.${step}` : step;
  }
  return field;
}

const TYPE_WORDS: Record<string, string> = {
  string: "text",
  integer: "a whole number",
  number: "a number",
  boolean: "true or false",
  array: "a list",
  object: "an object",
  null: "empty",
};

// A pattern says little to a person, so each one a schema uses gets its own words.
const PATTERN_WORDS: Record<string, string> = {
  "^[a-z0-9-]+$": "may hold only small letters, digits and hyphens",
  "^[^:\\s]+:\\S+$": "must name a model as provider:model",
  "^[A-Za-z_][A-Za-z0-9_]*$": "must be the name of an environment variable",
  "^https?://\\S+$": "must be an HTTP address such as http://localhost:8080/mcp",
  "^[0-9]{4}-[0-9]{2}-[0-9]{2}$": "must be a date such as 2026-03-01",
  "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$":
    "must be a time in UTC such as 2026-12-10T09:30:00Z",
};

// A pattern that a value must not match. The value may hold a secret, so no sentence repeats it.
const FORBIDDEN_PATTERN_WORDS: Record<string, string> = {
  "^https?://([^/?#\\s]*@|\\S*[?#])":
    "must not hold a user name, a password, a query part or a fragment. " +
    "A secret goes in headers, which names the environment variable that holds it",
};

// What a user name, a password, a query part or a fragment is written with. A value that should
// be an address and holds one of them is not repeated either.
const MAY_HOLD_A_SECRET = /[@?#]/;
const ADDRESS_PATTERN = "^https?://\\S+$";

/** Say what was found. A hidden value is named by its type only. */
function got(value: unknown, hidden = false): string {
  if (value === null || value === undefined) return "nothing";
  if (typeof value === "boolean") return hidden ? "true or false" : String(value);
  if (typeof value === "string") {
    if (hidden) return "text";
    return JSON.stringify(value.length <= 60 ? value : value.slice(0, 57) + "...");
  }
  if (typeof value === "number") return hidden ? "a number" : String(value);
  return Array.isArray(value) ? "a list" : "an object";
}

function oneOf(words: string[]): string {
  return words.length === 1 ? words[0]! : `${words.slice(0, -1).join(", ")} or ${words.at(-1)}`;
}

function has(value: unknown, name: string): boolean {
  return typeof value === "object" && value !== null && !Array.isArray(value) && name in value;
}

/** Turn one schema error into a sentence of the form `<field> <reason>.` */
function sentenceOf(error: ErrorObject, data: unknown): string | undefined {
  const { keyword, params, data: value } = error;
  // What the schema asks for at this point. Its shape depends on the keyword.
  const wanted: any = error.schema;
  // The errors inside a branch of oneOf or anyOf, and the "if" that only says its "then"
  // failed, repeat what another error says better.
  if (/\/(oneOf|anyOf)\/\d+\//.test(error.schemaPath) || keyword === "if" || keyword === "propertyNames") {
    return undefined;
  }

  let steps = stepsOf(error.instancePath, data);
  // Whatever stands under `headers` may be a secret written there by mistake, so it is
  // never repeated in a message (roadmap decision D5).
  const hidden = steps.includes("headers");
  // An error on a name in a map points at the map, and names the name beside it.
  if (error.propertyName !== undefined) steps = [...steps, error.propertyName];
  const field = fieldOf(steps) || "the file";
  let found = got(value, hidden);

  if (keyword === "required") return `${fieldOf([...steps, params.missingProperty])} is missing.`;
  if (keyword === "dependentRequired") {
    return `${fieldOf([...steps, params.missingProperty])} is missing. It is needed with ${params.property}.`;
  }
  if (keyword === "not" && Array.isArray(wanted?.required) && Object.keys(wanted).length === 1) {
    // Fields the schema forbids under a condition, such as the `result` of a refused Tool
    // call. The value is not repeated: it could be account data.
    return (wanted.required as string[])
      .filter((name) => has(value, name))
      .map((name) => `${fieldOf([...steps, name])} must be left out.`)
      .join(" ");
  }

  if (keyword === "not" && typeof wanted?.pattern === "string" && wanted.pattern in FORBIDDEN_PATTERN_WORDS) {
    return `${field} ${FORBIDDEN_PATTERN_WORDS[wanted.pattern]}.`;
  }

  let reason: string;
  if (keyword === "type") {
    const kinds: string[] = Array.isArray(wanted) ? wanted : [wanted];
    // Where an object or a list is wanted, what was found is named by its type only.
    if (kinds.every((kind) => kind === "object" || kind === "array")) found = got(value, true);
    reason = `must be ${oneOf(kinds.map((kind) => TYPE_WORDS[kind] ?? kind))}, got ${found}`;
  } else if (keyword === "enum") {
    const allowed = (wanted as unknown[]).map((item) => (item === null ? "empty" : JSON.stringify(item)));
    reason = `must be ${oneOf(allowed)}, got ${found}`;
  } else if (keyword === "const") {
    reason = `must be ${JSON.stringify(wanted)}, got ${found}`;
  } else if (keyword === "pattern") {
    if (wanted === ADDRESS_PATTERN && typeof value === "string" && MAY_HOLD_A_SECRET.test(value)) found = got(value, true);
    reason = `${PATTERN_WORDS[wanted] ?? `must match the pattern ${wanted}`}, got ${found}`;
  } else if (["minLength", "minItems", "minProperties"].includes(keyword) && wanted === 1) {
    reason = "must not be empty";
  } else if (keyword === "minItems") {
    reason = `must hold at least ${wanted} entries`;
  } else if (keyword === "minimum") {
    reason = `must be ${wanted} or more, got ${found}`;
  } else if (keyword === "exclusiveMinimum") {
    reason = `must be more than ${wanted}, got ${found}`;
  } else if (keyword === "maximum") {
    reason = `must be ${wanted} or less, got ${found}`;
  } else if (keyword === "oneOf" && isChoiceOfFields(wanted)) {
    const names = wanted.flatMap((branch) => branch.required);
    const present = names.filter((name) => has(value, name));
    reason = `must hold exactly one of ${oneOf(names)}, got ${present.join(" and ") || "none of them"}`;
  } else if (hidden) {
    reason = `is not valid, got ${found}`;
  } else {
    reason = error.message ?? "is not valid";
  }
  return `${field} ${reason}.`;
}

function isChoiceOfFields(wanted: unknown): wanted is { required: string[] }[] {
  return (
    Array.isArray(wanted) &&
    wanted.every((branch) => Object.keys(branch).length === 1 && Array.isArray(branch.required))
  );
}
