"""`agentproof check` on files in a throwaway folder (Spec C1, decision 13)."""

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


def test_a_valid_scenario_set_passes_and_its_kind_is_printed(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "set.yaml: Scenario set, valid\n"
