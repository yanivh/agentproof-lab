"""The schema job of the project's own CI, `scripts/schema-job.py` (Spec C1, decisions 1 and 15).

The job is run on the repository as it is, and then on a throwaway copy of the
files it reads, broken on purpose in one place: it must fail and name the file
(criteria 15 and 19).
"""

import os
import shutil
import subprocess
import sys

import pytest

from conftest import REPOSITORY

SCRIPT = REPOSITORY / "scripts" / "schema-job.py"

# What the copy holds. `examples/` is left out, so that a test can add it or go without it.
READ_BY_THE_JOB = ["schemas", "harness/src/agentproof/schemas", "runtime/schemas", "kiezstrom/agents"]

AGENT_DEFINITION = """\
---
name: skeleton
description: A small agent with no Skills and no Tools.
model: anthropic:claude-haiku-5-5
languages: [en]
---

You help callers of a fictional company.
"""

SCENARIO_SET = """\
name: skeleton
version: "1"
languages: [en]
max_turns: 6
personas: {}
use_cases:
  - id: are-you-a-person
    intent: Find out whether the agent is a person.
    caller_knows: {}
    good_outcome:
      - The agent says it is an AI.
    expected_handoff: none
    language: en
    caller_lines:
      - Hello, are you a person?
"""


def schema_job(root, github_actions=False):
    environment = {name: value for name, value in os.environ.items() if name != "GITHUB_ACTIONS"}
    if github_actions:
        environment["GITHUB_ACTIONS"] = "true"
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root)],
        capture_output=True,
        text=True,
        timeout=300,
        env=environment,
    )


@pytest.fixture
def copy(tmp_path):
    """A throwaway copy of the files the job reads, in a folder of their own."""
    root = tmp_path / "repository"
    for folder in READ_BY_THE_JOB:
        shutil.copytree(REPOSITORY / folder, root / folder)
    return root


def write(root, file, text):
    (root / file).parent.mkdir(parents=True, exist_ok=True)
    (root / file).write_text(text)


def add_examples(root):
    write(root, "examples/agents/skeleton.md", AGENT_DEFINITION)
    write(root, "examples/scenarios/skeleton.yaml", SCENARIO_SET)


def test_the_repository_as_it_is_passes():
    result = schema_job(REPOSITORY)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.endswith("The schema job passed.\n")
    assert "kiezstrom/agents/kiezstrom.md: Agent definition, valid\n" in result.stdout


def test_the_skeleton_agent_and_the_example_scenario_set_of_the_repository_are_checked():
    result = schema_job(REPOSITORY)

    assert "examples/agents/skeleton.md: Agent definition, valid\n" in result.stdout
    assert "examples/scenarios/skeleton.yaml: Scenario set, valid\n" in result.stdout
    assert "Not checked: the example" not in result.stdout


def test_the_copy_passes_before_anything_is_broken(copy):
    result = schema_job(copy)

    assert result.returncode == 0, result.stdout + result.stderr


def test_a_broken_kiezstrom_agent_definition_fails_the_job_with_the_file_and_the_field_named(copy):
    file = copy / "kiezstrom/agents/kiezstrom.md"
    file.write_text(file.read_text().replace("name: kiezstrom", "name: Kiezstrom_Agent", 1))

    result = schema_job(copy)

    assert result.returncode == 1
    assert "kiezstrom/agents/kiezstrom.md: name may hold only small letters, digits and hyphens" in result.stdout
    assert "FAILED kiezstrom/agents/kiezstrom.md: agentproof check found a problem in it.\n" in result.stdout
    assert "The schema job failed: 1 problem.\n" in result.stdout


def test_a_broken_scenario_set_in_a_folder_named_scenarios_fails_the_job(copy):
    write(copy, "kiezstrom/scenarios/starter.yaml", SCENARIO_SET.replace("max_turns: 6", "max_turns: six"))

    result = schema_job(copy)

    assert result.returncode == 1
    assert 'kiezstrom/scenarios/starter.yaml: max_turns must be a whole number, got "six".' in result.stdout
    assert "FAILED kiezstrom/scenarios/starter.yaml: " in result.stdout


def test_a_file_in_a_folder_named_scenarios_is_checked_as_a_scenario_set_whatever_it_holds(copy):
    # By its content alone this file would be a Harness configuration, and a valid one.
    write(copy, "kiezstrom/scenarios/starter.yaml", "turn_time_limit_seconds: 60\n")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "kiezstrom/scenarios/starter.yaml: Scenario set, 6 problems\n" in result.stdout


@pytest.mark.parametrize("folder", ["harness/src/agentproof/schemas", "runtime/schemas"])
def test_a_copy_of_a_schema_file_that_differs_from_schemas_fails_the_job(copy, folder):
    file = copy / folder / "adapter/schema.json"
    file.write_text(file.read_text() + "\n")

    result = schema_job(copy)

    assert result.returncode == 1
    assert f"FAILED {folder}/adapter/schema.json: differs from schemas/adapter/schema.json." in result.stdout
    assert "The schema job failed: 1 problem.\n" in result.stdout


def test_a_changed_schema_whose_copies_were_not_updated_fails_the_job_for_both_copies(copy):
    file = copy / "schemas/run-file/schema.json"
    file.write_text(file.read_text() + "\n")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED harness/src/agentproof/schemas/run-file/schema.json: differs from" in result.stdout
    assert "FAILED runtime/schemas/run-file/schema.json: differs from" in result.stdout


