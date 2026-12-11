"""The schema checks of Spec C1 (criteria 14 and 19) for the contracts the harness reads and writes.

`agentproof check` is run from the top of the repository on every example file in
`schemas/`. A valid example must pass and an invalid one must fail with its field named.
"""

import json

import pytest

from conftest import REPOSITORY

SCHEMAS = REPOSITORY / "schemas"

# The contract's folder in `schemas/`, and the kind `agentproof check` must tell from the file.
KIND_NAMES = {
    "scenario-set": "Scenario set",
    "run-file": "Run file",
    "harness-configuration": "Harness configuration",
    "agent-definition": "Agent definition",
}

# Every invalid example, with the one problem it was written to show.
INVALID_EXAMPLES = {
    "scenario-set/examples/invalid/id-with-capital-letters.yaml": (
        'use_cases[0].id may hold only small letters, digits and hyphens, got "Bill_Higher".'
    ),
    "scenario-set/examples/invalid/persona-name-with-a-space.yaml": (
        'personas.very calm may hold only small letters, digits and hyphens, got "very calm".'
    ),
    "scenario-set/examples/invalid/check-of-two-kinds.yaml": (
        "use_cases[0].checks[0] must hold exactly one of tool_called, tool_not_called, says or never_says, "
        "got tool_called and tool_not_called."
    ),
    "scenario-set/examples/invalid/caller-lines-without-language.yaml": (
        "use_cases[0].language is missing. It is needed with caller_lines."
    ),
    "scenario-set/examples/invalid/max-turns-as-text.yaml": 'max_turns must be a whole number, got "twelve".',
    "run-file/examples/invalid/check-state-skipped.json": (
        'scenarios[0].checks[0].state must be "passed", "failed", "not checked" or "does not apply", got "skipped".'
    ),
    "run-file/examples/invalid/agent-version-missing.json": "agent.version is missing.",
    "run-file/examples/invalid/turn-ended-as-true.json": (
        'scenarios[0].turns[0].ended must be empty, "handoff" or "completed", got true.'
    ),
    "harness-configuration/examples/invalid/header-with-its-value.yaml": (
        "headers.Authorization must be an object, got text."
    ),
    "harness-configuration/examples/invalid/time-limit-of-zero.yaml": (
        "turn_time_limit_seconds must be more than 0, got 0."
    ),
    "harness-configuration/examples/invalid/judge-model-without-provider.yaml": (
        'judge.model must name a model as provider:model, got "example-judge-model".'
    ),
    "agent-definition/examples/invalid/name-with-capital-letters.md": (
        'name may hold only small letters, digits and hyphens, got "Skeleton_Agent".'
    ),
    "agent-definition/examples/invalid/model-without-provider.md": (
        'model must name a model as provider:model, got "claude-haiku-5-5".'
    ),
    "agent-definition/examples/invalid/max-failures-as-text.md": (
        'skills.caller_verification.max_failures must be a whole number, got "two".'
    ),
    "agent-definition/examples/invalid/header-with-its-value.md": (
        "tools[0].headers.Authorization must be an object, got text."
    ),
    # The address is not repeated: it holds a secret that was put there by mistake.
    "agent-definition/examples/invalid/mcp-address-with-a-password.md": (
        "tools[0].mcp must not hold a user name, a password, a query part or a fragment. "
        "A secret goes in headers, which names the environment variable that holds it."
    ),
    "agent-definition/examples/invalid/empty-body.md": "the body must not be empty. It is the agent's prompt.",
    # The runtime's YAML reader refuses a key that is written twice, so the harness must too (criterion 20).
    "agent-definition/examples/invalid/key-written-twice.md": (
        'the frontmatter is not valid YAML: line 5, column 1: the key "model" is written twice.'
    ),
}


def examples(verdict):
    return sorted(
        str(file.relative_to(SCHEMAS))
        for contract in KIND_NAMES
        for file in (SCHEMAS / contract / "examples" / verdict).glob("*")
    )


@pytest.mark.parametrize("contract", KIND_NAMES)
def test_each_contract_is_a_draft_2020_12_schema_of_version_0_with_examples_of_both_verdicts(contract):
    schema = json.loads((SCHEMAS / contract / "schema.json").read_text())

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["version"] == 0
    assert list((SCHEMAS / contract / "examples" / "valid").glob("*"))
    assert list((SCHEMAS / contract / "examples" / "invalid").glob("*"))


@pytest.mark.parametrize("example", examples("valid"))
def test_a_valid_example_passes_as_the_kind_of_its_contract(agentproof, example):
    file = f"schemas/{example}"
    kind = KIND_NAMES[example.split("/")[0]]

    result = agentproof("check", file, cwd=REPOSITORY)

    assert result.stdout == f"{file}: {kind}, valid\n"
    assert result.returncode == 0


def test_every_invalid_example_is_listed_with_its_problem():
    assert examples("invalid") == sorted(INVALID_EXAMPLES)


@pytest.mark.parametrize("example", sorted(INVALID_EXAMPLES))
def test_an_invalid_example_fails_with_its_field_named(agentproof, example):
    file = f"schemas/{example}"
    kind = KIND_NAMES[example.split("/")[0]]

    result = agentproof("check", file, cwd=REPOSITORY)

    assert result.stdout.splitlines() == [f"{file}: {kind}, 1 problem", f"{file}: {INVALID_EXAMPLES[example]}"]
    assert result.returncode == 1


def test_all_examples_in_one_call_fail_because_some_are_invalid(agentproof):
    files = [f"schemas/{example}" for example in examples("valid") + examples("invalid")]

    result = agentproof("check", *files, cwd=REPOSITORY)

    assert result.returncode == 1
    assert sum(line.endswith(", valid") for line in result.stdout.splitlines()) == len(examples("valid"))


def test_one_valid_example_has_an_unquoted_date():
    example = (SCHEMAS / "scenario-set/examples/valid/personas-and-checks.yaml").read_text()

    assert "\nversion: 2026-12-10\n" in example
    assert "move_date: 2027-03-01\n" in example


def test_one_valid_agent_definition_has_a_word_that_yaml_1_1_reads_as_false():
    example = (SCHEMAS / "agent-definition/examples/valid/all-fields.md").read_text()

    assert "\nlanguages: [no, en]\n" in example


def test_the_kiezstrom_agent_definition_passes(agentproof):
    result = agentproof("check", "kiezstrom/agents/kiezstrom.md", cwd=REPOSITORY)

    assert result.stdout == "kiezstrom/agents/kiezstrom.md: Agent definition, valid\n"
    assert result.returncode == 0


def test_the_harness_package_carries_the_same_schema_files_as_schemas():
    source = {str(file.relative_to(SCHEMAS)): file.read_bytes() for file in SCHEMAS.glob("*/schema.json")}
    copies = REPOSITORY / "harness" / "src" / "agentproof" / "schemas"
    copy = {str(file.relative_to(copies)): file.read_bytes() for file in copies.rglob("*") if file.is_file()}

    assert set(copy) == set(source)
    assert copy == source, "a copy differs from schemas/: sync it with the command in AGENTS.md"
