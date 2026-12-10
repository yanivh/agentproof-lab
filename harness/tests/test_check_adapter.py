"""`agentproof check --kind adapter` on one turn of an agent (Spec C1, decision 13).

The file holds one turn: the `request` the harness sent and the `answer` the agent gave.
"""

import json

TURN = {
    "request": {"conversation_id": "c-1", "text": "Hello, are you a person?"},
    "answer": {"messages": ["No, I am an AI. How can I help you?"], "ended": None},
}


def test_a_valid_turn_passes_when_the_kind_is_forced(agentproof, tmp_path):
    (tmp_path / "turn.json").write_text(json.dumps(TURN))

    result = agentproof("check", "--kind", "adapter", "turn.json")

    assert result.stdout == "turn.json: Adapter turn, valid\n"
    assert result.returncode == 0


def test_a_wrong_field_of_the_answer_is_named(agentproof, tmp_path):
    turn = {"request": TURN["request"], "answer": {"messages": ["Goodbye."], "ended": True}}
    (tmp_path / "turn.json").write_text(json.dumps(turn))

    result = agentproof("check", "--kind", "adapter", "turn.json")

    assert result.stdout.splitlines() == [
        "turn.json: Adapter turn, 1 problem",
        'turn.json: answer.ended must be empty, "handoff" or "completed", got true.',
    ]
    assert result.returncode == 1


def test_a_turn_is_never_told_from_the_file_because_a_json_file_is_a_run_file(agentproof, tmp_path):
    (tmp_path / "turn.json").write_text(json.dumps(TURN))

    result = agentproof("check", "turn.json")

    assert result.stdout.splitlines()[0].startswith("turn.json: Run file, ")
    assert result.returncode == 1


def test_the_help_says_that_a_turn_is_checked_only_with_kind_adapter(agentproof):
    result = agentproof("check", "--help")

    assert "--kind adapter" in " ".join(result.stdout.split())
