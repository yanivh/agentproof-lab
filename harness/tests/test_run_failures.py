"""`agentproof run` against a Scripted agent that misbehaves (Spec C1, decision 12; criteria 8 to 12).

Each test runs the command, then reads the exit code, the messages and the Run file.
"""

import json
import socket

from scripted_agent import Step, say

SCENARIO_SET = """\
name: skeleton
version: "1"
languages: [en]
max_turns: 6
personas: {}
use_cases:
  - id: what-do-i-owe
    intent: Find out the amount of the last invoice.
    caller_knows: {}
    good_outcome:
      - The agent names the amount.
    expected_handoff: none
    language: en
    caller_lines:
      - Hello.
      - What do I owe?
      - Thank you.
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

ALL_CALLER_LINES = ["Hello.", "What do I owe?", "Thank you.", "When are you open?"]


def run_file(folder):
    """The one Run file in the folder, as its path and its data."""
    (file,) = folder.glob("*.json")
    return file, json.loads(file.read_text())


def test_an_answer_with_a_wrong_field_ends_its_scenario_in_error_with_the_turn_and_the_field_named(
    agentproof, scripted_agent, tmp_path
):
    wrong = say("You owe 84.20 euros.", details={"tool_calls": [{"name": "get_invoice", "arguments": "K-1", "result": {}}]})
    agent = scripted_agent({"What do I owe?": wrong})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    message = "Turn 2: details.tool_calls[0].arguments must be an object, got text."
    assert f"what-do-i-owe.fixed: {message}" in result.stdout
    assert "Traceback" not in result.stderr
    # The conversation ends at the wrong answer, and the Run goes on with the next Scenario.
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    file, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["stop_rule"], failed["message"]) == ("error", "error", message)
    # The caller line that was sent is in the transcript. The wrong answer is not: only what
    # passed the Adapter contract is.
    assert [(turn["caller_line"], turn["agent_lines"]) for turn in failed["turns"]] == [
        ("Hello.", ["I heard: Hello."]),
        ("What do I owe?", []),
    ]
    wrong_turn = failed["turns"][1]
    assert (wrong_turn["ended"], wrong_turn["details"]) == (None, None)
    assert wrong_turn["round_trip_ms"] > 0
    assert "what-do-i-owe.fixed: error, 2 turns (an error)" in result.stdout
    assert went_through["result"] == "partly checked"
    assert run["stopped_early"] is False
    assert agentproof("check", file).returncode == 0


def test_a_late_answer_ends_its_scenario_in_error_and_the_turn_is_not_sent_again(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"What do I owe?": Step(say("You owe 84.20 euros."), delay_seconds=1.5)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text("turn_time_limit_seconds: 0.3\n")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml")

    assert result.returncode == 1
    message = "Turn 2: the agent did not answer within 0.3 seconds."
    assert f"what-do-i-owe.fixed: {message}" in result.stdout
    # The late turn is sent once, the rest of its conversation is not sent, and the Run goes on.
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    file, run = run_file(tmp_path / "runs")
    late, went_through = run["scenarios"]
    assert (late["result"], late["stop_rule"], late["message"]) == ("error", "error", message)
    # The late turn's caller line was sent, so it is in the transcript, with no agent line.
    assert [(turn["caller_line"], turn["agent_lines"]) for turn in late["turns"]] == [
        ("Hello.", ["I heard: Hello."]),
        ("What do I owe?", []),
    ]
    assert late["turns"][1]["round_trip_ms"] is None
    assert 300 <= late["duration_ms"] < 1400
    assert went_through["result"] == "partly checked"
    assert agentproof("check", file).returncode == 0


def test_the_time_limit_holds_for_the_whole_turn_when_the_answer_trickles_in(agentproof, scripted_agent, tmp_path):
    # Every byte comes well inside the limit, and the whole answer takes about 4 seconds.
    agent = scripted_agent({"What do I owe?": Step(say("You owe 84.20 euros."), seconds_between_bytes=0.05)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text("turn_time_limit_seconds: 0.5\n")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml")

    assert result.returncode == 1
    message = "Turn 2: the agent did not answer within 0.5 seconds."
    assert f"what-do-i-owe.fixed: {message}" in result.stdout
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    _, run = run_file(tmp_path / "runs")
    late, went_through = run["scenarios"]
    assert (late["result"], late["stop_rule"], late["message"]) == ("error", "error", message)
    assert 500 <= late["duration_ms"] < 1600
    assert went_through["result"] == "partly checked"


def an_address_with_no_agent():
    """A Base address on this computer at which nothing answers."""
    with socket.socket() as taken:
        taken.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{taken.getsockname()[1]}"


def test_with_no_agent_at_the_address_the_run_stops_at_once_and_writes_no_transcript(agentproof, tmp_path):
    base_address = an_address_with_no_agent()
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", base_address)

    assert result.returncode == 1
    assert result.stderr == f"Cannot reach the agent at {base_address}: Connection refused. Is it running?\n"
    # It stops at the first turn: no Scenario is reported, and no Run file is written.
    assert "fixed" not in result.stdout
    assert "Run file" not in result.stdout
    assert not (tmp_path / "runs").exists()


def test_every_wrong_field_of_an_answer_is_named(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"Hello.": Step({"messages": "Hello!", "details": {"verified": "yes"}})})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    _, run = run_file(tmp_path / "runs")
    assert run["scenarios"][0]["message"] == (
        'Turn 1: ended is missing. details.verified must be true or false, got "yes". '
        "messages must be a list, got text."
    )


def test_an_answer_that_is_not_an_object_is_a_wrong_answer(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"Hello.": Step(["Hello!"])})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    _, run = run_file(tmp_path / "runs")
    assert run["scenarios"][0]["message"] == "Turn 1: the answer must be an object, got a list."
    assert agent.caller_lines == ["Hello.", "When are you open?"]


def test_an_answer_with_a_status_other_than_200_is_a_failed_turn_even_when_its_body_is_right(
    agentproof, scripted_agent, tmp_path
):
    agent = scripted_agent({"What do I owe?": Step(say("You owe 84.20 euros."), status=201)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    _, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["message"]) == ("error", "Turn 2: the agent answered with HTTP status 201.")
    assert [turn["caller_line"] for turn in failed["turns"]] == ["Hello.", "What do I owe?"]
    assert went_through["result"] == "partly checked"


def a_broken_answer(sent):
    """A step whose HTTP answer is these bytes and nothing more, before the connection is closed."""
    return Step(None, raw=sent)


def test_an_answer_that_is_cut_off_is_a_failed_turn_and_the_run_file_is_written(agentproof, scripted_agent, tmp_path):
    cut_off = b'HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: 200\r\n\r\n{"messages": ["You o'
    agent = scripted_agent({"What do I owe?": a_broken_answer(cut_off)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    message = "Turn 2: the answer was cut off before its end."
    assert f"what-do-i-owe.fixed: {message}" in result.stdout
    # The turn is not sent again, and the Run goes on with the next Scenario.
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    file, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["stop_rule"], failed["message"]) == ("error", "error", message)
    assert [(turn["caller_line"], turn["agent_lines"]) for turn in failed["turns"]] == [
        ("Hello.", ["I heard: Hello."]),
        ("What do I owe?", []),
    ]
    assert went_through["result"] == "partly checked"
    assert agentproof("check", file).returncode == 0


def test_an_answer_that_is_not_http_is_a_failed_turn_and_the_run_file_is_written(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"What do I owe?": a_broken_answer(b"this is not HTTP\r\n\r\n")})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    message = "Turn 2: the answer is not valid HTTP."
    assert f"what-do-i-owe.fixed: {message}" in result.stdout
    assert agent.caller_lines == ["Hello.", "What do I owe?", "When are you open?"]
    _, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["message"]) == ("error", message)
    assert went_through["result"] == "partly checked"


def test_an_agent_that_hangs_up_on_the_first_turn_was_reached_so_the_run_goes_on(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent({"Hello.": a_broken_answer(b"")})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert "Cannot reach the agent" not in result.stderr
    assert agent.caller_lines == ["Hello.", "When are you open?"]
    _, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["message"]) == ("error", "Turn 1: the agent closed the connection without an answer.")
    assert went_through["result"] == "partly checked"


def test_an_unexpected_error_in_one_scenario_does_not_lose_the_run_file(agentproof, scripted_agent, tmp_path):
    # Lists nested this deep are JSON that Python's reader gives up on: an error nobody planned for.
    too_deep = b"[" * 200_000 + b"]" * 200_000
    head = b"HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: %d\r\n\r\n" % len(too_deep)
    agent = scripted_agent({"When are you open?": a_broken_answer(head + too_deep)})
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    assert "Traceback" not in result.stderr
    file, run = run_file(tmp_path / "runs")
    played, failed = run["scenarios"]
    assert played["result"] == "partly checked"
    assert [turn["caller_line"] for turn in played["turns"]] == ["Hello.", "What do I owe?", "Thank you."]
    assert (failed["result"], failed["stop_rule"]) == ("error", "error")
    assert failed["message"].startswith("Turn 1: agentproof failed with an error it did not expect (RecursionError")
    assert agentproof("check", file).returncode == 0


def test_without_a_label_the_agent_version_is_unknown_and_unconfirmed(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(agent_version=None)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    file, run = run_file(tmp_path / "runs")
    assert (run["agent"]["version"], run["agent"]["version_confirmed"]) == ("unknown", False)
    assert "-unknown-" in file.name
    assert "Agent version: unknown (unconfirmed: the agent reported none)" in result.stdout


WITH_A_USE_CASE_FOR_SIMULATED_CALLERS = SCENARIO_SET.replace(
    "personas: {}", "personas:\n  calm:\n    description: Speaks slowly."
) + """\
  - id: bill-higher
    intent: Understand why the bill went up.
    caller_knows: {}
    good_outcome:
      - The agent explains the new price.
    expected_handoff: none
