"""Checks data against a contract and says what is wrong in plain words.

A contract is one JSON Schema. `schemas/` at the top of the repository is the one
source; the package carries a copy in `agentproof/schemas/`, because the harness is
installed from its own folder (Spec C1, decisions 1 and 18).

Each problem is one sentence that starts with the field, such as
`use_cases[0].id may hold only small letters, digits and hyphens, got "Bill_1".`
"""

import json
from functools import cache
from importlib import resources

from jsonschema import Draft202012Validator


@cache
def _validator(contract, part=None):
    file = resources.files("agentproof").joinpath("schemas", contract, "schema.json")
    schema = json.loads(file.read_text(encoding="utf-8"))
    if part is not None:
        # The part keeps the whole schema's definitions, because it may refer to them.
        schema = {"$schema": schema["$schema"], "$ref": f"#/$defs/{part}", "$defs": schema["$defs"]}
    return Draft202012Validator(schema)


def problems(contract, data, part=None):
    """Return one sentence per problem of `data` under the contract, in file order.

    `part` names one definition of the contract to check against in place of the
    whole, such as the `answer` of the Adapter contract.
    """
    errors = sorted(_validator(contract, part).iter_errors(data), key=_position)
    sentences = []
    for error in errors:
        for sentence in _sentences(error):
            if sentence not in sentences:
                sentences.append(sentence)
    return sentences


def _position(error):
    return [(isinstance(step, int), step if isinstance(step, int) else 0, str(step)) for step in error.absolute_path]


def _field(steps):
    field = ""
    for step in steps:
        if isinstance(step, int):
            field += f"[{step}]"
        else:
            field += f".{step}" if field else str(step)
    return field


_TYPE_WORDS = {
    "string": "text",
    "integer": "a whole number",
    "number": "a number",
    "boolean": "true or false",
    "array": "a list",
    "object": "an object",
    "null": "empty",
}

# A pattern says little to a person, so each one a schema uses gets its own words.
_PATTERN_WORDS = {
    "^[a-z0-9-]+$": "may hold only small letters, digits and hyphens",
    "^[^:\\s]+:\\S+$": "must name a model as provider:model",
    "^[A-Za-z_][A-Za-z0-9_]*$": "must be the name of an environment variable",
    "^https?://\\S+$": "must be an HTTP address such as http://localhost:8080/mcp",
    "^[0-9]{4}-[0-9]{2}-[0-9]{2}$": "must be a date such as 2026-03-01",
    "^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(\\.[0-9]+)?Z$": (
        "must be a time in UTC such as 2026-12-10T09:30:00Z"
    ),
}

# A pattern that a value must not match. The value may hold a secret, so no sentence repeats it.
_FORBIDDEN_PATTERN_WORDS = {
    "^https?://([^/?#\\s]*@|\\S*[?#])": (
        "must not hold a user name, a password, a query part or a fragment. "
        "A secret goes in headers, which names the environment variable that holds it"
    ),
}

# What a user name, a password, a query part or a fragment is written with. A value that should
# be an address and holds one of them is not repeated either.
_MAY_HOLD_A_SECRET = ("@", "?", "#")
_ADDRESS_PATTERN = "^https?://\\S+$"


def _got(value, hidden=False):
    """Say what was found. A hidden value is named by its type only."""
    if value is None:
        return "nothing"
    if isinstance(value, bool):
        return "true or false" if hidden else "true" if value else "false"
    if isinstance(value, str):
        if hidden:
            return "text"
        shown = value if len(value) <= 60 else value[:57] + "..."
        return json.dumps(shown, ensure_ascii=False)
    if isinstance(value, (int, float)):
        return "a number" if hidden else repr(value)
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "an object"
    # Not a JSON value at all, such as a date from a YAML reader that guesses types.
    return f"a {type(value).__name__}"


def _one_of(words):
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


def _sentences(error):
    """Turn one jsonschema error into sentences of the form `<field> <reason>.`"""
    steps = list(error.absolute_path)
    field = _field(steps) or "the file"
    rule, wanted, value = error.validator, error.validator_value, error.instance
    # Whatever stands under `headers` may be a secret written there by mistake,
    # so it is never repeated in a message (roadmap decision D5).
    got = _got(value, hidden="headers" in steps)

    if "propertyNames" in error.absolute_schema_path:
        # The value is a name in a map, and the path ends at the map.
        field = _field([*steps, value])

    if rule == "not" and set(wanted) == {"required"}:
        # Fields the schema forbids under a condition, such as the `result` of a refused
        # Tool call. The value is not repeated: it could be account data.
        return [f"{_field([*steps, name])} must be left out." for name in wanted["required"] if name in value]
    if rule == "not" and wanted.get("pattern") in _FORBIDDEN_PATTERN_WORDS:
        return [f"{field} {_FORBIDDEN_PATTERN_WORDS[wanted['pattern']]}."]
    if rule == "required":
        return [f"{_field([*steps, name])} is missing." for name in wanted if name not in value]
    if rule == "dependentRequired":
        return [
            f"{_field([*steps, name])} is missing. It is needed with {trigger}."
            for trigger, names in wanted.items()
            if trigger in value
            for name in names
            if name not in value
        ]
    if rule == "type":
        kinds = [wanted] if isinstance(wanted, str) else wanted
        if set(kinds) <= {"object", "array"}:
            # Where an object or a list is wanted, what was found is named by its type only.
            got = _got(value, hidden=True)
        reason = f"must be {_one_of([_TYPE_WORDS[kind] for kind in kinds])}, got {got}"
    elif rule == "enum":
        allowed = ["empty" if item is None else json.dumps(item, ensure_ascii=False) for item in wanted]
        reason = f"must be {_one_of(allowed)}, got {got}"
    elif rule == "const":
        reason = f"must be {json.dumps(wanted)}, got {got}"
    elif rule == "pattern":
        words = _PATTERN_WORDS.get(wanted, f"must match the pattern {wanted}")
        if wanted == _ADDRESS_PATTERN and any(mark in value for mark in _MAY_HOLD_A_SECRET):
            got = _got(value, hidden=True)
        reason = f"{words}, got {got}"
    elif rule in ("minLength", "minItems", "minProperties") and wanted == 1:
        reason = "must not be empty"
    elif rule == "minItems":
        reason = f"must hold at least {wanted} entries"
    elif rule == "minimum":
        reason = f"must be {wanted} or more, got {got}"
    elif rule == "exclusiveMinimum":
        reason = f"must be more than {wanted}, got {got}"
    elif rule == "maximum":
        reason = f"must be {wanted} or less, got {got}"
    elif rule == "oneOf" and all(set(branch) == {"required"} for branch in wanted):
        names = [name for branch in wanted for name in branch["required"]]
        found = [name for name in names if isinstance(value, dict) and name in value]
        reason = f"must hold exactly one of {_one_of(names)}, got {' and '.join(found) or 'none of them'}"
    elif "headers" in steps:
        reason = f"is not valid, got {got}"
    else:
        # A rule without words of its own here: jsonschema's message, which repeats the value.
        reason = error.message.rstrip(".")
    return [f"{field} {reason}."]
