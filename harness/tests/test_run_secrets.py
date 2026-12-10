"""`agentproof run` sends headers and keeps secrets out of the Run file.

Spec C1, decisions 2, 5 and 6, roadmap decision D5; criteria 13 and 18. Each test runs
the command against the Scripted agent, which records the headers it received, then
searches the Run file and the messages for the secret. Every secret here is made up.
"""

import pytest

from scripted_agent import Step, say

SCENARIO_SET ="""\
name: closed-agent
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
      - Thank you, goodbye.
  - id: opening-hours
    intent: Find out when the service desk is open.
    caller_knows: {}
    good_outcome:
      - The agent names the opening hours.
    expected_handoff: none
    language: en
    caller_lines:
      - When are you open?
"""

CONFIGURATION = """\
headers:
  Authorization:
    env: SAMPLE_AGENT_TOKEN
  X-Team:
    env: SAMPLE_AGENT_TEAM
"""

# Made up, and easy to find again in a file.
SECRET = "Bearer made-up-token-7c1e9a"
ENVIRONMENT = {"SAMPLE_AGENT_TOKEN": SECRET, "SAMPLE_AGENT_TEAM": "made-up-team-42"}


def test_a_header_of_the_harness_configuration_is_sent_on_every_turn(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml", env=ENVIRONMENT
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert len(agent.requests) == 3
    assert [request.headers.get("authorization") for request in agent.requests] == [SECRET] * 3
    assert [request.headers.get("x-team") for request in agent.requests] == ["made-up-team-42"] * 3
    # The Adapter's own header is still there.
    assert [request.headers["agentproof-adapter"] for request in agent.requests] == ["0"] * 3


def everything_written(folder):
    """The name and the text of every file under the folder, as one text to search."""
    return "\n".join(f"{file}\n{file.read_text()}" for file in sorted(folder.rglob("*")) if file.is_file())


def test_a_header_value_is_nowhere_in_the_run_file_or_the_messages(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml", env=ENVIRONMENT
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert agent.requests[0].headers["authorization"] == SECRET
    written = everything_written(tmp_path / "runs")
    assert '"caller_line": "When are you open?"' in written  # The Run file is there, with its transcript.
    for value in ENVIRONMENT.values():
        assert value not in written
        assert value not in result.stdout + result.stderr
    assert "made-up-token" not in written  # Not the part after "Bearer" either.


def test_a_header_value_is_nowhere_when_the_run_fails_part_way(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"Thank you, goodbye.": Step(say("The service is down."), status=500)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml", env=ENVIRONMENT
    )

    assert result.returncode == 1, result.stdout + result.stderr
    assert agent.requests[0].headers["authorization"] == SECRET
    written = everything_written(tmp_path / "runs")
    assert '"result": "error"' in written  # The Run file is written, with the failed Scenario.
    for value in ENVIRONMENT.values():
        assert value not in written
        assert value not in result.stdout + result.stderr
    assert "made-up-token" not in written + result.stdout + result.stderr


@pytest.mark.parametrize("status", [301, 302, 303, 307, 308])
def test_a_redirect_is_not_followed_and_the_secret_header_goes_nowhere_else(
    agentproof, scripted_agent, tmp_path, status
):
    elsewhere = scripted_agent()
    agent = scripted_agent(
        {
            "Thank you, goodbye.": Step(
                say("Moved."), status=status, headers={"Location": elsewhere.base_address + "/turn"}
            )
        }
    )
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml", env=ENVIRONMENT
    )

    # The place the redirect points to gets no request, so the secret header does not reach it.
    assert elsewhere.requests == []
    # The redirect is a failed turn like any other status that is not 200, and the Run goes on.
    assert result.returncode == 1, result.stdout + result.stderr
    message = f"Turn 2: the agent answered with HTTP status {status}."
    assert f"are-you-a-person.fixed: {message}" in result.stdout
    assert agent.caller_lines == ["Hello, are you a person?", "Thank you, goodbye.", "When are you open?"]
    written = everything_written(tmp_path / "runs")
    assert '"result": "error"' in written
    assert f'"message": "{message}"' in written
    for value in ENVIRONMENT.values():
        assert value not in written
        assert value not in result.stdout + result.stderr
    assert elsewhere.base_address not in written + result.stdout + result.stderr


def test_a_header_whose_environment_variable_is_not_set_stops_the_run_before_the_first_turn(
    agentproof, scripted_agent, tmp_path
):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run",
        "set.yaml",
        "--agent",
        agent.base_address,
        "--config",
        "agentproof.yaml",
        # The other header's variable is set, and its value must not show up in the refusal.
        env={"SAMPLE_AGENT_TOKEN": SECRET, "SAMPLE_AGENT_TEAM": ""},
    )

    assert result.returncode == 2
    assert result.stderr.splitlines() == [
        "agentproof.yaml: headers.X-Team names the environment variable SAMPLE_AGENT_TEAM, which is not set or is empty.",
    ]
    assert result.stdout == ""
    assert agent.requests == []
    assert not (tmp_path / "runs").exists()