"""


def test_an_agent_version_that_changes_during_the_run_fails_the_run(agentproof, scripted_agent, tmp_path):
    changed = {**say("You owe 84.20 euros."), "agent_version": "scripted@000000000002"}
    agent = scripted_agent({"What do I owe?": changed}, agent_version="scripted@000000000001")
    (tmp_path / "set.yaml").write_text(WITH_A_USE_CASE_FOR_SIMULATED_CALLERS)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    change = "the Agent version changed from scripted@000000000001 to scripted@000000000002"
    assert result.stderr == f"The Run failed: {change}. A Run tests one Agent version.\n"
    # Nothing more is sent once the change is seen.
    assert agent.caller_lines == ["Hello.", "What do I owe?"]
    file, run = run_file(tmp_path / "runs")
    assert agentproof("check", file).returncode == 0
    assert run["agent"] == {
        "base_address": agent.base_address,
        "version": "scripted@000000000001",
        "version_confirmed": True,
    }
    assert run["stopped_early"] is True
    assert run["stopped_early_reason"] == f"At turn 2 of what-do-i-owe.fixed, {change}."
    changed_in, never_started, for_simulated_callers = run["scenarios"]
    assert (changed_in["result"], changed_in["stop_rule"]) == ("error", "error")
    assert changed_in["message"] == f"Turn 2: {change}."
    # The answer that carried the new version is kept: it shows what the agent said.
    assert [turn["caller_line"] for turn in changed_in["turns"]] == ["Hello.", "What do I owe?"]
    assert (never_started["id"], never_started["result"], never_started["turns"]) == ("opening-hours.fixed", "not run", [])
    assert never_started["message"] == "Not run. The Run stopped early."
    assert (for_simulated_callers["id"], for_simulated_callers["result"]) == ("bill-higher.calm.en", "not run")
    assert for_simulated_callers["message"] == "Not run. The Run stopped early."
    assert "opening-hours: not run. The Run stopped early." in result.stdout


def test_the_same_agent_version_in_every_answer_is_no_change(agentproof, scripted_agent, tmp_path):
    same = {**say("You owe 84.20 euros."), "agent_version": "scripted@000000000001"}
    agent = scripted_agent({"What do I owe?": same}, agent_version="scripted@000000000001")
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    _, run = run_file(tmp_path / "runs")
    assert run["stopped_early"] is False
