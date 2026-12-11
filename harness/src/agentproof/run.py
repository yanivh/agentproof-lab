"""`agentproof run` in C1: sends the fixed caller lines of a Scenario set to an agent (Spec C1, decision 12).

Nothing is scored yet. A conversation that went through gets the Scenario result
"partly checked": nothing failed, and no Rule check and no Judge has looked at it.
It is never "pass", because absent means "not checked".
"""

import sys
import time
import uuid
from datetime import datetime, timezone

from agentproof import adapter, contracts, run_file

NOT_RUN_NOTE = "It has no caller_lines, and Simulated callers arrive with C6."
STOPPED_EARLY_NOTE = "The Run stopped early."

_STOP_RULE_WORDS = {
    "lines_sent": "the last caller line was sent",
    "agent_ended": "the agent ended the conversation",
    "error": "an error",
}


def run(scenario_set, base_address, configuration, label, out, say=print):
    """Run the Scenario set against the agent and write the Run file.

    `label` is the engineer's name for the Agent version, used when the agent
    reports none. `say` takes each line of the progress. Returns the exit code.
    """
    run_id = str(uuid.uuid4())
    started = datetime.now(timezone.utc)
    say(f"Run {run_id[:6]}: Scenario set {scenario_set.name}, version {scenario_set.version}, against {base_address}")

    reported_versions = []
    scenarios = []
    first_of_run = True
    failure = None  # Why the Run failed and stopped early, when it did.
    stopped_early_reason = None
    for use_case in scenario_set.use_cases:
        if failure:
            say(f"{use_case['id']}: not run. {STOPPED_EARLY_NOTE}")
            scenarios.extend(_not_run(use_case, scenario_set, STOPPED_EARLY_NOTE))
        elif "caller_lines" in use_case:
            try:
                scenario = _fixed_conversation(
                    use_case, base_address, configuration, reported_versions, first_of_run=first_of_run
                )
            except adapter.AgentUnreachable as cause:
                # Nothing was sent, so there is no transcript and no Run file to write.
                print(f"Cannot reach the agent at {base_address}: {cause}. Is it running?", file=sys.stderr)
                return 1
            first_of_run = False
            turns = len(scenario["turns"])
            line = f"{scenario['id']}: {scenario['result']}, {turns} {'turn' if turns == 1 else 'turns'}"
            say(f"{line} ({_STOP_RULE_WORDS[scenario['stop_rule']]})")
            if scenario["message"]:
                say(f"{scenario['id']}: {scenario['message']}")
            scenarios.append(scenario)
            failure = _version_change(reported_versions)
            if failure:
                # A Run tests one Agent version, so nothing more is sent to an agent that became another.
                stopped_early_reason = f"At turn {turns} of {scenario['id']}, {failure}."
        else:
            say(f"{use_case['id']}: not run. {NOT_RUN_NOTE}")
            scenarios.extend(_not_run(use_case, scenario_set))

    confirmed = bool(reported_versions)
    agent_version = reported_versions[0] if confirmed else label or "unknown"
    record = run_file.run_record(
        run_id=run_id,
        started=started,
        ended=datetime.now(timezone.utc),
        base_address=base_address,
        agent_version=agent_version,
        version_confirmed=confirmed,
        scenario_set=scenario_set,
        scenarios=scenarios,
        stopped_early_reason=stopped_early_reason,
    )
    file = run_file.write(out, run_file.file_name(started, agent_version, run_id), record)

    reported = "reported by the agent" if confirmed else "unconfirmed: the agent reported none"
    say(f"Agent version: {agent_version} ({reported})")
    say("Nothing is scored yet: Rule checks and the Judge arrive with C6.")
    say(f"Run file: {file}")
    if failure:
        print(f"The Run failed: {failure}. A Run tests one Agent version.", file=sys.stderr)
        return 1
    return 1 if any(scenario["result"] == "error" for scenario in scenarios) else 0