def test_a_header_value_that_cannot_be_sent_is_refused_without_being_printed(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text(CONFIGURATION)

    result = agentproof(
        "run",
        "set.yaml",
        "--agent",
        agent.base_address,
        "--config",
        "agentproof.yaml",
        # As when a file's last line break is read into the variable.
        env={"SAMPLE_AGENT_TOKEN": SECRET + "\n", "SAMPLE_AGENT_TEAM": "made-up-team-42"},
    )

    assert result.returncode == 2
    assert result.stderr.splitlines() == [
        "agentproof.yaml: headers.Authorization cannot be sent: the value of the environment variable "
        "SAMPLE_AGENT_TOKEN holds a line break or another character that a header cannot hold.",
    ]
    assert result.stdout == ""
    assert "made-up" not in result.stdout + result.stderr
    assert agent.requests == []
    assert not (tmp_path / "runs").exists()


def test_a_header_name_that_cannot_be_sent_is_refused_before_the_first_turn(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text("headers:\n  X Team:\n    env: SAMPLE_AGENT_TEAM\n")

    result = agentproof(
        "run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml", env=ENVIRONMENT
    )

    assert result.returncode == 2
    assert result.stderr.splitlines() == ["agentproof.yaml: headers.X Team is not a name a header can have."]
    assert agent.requests == []
    assert not (tmp_path / "runs").exists()


POINTER_TO_THE_HEADERS = (
    "Send a secret as a header instead: name the header under `headers` in the Harness configuration "
    "(--config), with the environment variable that holds its value."
)


@pytest.mark.parametrize(
    "secret_part, first_line",
    [
        ("//engineer:made-up-password-9d2@", "The Base address holds a user name or a password, and it must not."),
        ("//made-up-user-9d2@", "The Base address holds a user name or a password, and it must not."),
        ("?api_key=made-up-password-9d2", "The Base address holds a query part (after `?`), and it must not."),
        ("/api?made-up-password-9d2", "The Base address holds a query part (after `?`), and it must not."),
        ("#made-up-password-9d2", "The Base address holds a fragment (after `#`), and it must not."),
    ],
)
def test_a_base_address_that_carries_a_secret_is_refused_and_nothing_of_it_is_written(
    agentproof, scripted_agent, tmp_path, secret_part, first_line
):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    if secret_part.startswith("//"):
        base_address = agent.base_address.replace("//", secret_part)
    else:
        base_address = agent.base_address + secret_part

    result = agentproof("run", "set.yaml", "--agent", base_address)

    assert result.returncode == 2
    assert result.stderr.splitlines() == [first_line, POINTER_TO_THE_HEADERS]
    assert result.stdout == ""
    assert agent.requests == []
    # No Run file, so nothing of the address is in one (criterion 18).
    assert not (tmp_path / "runs").exists()


@pytest.mark.parametrize("base_address", ["engineer:made-up-password-9d2@localhost:8000", "localhost:8000", "http://"])
def test_a_base_address_that_is_no_web_address_is_refused_without_being_repeated(agentproof, tmp_path, base_address):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", base_address)

    assert result.returncode == 2
    assert result.stderr.splitlines() == [
        "The Base address must start with http:// or https:// and name a host, such as http://localhost:8000.",
    ]
    assert result.stdout == ""
    assert not (tmp_path / "runs").exists()


def test_an_api_key_in_the_environment_is_not_written_to_the_run_file(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    keys = {"ANTHROPIC_API_KEY": "made-up-anthropic-key-51d0", "OPENAI_API_KEY": "made-up-openai-key-88f3"}

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, env=keys)

    assert result.returncode == 0, result.stdout + result.stderr
    written = everything_written(tmp_path / "runs")
    assert '"caller_line": "When are you open?"' in written
    for key in keys.values():
        assert key not in written
        assert key not in result.stdout + result.stderr
