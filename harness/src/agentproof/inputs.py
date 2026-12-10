"""Reads the input files of a Run: the Scenario set and the Harness configuration.

Each is checked against its contract before anything is read from it
(Spec C1, decisions 4, 6 and 12).
"""

import hashlib
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from agentproof import plain_yaml
from agentproof.check import check_file


class InvalidInput(Exception):
    """An input file failed its check. `lines` are what `agentproof check` prints for it."""

    def __init__(self, lines):
        super().__init__("\n".join(lines))
        self.lines = lines


def _read(file, kind):
    checked = check_file(file, kind)
    if checked.problems:
        raise InvalidInput(checked.lines())
    content = Path(file).read_bytes()
    return content, plain_yaml.read(content.decode("utf-8"))


@dataclass(frozen=True)
class ScenarioSet:
    name: str
    version: str
    content_hash: str
    """`sha256:` and the hash of the file's bytes, so that two Runs can be told to have used the same file."""
    languages: list
    personas: dict
    use_cases: list
    """The Use cases as the file holds them."""


def read_scenario_set(file):
    content, data = _read(file, "scenario-set")
    return ScenarioSet(
        name=data["name"],
        version=data["version"],
        content_hash="sha256:" + hashlib.sha256(content).hexdigest(),
        languages=data["languages"],
        personas=data["personas"],
        use_cases=data["use_cases"],
    )


@dataclass(frozen=True)
class HarnessConfiguration:
    turn_time_limit_seconds: float = 120
    headers: dict = field(default_factory=dict, repr=False)
    """The headers to send to the agent with every turn, each with its value (roadmap decision D5).

    The values are secrets. They go to the agent and nowhere else: never into a
    Run file, a message or the text this object is shown as.
    """


def read_harness_configuration(file=None, environment=os.environ):
    """Without a file, the defaults apply. A header's value is read from the environment variable it names."""
    if file is None:
        return HarnessConfiguration()
    _, data = _read(file, "harness-configuration")
    defaults = HarnessConfiguration()
    return HarnessConfiguration(
        turn_time_limit_seconds=data.get("turn_time_limit_seconds", defaults.turn_time_limit_seconds),
        headers=_header_values(file, data.get("headers", {}), environment),
    )


def _header_values(file, headers, environment):
    """Each header with the value of the environment variable it names.

    A header that cannot be sent is refused here, before the first turn. The
    lines name the header and the variable and never repeat a value.
    """
    values, lines = {}, []
    for name, source in headers.items():
        variable = source["env"]
        value = environment.get(variable, "")
        if not re.fullmatch(r"[!#$%&'*+.^_`|~0-9A-Za-z-]+", name):
            lines.append(f"{file}: headers.{name} is not a name a header can have.")
        elif not value:
            lines.append(
                f"{file}: headers.{name} names the environment variable {variable}, which is not set or is empty."
            )
        elif not re.fullmatch(r"[\t\x20-\x7e\xa0-\xff]+", value):
            lines.append(
                f"{file}: headers.{name} cannot be sent: the value of the environment variable {variable} "
                "holds a line break or another character that a header cannot hold."
            )
        else:
            values[name] = value
    if lines:
        raise InvalidInput(lines)
    return values