def _fixed_conversation(use_case, base_address, configuration, reported_versions, first_of_run=False):
    """Send a Use case's fixed caller lines in order, under a new conversation id.

    In the first conversation of the Run, `adapter.AgentUnreachable` is passed on
    when the first turn finds no agent, because no later turn would find one either.
    """
    conversation_id = str(uuid.uuid4())
    turns = []
    result, message, stop_rule = "partly checked", None, "lines_sent"
    started = time.perf_counter()
    for caller_line in use_case["caller_lines"]:
        answer = None
        try:
            answer = adapter.send_turn(
                base_address,
                conversation_id,
                caller_line,
                headers=configuration.headers,
                time_limit_seconds=configuration.turn_time_limit_seconds,
            )
            problem = " ".join(_problems_of(answer.body))
        except adapter.AgentUnreachable as unreachable:
            if first_of_run and not turns:
                raise
            # The caller line was never handed over, so the transcript does not hold it.
            result, message, stop_rule = "error", f"Turn {len(turns) + 1}: {unreachable}.", "error"
            break
        except adapter.TurnFailed as failure:
            problem = f"{failure}."
        except Exception as error:
            # A fault of agentproof's own. It ends this conversation only, so that the Run file
            # is still written with every Scenario that was played (decision 12).
            problem = f"agentproof failed with an error it did not expect ({type(error).__name__}: {error})."
        if problem:
            # The caller line was sent, so the transcript holds it (decision 5). What came back is
            # left out: the transcript holds only agent lines that the Adapter contract allows.
            turns.append(run_file.failed_turn_record(caller_line, answer))
            result, message, stop_rule = "error", f"Turn {len(turns)}: {problem}", "error"
            break
        turns.append(run_file.turn_record(caller_line, answer))
        if "agent_version" in answer.body:
            reported_versions.append(answer.body["agent_version"])
            change = _version_change(reported_versions)
            if change:
                # The answer is kept as a turn: it is a right answer, and it shows what the agent said.
                result, message, stop_rule = "error", f"Turn {len(turns)}: {change}.", "error"
                break
        if answer.body["ended"] is not None:
            stop_rule = "agent_ended"
            break
    return run_file.scenario_record(
        id=_fixed_id(use_case),
        use_case=use_case,
        language=use_case["language"],
        result=result,
        message=message,
        stop_rule=stop_rule,
        duration_ms=round((time.perf_counter() - started) * 1000, 1),
        turns=turns,
    )


def _version_change(reported_versions):
    """Say how the Agent version changed during the Run, or None when every answer reported the same one.

    An answer that reports no version says nothing, so it is no change.
    """
    if not reported_versions:
        return None
    first, last = reported_versions[0], reported_versions[-1]
    return None if first == last else f"the Agent version changed from {first} to {last}"


def _fixed_id(use_case):
    """The id of the one Scenario of a Use case with fixed caller lines."""
    return f"{use_case['id']}.fixed"


def _problems_of(body):
    """One sentence per problem of an answer under the Adapter contract, each naming its field."""
    problems = contracts.problems("adapter", body, part="answer")
    if not isinstance(body, dict):
        # There is no field to name, and "the file" is not what an agent sends.
        return [problem.replace("the file ", "the answer ", 1) for problem in problems]
    return problems


def _not_run(use_case, scenario_set, note=NOT_RUN_NOTE):
    """The Scenarios of a Use case that was not run: one, or without fixed caller lines one per Persona and language."""
    if "caller_lines" in use_case:
        return [
            run_file.scenario_record(
                id=_fixed_id(use_case),
                use_case=use_case,
                language=use_case["language"],
                result="not run",
                message=f"Not run. {note}",
            )
        ]
    # A set without Personas has no Scenario for this Use case. It is still listed, once per
    # language and with no Persona, so that a Use case never vanishes from the Run file.
    return [
        run_file.scenario_record(
            id=f"{use_case['id']}.{language}" if persona is None else f"{use_case['id']}.{persona}.{language}",
            use_case=use_case,
            persona=persona,
            language=language,
            result="not run",
            message=f"Not run. {note}",
        )
        for persona in scenario_set.personas or [None]
        for language in scenario_set.languages
    ]
