"""`agentproof run` sends headers and keeps secrets out of the Run file.

Spec C1, decisions 2, 5 and 6, roadmap decision D5; criteria 13 and 18. Each test runs
the command against the Scripted agent, which records the headers it received, then
searches the Run file and the messages for the secret. Every secret here is made up.
"""

SCENARIO_SET = """\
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
