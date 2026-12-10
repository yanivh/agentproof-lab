"""`agentproof check`: checks a file against the contract of its kind (Spec C1, decision 13).

This module holds the kinds a file can have and the rule that tells the kind from
the file. A new kind is one more entry in `KINDS` and, if its ending is new, one
more line in `kind_of`.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from agentproof import contracts, plain_yaml


@dataclass(frozen=True)
class Kind:
    """One kind of file `agentproof check` knows, named as in the glossary."""

    name: str
    problems: Callable[[str], list[str]]
    """Takes the file's text and returns one sentence per problem."""


def _yaml_problems(contract):
    def problems(text):
        try:
            data = plain_yaml.read(text)
        except plain_yaml.NotYaml as error:
            return [f"is not valid YAML: {error}."]
        return contracts.problems(contract, data)

    return problems


def _json_problems(contract):
    def problems(text):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as error:
            return [f"is not valid JSON: line {error.lineno}, column {error.colno}: {error.msg}."]
        return contracts.problems(contract, data)

    return problems


def _agent_definition_problems(text):
    """The frontmatter is checked against the contract. The body is the prompt."""
    # A line of --- opens the frontmatter and the next line of --- closes it. Spaces
    # after the dashes and Windows line endings do not count.
    lines = [line.rstrip() for line in text.removeprefix("﻿").split("\n")]
    if lines[0] != "---":
        return ["the frontmatter is missing. The file must start with a line of ---, then the settings, then ---."]
    try:
        closing = lines.index("---", 1)
    except ValueError:
        return ["the frontmatter is not closed. A line of --- must end it."]
    try:
        # The empty first line stands for the opening ---, so a line number is the line in the file.
        data = plain_yaml.read("\n".join(["", *lines[1:closing]]))
    except plain_yaml.NotYaml as error:
        return [f"the frontmatter is not valid YAML: {error}."]
    problems = contracts.problems("agent-definition", data)
    if not any(lines[closing + 1 :]):
        problems.append("the body must not be empty. It is the agent's prompt.")
    return problems


# The key of a kind is also the name of its folder in `schemas/` and its `--kind` value.
KINDS = {
    "scenario-set": Kind("Scenario set", _yaml_problems("scenario-set")),
    "harness-configuration": Kind("Harness configuration", _yaml_problems("harness-configuration")),
    "run-file": Kind("Run file", _json_problems("run-file")),
    "agent-definition": Kind("Agent definition", _agent_definition_problems),
    # One turn, a request and its answer. `kind_of` never returns it: a .json file is a Run file.
    "adapter": Kind("Adapter turn", _json_problems("adapter")),
}


class UnknownKind(Exception):
    """The kind cannot be told from the file. The message says why."""


def kind_of(path, text):
    """Tell the kind of a file by the rule of decision 13. Returns the kind's key."""
    ending = path.suffix.lower()
    if ending == ".md":
        return "agent-definition"
    if ending == ".json":
        return "run-file"
    if ending in (".yaml", ".yml"):
        if path.resolve().parent.name == "scenarios" or _has_scenario_set_fields(text):
            return "scenario-set"
        return "harness-configuration"
    raise UnknownKind(
        f"cannot tell the kind of a file ending in {json.dumps(ending)}."
        if ending
        else "cannot tell the kind of a file without an ending."
    )


def _has_scenario_set_fields(text):
    try:
        data = plain_yaml.read(text)
    except plain_yaml.NotYaml:
        return False
    return isinstance(data, dict) and ("use_cases" in data or "personas" in data)


@dataclass(frozen=True)
class Checked:
    """What the check of one file found."""

    file: str
    kind: str
    """The glossary name of the kind it was checked as, or "unknown kind"."""
    problems: list[str]

    def lines(self):
        """The lines to print: the kind and the verdict, then one line per problem."""
        count = len(self.problems)
        verdict = "valid" if count == 0 else "1 problem" if count == 1 else f"{count} problems"
        return [f"{self.file}: {self.kind}, {verdict}", *(f"{self.file}: {problem}" for problem in self.problems)]


def check_file(file, forced_kind=None):
    """Check one file. `forced_kind` is a key of `KINDS` and replaces the rule."""
    path = Path(file)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        reason = getattr(error, "strerror", None) or "it is not text in UTF-8"
        text, unreadable = "", [f"cannot be read: {reason}."]
    else:
        unreadable = []

    try:
        key = forced_kind or kind_of(path, text)
    except UnknownKind as error:
        choices = ", ".join(KINDS)
        return Checked(file, "unknown kind", [*unreadable, f"{error} Give --kind, one of: {choices}."])

    kind = KINDS[key]
    return Checked(file, kind.name, unreadable or kind.problems(text))
