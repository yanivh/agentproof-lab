"""Reads YAML the way the runtime's TypeScript reader does (Spec C1, decision 1).

The runtime and the harness read the same files in two languages and must agree
on every value. PyYAML alone follows YAML 1.1: it turns `2026-03-01` into a date
and `no` and `on` into false and true. This loader follows the YAML 1.2 core
schema instead, so those stay plain text. Only `true` and `false` are booleans.

PyYAML alone also keeps the last value of a key that is written twice. The runtime's
reader refuses such a file, so this loader refuses it too.
"""

import json
import re

import yaml


class _PlainLoader(yaml.SafeLoader):
    """A SafeLoader whose untagged scalars follow the YAML 1.2 core schema."""

    def construct_mapping(self, node, deep=False):
        seen = []
        for key_node, _ in node.value:
            if not isinstance(key_node, yaml.ScalarNode):
                continue
            key = self.construct_object(key_node)
            # True and 1 are equal in Python and are still two keys.
            if any(key == other and type(key) is type(other) for other in seen):
                shown = json.dumps(key, ensure_ascii=False)
                raise yaml.constructor.ConstructorError(None, None, f"the key {shown} is written twice", key_node.start_mark)
            seen.append(key)
        return super().construct_mapping(node, deep=deep)


# Drop every YAML 1.1 rule for untagged scalars (dates, yes/no/on/off,
# sexagesimal and underscored numbers), then add the YAML 1.2 core rules.
_PlainLoader.yaml_implicit_resolvers = {}

_CORE_RULES = [
    ("tag:yaml.org,2002:null", r"^(?:~|null|Null|NULL|)$", ["~", "n", "N", ""]),
    ("tag:yaml.org,2002:bool", r"^(?:true|True|TRUE|false|False|FALSE)$", list("tTfF")),
    ("tag:yaml.org,2002:int", r"^(?:[-+]?[0-9]+|0o[0-7]+|0x[0-9a-fA-F]+)$", list("-+0123456789")),
    (
        "tag:yaml.org,2002:float",
        r"^(?:[-+]?(?:\.[0-9]+|[0-9]+(?:\.[0-9]*)?)(?:[eE][-+]?[0-9]+)?"
        r"|[-+]?\.(?:inf|Inf|INF)|\.(?:nan|NaN|NAN))$",
        list("-+0123456789."),
    ),
]
for _tag, _pattern, _first in _CORE_RULES:
    _PlainLoader.add_implicit_resolver(_tag, re.compile(_pattern), _first)


def _whole_number(loader, node):
    text = loader.construct_scalar(node)
    if text.startswith("0o"):
        return int(text[2:], 8)
    if text.startswith("0x"):
        return int(text[2:], 16)
    return int(text)


def _number(loader, node):
    text = loader.construct_scalar(node).lower()
    return float(text.replace(".inf", "inf").replace(".nan", "nan"))


_PlainLoader.add_constructor("tag:yaml.org,2002:int", _whole_number)
_PlainLoader.add_constructor("tag:yaml.org,2002:float", _number)


class NotYaml(Exception):
    """The text is not YAML. The message says where and why."""


def read(text):
    """Return the data of one YAML document. An empty document is an empty map."""
    try:
        data = yaml.load(text, Loader=_PlainLoader)
    except yaml.YAMLError as error:
        raise NotYaml(_one_line(error)) from error
    return {} if data is None else data


def _one_line(error):
    mark = getattr(error, "problem_mark", None)
    problem = getattr(error, "problem", None) or str(error)
    if mark is None:
        return problem
    return f"line {mark.line + 1}, column {mark.column + 1}: {problem}"