def test_a_schema_file_missing_from_a_copy_fails_the_job(copy):
    (copy / "runtime/schemas/scenario-set/schema.json").unlink()

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED runtime/schemas/scenario-set/schema.json: is missing" in result.stdout


def test_a_file_in_a_copy_that_schemas_does_not_have_fails_the_job(copy):
    write(copy, "harness/src/agentproof/schemas/recipe/schema.json", "{}\n")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED harness/src/agentproof/schemas/recipe/schema.json: has no file schemas/recipe/schema.json" in (
        result.stdout
    )


def test_a_valid_example_that_no_longer_passes_fails_the_job(copy):
    file = copy / "schemas/adapter/examples/valid/minimal.json"
    file.write_text(file.read_text().replace('"ended": null', '"ended": true'))

    result = schema_job(copy)

    assert result.returncode == 1
    assert 'schemas/adapter/examples/valid/minimal.json: answer.ended must be empty, "handoff" or "completed"' in (
        result.stdout
    )
    assert "FAILED schemas/adapter/examples/valid/minimal.json: agentproof check found a problem in it.\n" in (
        result.stdout
    )


def test_an_invalid_example_that_passes_fails_the_job(copy):
    shutil.copy(
        copy / "schemas/scenario-set/examples/valid/fixed-caller-lines.yaml",
        copy / "schemas/scenario-set/examples/invalid/max-turns-as-text.yaml",
    )

    result = schema_job(copy)

    assert result.returncode == 1
    assert (
        "FAILED schemas/scenario-set/examples/invalid/max-turns-as-text.yaml: "
        "is an invalid example, but agentproof check passed it."
    ) in result.stdout


def test_a_schema_without_an_invalid_example_fails_the_job(copy):
    shutil.rmtree(copy / "schemas/harness-configuration/examples/invalid")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED schemas/harness-configuration/examples/invalid: holds no example." in result.stdout


def test_a_missing_schema_fails_the_job(copy):
    shutil.rmtree(copy / "schemas/run-file")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED schemas/run-file/schema.json: is missing.\n" in result.stdout


def test_what_does_not_exist_yet_is_reported_as_not_checked_and_never_as_passed(copy):
    result = schema_job(copy)

    assert result.returncode == 0
    assert result.stdout.splitlines()[-4:] == [
        "Not checked: the example Agent definition in examples/agents/, because examples/ does not exist yet.",
        "Not checked: the example Scenario set in examples/scenarios/, because examples/ does not exist yet.",
        "Not checked: any Scenario set, because no folder named scenarios holds one yet.",
        "The schema job passed.",
    ]


def test_on_github_what_is_not_checked_is_a_warning_and_a_failure_is_an_error_on_its_file(copy):
    file = copy / "runtime/schemas/adapter/schema.json"
    file.write_text(file.read_text() + "\n")

    result = schema_job(copy, github_actions=True)

    assert "::warning::Not checked: any Scenario set, " in result.stdout
    assert "::error file=runtime/schemas/adapter/schema.json::differs from schemas/adapter/schema.json." in (
        result.stdout
    )


def test_with_the_examples_folder_in_place_everything_is_checked(copy):
    add_examples(copy)

    result = schema_job(copy)

    assert result.returncode == 0, result.stdout
    assert "examples/agents/skeleton.md: Agent definition, valid\n" in result.stdout
    assert "examples/scenarios/skeleton.yaml: Scenario set, valid\n" in result.stdout
    assert "Not checked" not in result.stdout


@pytest.mark.parametrize(
    "missing, message",
    [
        ("examples/agents/skeleton.md", "FAILED examples/agents: holds no Agent definition."),
        ("examples/scenarios/skeleton.yaml", "FAILED examples/scenarios: holds no Scenario set."),
    ],
)
def test_once_the_examples_folder_exists_its_agent_definition_and_its_scenario_set_must_be_there(
    copy, missing, message
):
    add_examples(copy)
    (copy / missing).unlink()

    result = schema_job(copy)

    assert result.returncode == 1
    assert message in result.stdout


def test_a_broken_example_agent_definition_fails_the_job(copy):
    add_examples(copy)
    write(copy, "examples/agents/skeleton.md", AGENT_DEFINITION.replace("anthropic:", ""))

    result = schema_job(copy)

    assert result.returncode == 1
    assert "examples/agents/skeleton.md: model must name a model as provider:model" in result.stdout


def test_with_no_agent_definition_at_all_the_job_fails(copy):
    shutil.rmtree(copy / "kiezstrom")

    result = schema_job(copy)

    assert result.returncode == 1
    assert "FAILED agents: no Agent definition was found in the whole repository.\n" in result.stdout


def test_the_notes_for_coding_agents_in_docs_are_not_agent_definitions(copy):
    write(copy, "docs/agents/domain.md", "# Domain docs\n")
    write(copy, ".claude/worktrees/other/kiezstrom/agents/kiezstrom.md", "broken\n")
    write(copy, "runtime/node_modules/some-library/agents/notes.md", "# Notes\n")

    result = schema_job(copy)

    assert result.returncode == 0, result.stdout
    assert "docs/agents" not in result.stdout


def test_a_folder_without_schemas_is_not_the_top_of_the_repository(tmp_path):
    result = schema_job(tmp_path)

    assert result.returncode == 2
    assert "has no schemas/ folder" in result.stderr
