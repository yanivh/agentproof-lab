"""How `agentproof check` tells the kind of a file (Spec C1, decision 13)."""

import json

HARNESS_CONFIGURATION = """\
simulated_caller:
  model: anthropic:claude-haiku-5-5
  temperature: 0.7
judge:
  model: openai:example-judge-model
headers:
  Authorization:
    env: SAMPLE_AGENT_TOKEN
turn_time_limit_seconds: 60
parallel_conversations: 2
cost_ceiling_usd: 1.5
"""

RUN_FILE = {
    "run_file_version": 0,
    "run_id": "0b9d6c1e-5a55-4f0e-9a43-0d2f6f0c7a11",
    "started_at": "2026-12-10T09:30:00Z",
    "ended_at": "2026-12-10T09:30:04Z",
    "harness_version": "0.0.0",
    "agent": {
        "base_address": "http://localhost:8000",
        "version": "skeleton@3f9a1c2b7d4e",
        "version_confirmed": True,
    },
    "scenario_set": {"name": "skeleton", "version": "1", "content_hash": "sha256:5d41402abc4b2a76"},
    "stopped_early": False,
    "scenarios": [],
}

AGENT_DEFINITION = """\
---
name: skeleton
description: A small agent with no Skills and no Tools.
model: anthropic:claude-haiku-5-5
languages: [en]
---

You help callers of a fictional company.
"""


def first_line(result):
    return result.stdout.splitlines()[0]


def test_a_json_file_is_checked_as_a_run_file(agentproof, tmp_path):
    (tmp_path / "run.json").write_text(json.dumps(RUN_FILE))

    result = agentproof("check", "run.json")

    assert result.returncode == 0, result.stdout
    assert result.stdout == "run.json: Run file, valid\n"


def test_a_yaml_file_with_neither_use_cases_nor_personas_is_a_harness_configuration(agentproof, tmp_path):
    (tmp_path / "agentproof.yaml").write_text(HARNESS_CONFIGURATION)

    result = agentproof("check", "agentproof.yaml")

    assert result.returncode == 0, result.stdout
    assert result.stdout == "agentproof.yaml: Harness configuration, valid\n"


def test_the_ending_yml_is_yaml_too(agentproof, tmp_path):
    (tmp_path / "agentproof.yml").write_text(HARNESS_CONFIGURATION)

    result = agentproof("check", "agentproof.yml")

    assert result.stdout == "agentproof.yml: Harness configuration, valid\n"


def test_an_empty_harness_configuration_is_valid_because_every_field_has_a_default(agentproof, tmp_path):
    (tmp_path / "agentproof.yaml").write_text("# nothing set\n")

    result = agentproof("check", "agentproof.yaml")

    assert result.stdout == "agentproof.yaml: Harness configuration, valid\n"


def test_a_yaml_file_with_personas_at_the_top_is_a_scenario_set(agentproof, tmp_path):
    (tmp_path / "anything.yaml").write_text("personas: {}\n")

    result = agentproof("check", "anything.yaml")

    assert result.returncode == 1
    assert first_line(result) == "anything.yaml: Scenario set, 5 problems"


def test_a_yaml_file_with_use_cases_at_the_top_is_a_scenario_set(agentproof, tmp_path):
    (tmp_path / "anything.yaml").write_text("use_cases: []\n")

    result = agentproof("check", "anything.yaml")

    assert first_line(result).startswith("anything.yaml: Scenario set, ")


def test_a_yaml_file_in_a_folder_named_scenarios_is_a_scenario_set(agentproof, tmp_path):
    (tmp_path / "scenarios").mkdir()
    (tmp_path / "scenarios" / "starter.yaml").write_text("name: starter\n")

    result = agentproof("check", "scenarios/starter.yaml")

    assert result.returncode == 1
    assert first_line(result).startswith("scenarios/starter.yaml: Scenario set, ")


def test_the_folder_counts_when_the_command_is_run_inside_it(agentproof, tmp_path):
    (tmp_path / "scenarios").mkdir()
    (tmp_path / "scenarios" / "starter.yaml").write_text("name: starter\n")

    result = agentproof("check", "starter.yaml", cwd=tmp_path / "scenarios")

    assert first_line(result).startswith("starter.yaml: Scenario set, ")


def test_a_file_with_another_ending_is_a_problem_of_its_own(agentproof, tmp_path):
    (tmp_path / "set.txt").write_text("personas: {}\n")

    result = agentproof("check", "set.txt")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "set.txt: unknown kind, 1 problem",
        'set.txt: cannot tell the kind of a file ending in ".txt". '
        "Give --kind, one of: scenario-set, harness-configuration, run-file, agent-definition, adapter.",
    ]


def test_kind_forces_the_kind_of_a_file_with_another_ending(agentproof, tmp_path):
    (tmp_path / "config.txt").write_text(HARNESS_CONFIGURATION)

    result = agentproof("check", "--kind", "harness-configuration", "config.txt")

    assert result.returncode == 0, result.stdout
    assert result.stdout == "config.txt: Harness configuration, valid\n"


def test_kind_forces_the_kind_against_the_rule(agentproof, tmp_path):
    # By the rule this file is a Harness configuration, and a valid one.
    (tmp_path / "agentproof.yaml").write_text(HARNESS_CONFIGURATION)

    result = agentproof("check", "--kind", "scenario-set", "agentproof.yaml")

    assert result.returncode == 1
    assert first_line(result) == "agentproof.yaml: Scenario set, 6 problems"


def test_a_kind_that_does_not_exist_is_a_wrong_command_line(agentproof, tmp_path):
    (tmp_path / "agentproof.yaml").write_text(HARNESS_CONFIGURATION)

    result = agentproof("check", "--kind", "recipe", "agentproof.yaml")

    assert result.returncode == 2
    # How the kinds are listed is argparse's wording, which differs between Python versions.
    for kind in ("scenario-set", "harness-configuration", "run-file", "agent-definition", "adapter"):
        assert kind in result.stderr


def test_a_md_file_is_checked_as_an_agent_definition(agentproof, tmp_path):
    (tmp_path / "agent.md").write_text(AGENT_DEFINITION)

    result = agentproof("check", "agent.md")

    assert result.stdout == "agent.md: Agent definition, valid\n"
    assert result.returncode == 0


def test_kind_forces_an_agent_definition_with_another_ending(agentproof, tmp_path):
    (tmp_path / "agent.txt").write_text(AGENT_DEFINITION)

    result = agentproof("check", "--kind", "agent-definition", "agent.txt")

    assert result.stdout == "agent.txt: Agent definition, valid\n"
    assert result.returncode == 0


def test_text_that_is_not_json_is_a_problem_with_its_line(agentproof, tmp_path):
    (tmp_path / "run.json").write_text('{\n  "run_id": \n}')

    result = agentproof("check", "run.json")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "run.json: Run file, 1 problem",
        "run.json: is not valid JSON: line 3, column 1: Expecting value.",
    ]
