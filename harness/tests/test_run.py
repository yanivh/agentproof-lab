"""`agentproof run` against the Scripted agent (Spec C1, decision 12; criterion 1, harness half).

Each test runs the command, then reads the exit code, the messages and the Run file.
"""

import hashlib
import json
import re
import uuid

import duckdb

from scripted_agent import Step, say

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


TWO_USE_CASES = SCENARIO_SET + """\
  - id: opening-hours
    intent: Find out when the service desk is open.
    caller_knows: {}
    good_outcome:
      - The agent names the opening hours.
    expected_handoff: none
    language: de
    caller_lines:
      - Wann haben Sie geöffnet?
"""


def test_each_request_is_a_post_to_turn_with_the_adapter_header(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    # A Base address may be given with a slash at its end.
    result = agentproof("run", "set.yaml", "--agent", agent.base_address + "/")

    assert result.returncode == 0, result.stderr
    assert [request.path for request in agent.requests] == ["/turn", "/turn"]
    assert [request.headers["agentproof-adapter"] for request in agent.requests] == ["0", "0"]
    assert [sorted(request.body) for request in agent.requests] == [["conversation_id", "text"]] * 2
    assert agent.caller_lines == ["Hello, are you a person?", "Thank you, goodbye."]


def test_the_lines_of_each_use_case_are_sent_in_order_under_a_conversation_id_of_its_own(
    agentproof, scripted_agent, tmp_path
):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(TWO_USE_CASES, encoding="utf-8")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    assert agent.caller_lines == ["Hello, are you a person?", "Thank you, goodbye.", "Wann haben Sie geöffnet?"]
    first, second, third = (request.body["conversation_id"] for request in agent.requests)
    assert first == second
    assert third != first
    _, run = run_file(tmp_path / "runs")
    assert [scenario["id"] for scenario in run["scenarios"]] == ["are-you-a-person.fixed", "opening-hours.fixed"]
    assert run["scenarios"][1]["turns"][0]["agent_lines"] == ["I heard: Wann haben Sie geöffnet?"]


def test_sending_stops_early_when_the_agent_ends_the_conversation(agentproof, scripted_agent, tmp_path):
    script = {"Hello, are you a person?": say("I will pass you to a colleague.", ended="handoff")}
    agent = scripted_agent(script)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    assert agent.caller_lines == ["Hello, are you a person?"]
    _, run = run_file(tmp_path / "runs")
    (scenario,) = run["scenarios"]
    assert scenario["stop_rule"] == "agent_ended"
    assert [turn["ended"] for turn in scenario["turns"]] == ["handoff"]
    assert "are-you-a-person.fixed: partly checked, 1 turn (the agent ended the conversation)" in result.stdout


WITH_A_USE_CASE_FOR_SIMULATED_CALLERS = (
    SCENARIO_SET.replace("languages: [en]", "languages: [de, en]").replace(
        "personas: {}", "personas:\n  calm:\n    description: Speaks slowly.\n  angry:\n    description: Is upset."
    )
    + """\
  - id: bill-higher
    title: A higher bill
    intent: Understand why the bill went up.
    caller_knows: {}
    good_outcome:
      - The agent explains the new price.
    expected_handoff: none
"""
)


def test_a_use_case_without_caller_lines_is_listed_as_not_run(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(WITH_A_USE_CASE_FOR_SIMULATED_CALLERS)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    assert "bill-higher: not run. It has no caller_lines, and Simulated callers arrive with C6." in result.stdout
    assert agent.caller_lines == ["Hello, are you a person?", "Thank you, goodbye."]
    file, run = run_file(tmp_path / "runs")
    assert agentproof("check", file).returncode == 0
    not_run = [scenario for scenario in run["scenarios"] if scenario["use_case"] == "bill-higher"]
    assert [scenario["id"] for scenario in not_run] == [
        "bill-higher.calm.de",
        "bill-higher.calm.en",
        "bill-higher.angry.de",
        "bill-higher.angry.en",
    ]
    assert not_run[0] == {
        "id": "bill-higher.calm.de",
        "use_case": "bill-higher",
        "title": "A higher bill",
        "persona": "calm",
        "language": "de",
        "result": "not run",
        "message": "Not run. It has no caller_lines, and Simulated callers arrive with C6.",
        "checks": [],
        "judge_scores": [],
        "refused_protected_tool_calls": None,
        "stop_rule": None,
        "duration_ms": None,
        "turns": [],
    }


def test_a_use_case_without_caller_lines_is_listed_as_not_run_when_the_set_has_no_personas(
    agentproof, scripted_agent, tmp_path
):
    agent = scripted_agent(SCRIPT)
    without_personas = WITH_A_USE_CASE_FOR_SIMULATED_CALLERS.replace(
        "personas:\n  calm:\n    description: Speaks slowly.\n  angry:\n    description: Is upset.", "personas: {}"
    )
    assert "personas: {}" in without_personas
    (tmp_path / "set.yaml").write_text(without_personas)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    assert "bill-higher: not run. It has no caller_lines, and Simulated callers arrive with C6." in result.stdout
    file, run = run_file(tmp_path / "runs")
    assert agentproof("check", file).returncode == 0
    # With no Persona to play it, the Use case is still listed: once per language, with no Persona.
    not_run = [scenario for scenario in run["scenarios"] if scenario["use_case"] == "bill-higher"]
    assert [(scenario["id"], scenario["persona"], scenario["language"]) for scenario in not_run] == [
        ("bill-higher.de", None, "de"),
        ("bill-higher.en", None, "en"),
    ]
    assert {(scenario["result"], scenario["message"]) for scenario in not_run} == {
        ("not run", "Not run. It has no caller_lines, and Simulated callers arrive with C6.")
    }
    by_use_case = duckdb.sql(
        f"""
        select scenario.use_case, scenario.result, count(*)
        from (select unnest(scenarios) as scenario from '{file}') group by all order by all
        """
    ).fetchall()
    assert by_use_case == [("are-you-a-person", "partly checked", 1), ("bill-higher", "not run", 2)]


def test_the_run_file_records_what_was_run(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    _, run = run_file(tmp_path / "runs")
    assert run["run_file_version"] == 0
    assert str(uuid.UUID(run["run_id"])) == run["run_id"]
    time_in_utc = r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z"
    assert re.fullmatch(time_in_utc, run["started_at"]) and re.fullmatch(time_in_utc, run["ended_at"])
    assert run["started_at"] <= run["ended_at"]
    assert run["harness_version"] == "0.0.0"
    assert run["scenario_set"] == {
        "name": "skeleton",
        "version": "1",
        "content_hash": "sha256:" + hashlib.sha256(SCENARIO_SET.encode()).hexdigest(),
    }
    assert run["stopped_early"] is False
    assert run["stopped_early_reason"] is None


def test_a_scenario_that_went_through_is_partly_checked_and_never_passed(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(TWO_USE_CASES, encoding="utf-8")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    _, run = run_file(tmp_path / "runs")
    first, second = run["scenarios"]
    turns = first.pop("turns")
    duration = first.pop("duration_ms")
    assert first == {
        "id": "are-you-a-person.fixed",
        "use_case": "are-you-a-person",
        "title": "AI disclosure",
        "persona": None,
        "language": "en",
        # Nothing failed, and no Rule check and no Judge has run: not checked is never passed.
        "result": "partly checked",
        "message": None,
        "checks": [],
        "judge_scores": [],
        "refused_protected_tool_calls": None,
        "stop_rule": "lines_sent",
    }
    assert duration >= sum(turn["round_trip_ms"] for turn in turns) > 0
    assert (second["title"], second["language"]) == (None, "de")
    assert (run["simulated_caller"], run["judge"], run["cost"]) == (None, None, None)
    assert "are-you-a-person.fixed: partly checked, 2 turns (the last caller line was sent)" in result.stdout
    assert "Nothing is scored yet: Rule checks and the Judge arrive with C6." in result.stdout


def test_a_turn_keeps_the_details_as_the_agent_reported_them(agentproof, scripted_agent, tmp_path):
    reported = {
        "tool_calls": [],
        "timings": {"total_ms": 12, "search_ms": 3.5},
        "usage": {"input_tokens": 212, "output_tokens": 14, "model": "example:scripted"},
        "a_field_of_a_later_version": {"kept": True},
    }
    script = {
        "Hello, are you a person?": Step(say("No, I am an AI.", details=reported), delay_seconds=0.05),
        "Thank you, goodbye.": say("Goodbye!"),
    }
    agent = scripted_agent(script)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 0, result.stderr
    file, run = run_file(tmp_path / "runs")
    with_details, without_details = run["scenarios"][0]["turns"]
    # tool_calls was reported as empty and stays an empty list; sources was not reported and stays missing.
    assert with_details["details"] == reported
    assert "sources" not in with_details["details"]
    assert without_details["details"] is None
    assert with_details["ended"] is None
    assert 50 <= with_details["round_trip_ms"] < 5000
    assert agentproof("check", file).returncode == 0


def test_the_run_file_is_named_by_start_time_label_and_run_id(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT, agent_version="Kiez_strom.v2-b@3f9a1c2b7d4e")
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--out", "kept/here")

    assert result.returncode == 0, result.stderr
    file, run = run_file(tmp_path / "kept" / "here")
    started = re.sub(r"[-:]|\.\d+", "", run["started_at"])
    assert re.fullmatch(r"\d{8}T\d{6}Z", started)
    assert file.name == f"{started}-Kiezstromv2-b-{run['run_id'][:6]}.json"
    assert f"Run file: kept/here/{file.name}" in result.stdout
    assert not (tmp_path / "runs").exists()


def test_duckdb_reads_the_run_file_without_a_conversion_step(agentproof, scripted_agent, tmp_path):
    details = {"tool_calls": [], "timings": {"total_ms": 12}}
    script = {**SCRIPT, "Hello, are you a person?": say("No, I am an AI.", details=details)}
    agent = scripted_agent(script, agent_version="scripted@3f9a1c2b7d4e")
    (tmp_path / "set.yaml").write_text(WITH_A_USE_CASE_FOR_SIMULATED_CALLERS)
    assert agentproof("run", "set.yaml", "--agent", agent.base_address).returncode == 0
    file, _ = run_file(tmp_path / "runs")

    rows = duckdb.sql(
        f"""
        with scenarios as (select agent.version as agent_version, unnest(scenarios) as scenario from '{file}'),
        turns as (select agent_version, scenario.id as id, scenario.result as result, unnest(scenario.turns) as turn
                  from scenarios)
        select agent_version, id, result, turn.caller_line, turn.agent_lines[1], turn.details.timings.total_ms
        from turns
        """
    ).fetchall()
    results = duckdb.sql(
        f"select scenario.result, count(*) from (select unnest(scenarios) as scenario from '{file}') group by all"
    ).fetchall()

    version, scenario = "scripted@3f9a1c2b7d4e", "are-you-a-person.fixed"
    assert rows == [
        (version, scenario, "partly checked", "Hello, are you a person?", "No, I am an AI.", 12),
        (version, scenario, "partly checked", "Thank you, goodbye.", "Goodbye!", None),
    ]
    assert sorted(results) == [("not run", 4), ("partly checked", 1)]


def test_an_invalid_scenario_set_stops_the_run_before_anything_is_sent(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET.replace("max_turns: 6", "max_turns: six"))

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 2
    assert result.stderr.splitlines() == [
        "set.yaml: Scenario set, 1 problem",
        'set.yaml: max_turns must be a whole number, got "six".',
    ]
    assert agent.requests == []
    assert not (tmp_path / "runs").exists()


def test_a_scenario_set_that_does_not_exist_is_an_invalid_input_file(agentproof, scripted_agent):
    result = agentproof("run", "missing.yaml", "--agent", scripted_agent().base_address)

    assert result.returncode == 2
    assert "missing.yaml: cannot be read: No such file or directory." in result.stderr


def test_an_invalid_harness_configuration_stops_the_run_before_anything_is_sent(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text("turn_time_limit_seconds: 0\n")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml")

    assert result.returncode == 2
    assert result.stderr.splitlines() == [
        "agentproof.yaml: Harness configuration, 1 problem",
        "agentproof.yaml: turn_time_limit_seconds must be more than 0, got 0.",
    ]
    assert agent.requests == []
    assert not (tmp_path / "runs").exists()


def test_a_run_takes_a_valid_harness_configuration(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)
    (tmp_path / "agentproof.yaml").write_text("turn_time_limit_seconds: 30\n")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--config", "agentproof.yaml")

    assert result.returncode == 0, result.stderr
    assert len(agent.requests) == 2


def test_run_without_an_agent_is_a_wrong_command_line(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml")

    assert result.returncode == 2
    assert "--agent" in result.stderr
    assert not (tmp_path / "runs").exists()


def test_the_label_names_the_agent_version_when_the_agent_reports_none(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT, agent_version=None)
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--agent-version", "billing bot v3")

    assert result.returncode == 0, result.stderr
    file, run = run_file(tmp_path / "runs")
    assert (run["agent"]["version"], run["agent"]["version_confirmed"]) == ("billing bot v3", False)
    assert "-billingbotv3-" in file.name
    assert "Agent version: billing bot v3 (unconfirmed: the agent reported none)" in result.stdout


def test_the_label_does_not_replace_the_version_the_agent_reports(agentproof, scripted_agent, tmp_path):
    agent = scripted_agent(SCRIPT, agent_version="scripted@3f9a1c2b7d4e")
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("run", "set.yaml", "--agent", agent.base_address, "--agent-version", "my-label")

    assert result.returncode == 0, result.stderr
    _, run = run_file(tmp_path / "runs")
    assert run["agent"]["version"] == "scripted@3f9a1c2b7d4e"
    assert run["agent"]["version_confirmed"] is True
    assert "Agent version: scripted@3f9a1c2b7d4e (reported by the agent)" in result.stdout


def test_a_failed_turn_ends_its_scenario_in_error_and_the_run_goes_on(agentproof, scripted_agent, tmp_path):
    script = {**SCRIPT, "Hello, are you a person?": Step({"error": "The LLM is overloaded."}, status=503)}
    agent = scripted_agent(script)
    (tmp_path / "set.yaml").write_text(TWO_USE_CASES, encoding="utf-8")

    result = agentproof("run", "set.yaml", "--agent", agent.base_address)

    assert result.returncode == 1
    # The failed turn is not sent again, and the rest of its conversation is not sent.
    assert agent.caller_lines == ["Hello, are you a person?", "Wann haben Sie geöffnet?"]
    file, run = run_file(tmp_path / "runs")
    failed, went_through = run["scenarios"]
    assert (failed["result"], failed["stop_rule"]) == ("error", "error")
    # The caller line was sent, so the transcript holds it, with nothing from the agent.
    assert failed["turns"] == [
        {"caller_line": "Hello, are you a person?", "agent_lines": [], "ended": None, "details": None, "round_trip_ms": None}
    ]
    assert failed["message"] == "Turn 1: the agent answered with HTTP status 503."
    assert went_through["result"] == "partly checked"
    assert "are-you-a-person.fixed: Turn 1: the agent answered with HTTP status 503." in result.stdout
    assert agentproof("check", file).returncode == 0
