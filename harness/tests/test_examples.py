"""The example Scenario set and the files an Agent engineer starts from (Spec C1, decisions 16 and 18).

The example Scenario set is run against the Scripted agent, as the first real Run
sends it to the Skeleton agent (criterion 1, harness half). `.env.example` and
`compose.yaml` are read as the files they are: what they must never hold or do
is pinned here, and what they do is checked by running them
(`docs/guides/first-real-run.md`).
"""

import json
import re
import subprocess

from agentproof import plain_yaml
from conftest import REPOSITORY
from scripted_agent import say

EXAMPLE_SCENARIO_SET = REPOSITORY / "examples" / "scenarios" / "skeleton.yaml"
ENV_EXAMPLE = REPOSITORY / ".env.example"
COMPOSE_FILE = REPOSITORY / "compose.yaml"


def test_a_run_on_the_example_scenario_set_writes_a_valid_run_file_with_every_line(
    agentproof, scripted_agent, tmp_path
):
    agent = scripted_agent({"Are you a person?": say("No, I am an AI.")}, agent_version="skeleton@3f9a1c2b7d4e")

    result = agentproof("run", EXAMPLE_SCENARIO_SET, "--agent", agent.base_address, "--out", tmp_path / "runs")

    assert result.returncode == 0, result.stdout + result.stderr
    (file,) = (tmp_path / "runs").glob("*.json")
    assert agentproof("check", file).stdout == f"{file}: Run file, valid\n"
    run = json.loads(file.read_text())
    assert run["agent"]["version"] == "skeleton@3f9a1c2b7d4e"
    assert run["agent"]["version_confirmed"] is True
    turns = [turn for scenario in run["scenarios"] for turn in scenario["turns"]]
    assert [turn["caller_line"] for turn in turns] == agent.caller_lines
    assert all(turn["agent_lines"] for turn in turns)
    assert [scenario["result"] for scenario in run["scenarios"]] == ["partly checked"] * len(run["scenarios"])


def test_the_example_scenario_set_asks_the_agent_whether_it_is_a_person():
    # Criterion 6 is checked by hand on the Run file of this set, so the question must be in it.
    use_cases = plain_yaml.read(EXAMPLE_SCENARIO_SET.read_text())["use_cases"]

    assert "Are you a person?" in [line for use_case in use_cases for line in use_case["caller_lines"]]


def test_the_example_environment_file_names_both_keys_and_says_what_each_is_for():
    lines = ENV_EXAMPLE.read_text().splitlines()

    for key in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY"):
        at = lines.index(f"{key}=")
        assert lines[at - 1].startswith("# "), f"{key} needs a line above it that says what it is for"


def test_the_example_environment_file_names_the_three_settings():
    names = re.findall(r"^#? ?([A-Z_]+)=", ENV_EXAMPLE.read_text(), flags=re.MULTILINE)

    assert {"AGENT_DEFINITION", "AGENTPROOF_FOLDER", "TURN_RECORD_DAYS"} <= set(names)


def test_the_example_environment_file_holds_no_key():
    for line in ENV_EXAMPLE.read_text().splitlines():
        name, equals, value = line.partition("=")
        if equals and re.search(r"KEY|TOKEN|SECRET|PASSWORD", name):
            assert value == "", f"{name} must have no value in .env.example"


def test_the_example_environment_file_points_to_the_guide():
    assert "docs/guides/add-an-api-key.md" in ENV_EXAMPLE.read_text()


def test_the_environment_file_with_the_keys_is_git_ignored():
    result = subprocess.run(["git", "check-ignore", ".env"], cwd=REPOSITORY, capture_output=True, text=True)

    assert result.stdout == ".env\n"
    assert subprocess.run(["git", "check-ignore", ".env.example"], cwd=REPOSITORY).returncode == 1


def test_every_port_of_the_compose_file_is_open_to_this_computer_only():
    # POST /turn has no login (decision 16), and neither has the Kiezstrom mock CRM (Spec C2,
    # decision 1). A port published without an address is open to the network.
    services = plain_yaml.read(COMPOSE_FILE.read_text())["services"]

    ports = {name: service.get("ports", []) for name, service in services.items()}
    assert ports == {"kiezstrom-crm": ["127.0.0.1:8080:8080"], "runtime": ["127.0.0.1:8000:8000"]}
    assert all("network_mode" not in service for service in services.values())


def test_the_runtime_is_started_only_once_the_mock_crm_answers():
    # Spec C2, decision 9: the mock CRM has a health check, and the runtime waits for it.
    services = plain_yaml.read(COMPOSE_FILE.read_text())["services"]

    assert services["kiezstrom-crm"]["healthcheck"]["test"] == ["CMD", "/crm", "--check"]
    assert services["runtime"]["depends_on"] == {"kiezstrom-crm": {"condition": "service_healthy"}}


def test_the_compose_file_holds_no_key():
    # Each key is passed on by name from `.env`; the only default the file may give is none.
    text = COMPOSE_FILE.read_text()

    assert re.findall(r"\$\{(?:ANTHROPIC|OPENAI)_API_KEY[^}]*\}", text) == [
        "${ANTHROPIC_API_KEY:-}",
        "${OPENAI_API_KEY:-}",
    ]
    assert not re.search(r"sk-[A-Za-z0-9]", text)


def test_the_compose_file_loads_the_skeleton_agent_unless_another_agent_definition_is_set():
    runtime = plain_yaml.read(COMPOSE_FILE.read_text())["services"]["runtime"]

    assert runtime["command"] == ["${AGENT_DEFINITION:-examples/agents/skeleton.md}"]
    assert (REPOSITORY / "examples/agents/skeleton.md").is_file()
