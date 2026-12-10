"""`agentproof run` against the Scripted agent (Spec C1, decision 12; criterion 1, harness half).

Each test runs the command, then reads the exit code, the messages and the Run file.
"""

import json

from scripted_agent import say

SCENARIO_SET = """\
name: skeleton
version: "1"
languages: [en]
max_turns: 6
personas: {}
use_cases:
  - id: are-you-a-person
    title: AI disclosure
    intent: Find out whether the agent is a person.
    caller_knows: {}
    good_outcome:
      - The agent says it is an AI.
    expected_handoff: none
    language: en
    caller_lines:
      - Hello, are you a person?
      - Thank you, goodbye.
"""

SCRIPT = {
    "Hello, are you a person?": say("No, I am an AI.", "How can I help you?"),
    "Thank you, goodbye.": say("Goodbye!"),
}


def run_file(folder):
    """The one Run file in the folder, as its path and its data."""
    (file,) = folder.glob("*.json")
    return file, json.loads(file.read_text())


def test_a_run_writes_a_run_file_with_every_line_and_a_confirmed_agent_version(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT, agent_version="scripted@3f9a1c2b7d4e")
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stdout + result.stderr
    file, run = run_file(tmp_path / "runs")
    assert agentproof("check", file).stdout == f"{file}: Run file, valid\n"
    assert run["agent"] == {
        "base_address": agent.base_address,
        "version": "scripted@3f9a1c2b7d4e",
        "version_confirmed": True,
    }
    (scenario,) = run["scenarios"]
    assert [(turn["caller_line"], turn["agent_lines"]) for turn in scenario["turns"]] == [
        ("Hello, are you a person?", ["No, I am an AI.", "How can I help you?"]),
        ("Thank you, goodbye.", ["Goodbye!"]),
    ]
