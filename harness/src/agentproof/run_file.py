"""Writes the Run file: the record of one Run, as one JSON file (ADR-0007; Spec C1, decision 5).

Every Scenario holds the same fields, and so does every turn, so that DuckDB reads
the file without a conversion step. A field that is null was not recorded: it never
means zero and never means passed. Header values and API keys are never written here.
"""

import json
import re
from importlib import metadata
from pathlib import Path

RUN_FILE_VERSION = 0


def time_text(moment):
    """A time in UTC as the Run file writes it, such as 2026-12-10T09:30:00.250Z."""
    return moment.strftime("%Y-%m-%dT%H:%M:%S.") + f"{moment.microsecond // 1000:03d}Z"


def label_of(agent_version):
    """The Agent version up to its @, with only letters, digits and hyphens kept, or `unknown`."""
    return re.sub(r"[^A-Za-z0-9-]", "", agent_version.split("@")[0]) or "unknown"


def file_name(started, agent_version, run_id):
    """`<start time in UTC>-<label>-<first 6 characters of the Run id>.json`."""
    return f"{started.strftime('%Y%m%dT%H%M%SZ')}-{label_of(agent_version)}-{run_id[:6]}.json"


def run_record(
    *, run_id, started, ended, base_address, agent_version, version_confirmed, scenario_set, scenarios,
    stopped_early_reason=None,
):
    """The record of the Run. `stopped_early_reason` is one sentence, given when the Run did not run every Scenario."""
    return {
        "run_file_version": RUN_FILE_VERSION,
        "run_id": run_id,
        "started_at": time_text(started),
        "ended_at": time_text(ended),
        "harness_version": metadata.version("agentproof"),
        "agent": {
            "base_address": base_address,
            "version": agent_version,
            "version_confirmed": version_confirmed,
        },
        "scenario_set": {
            "name": scenario_set.name,
            "version": scenario_set.version,
            "content_hash": scenario_set.content_hash,
        },
        # Filled from Spec C6 on.
        "simulated_caller": None,
        "judge": None,
        "cost": None,
        "stopped_early": stopped_early_reason is not None,
        "stopped_early_reason": stopped_early_reason,
        "scenarios": scenarios,
    }


def scenario_record(*, id, use_case, language, persona=None, result, message=None, stop_rule=None, duration_ms=None, turns=()):
    return {
        "id": id,
        "use_case": use_case["id"],
        "title": use_case.get("title"),
        "persona": persona,
        "language": language,
        "result": result,
        "message": message,
        # No Rule check and no Judge runs before Spec C6. An empty list is "none ran", never "all passed".
        "checks": [],
        "judge_scores": [],
        "refused_protected_tool_calls": None,
        "stop_rule": stop_rule,
        "duration_ms": duration_ms,
        "turns": list(turns),
    }


def turn_record(caller_line, answer):
    """One turn. The `details` are kept as the agent reported them.

    A field that is missing in `details` stays missing ("the agent does not report
    this") and an empty list stays an empty list ("reported, and there was none").
    Without `details`, the field is null.
    """
    return {
        "caller_line": caller_line,
        "agent_lines": answer.body["messages"],
        "ended": answer.body["ended"],
        "details": answer.body.get("details"),
        "round_trip_ms": answer.round_trip_ms,
    }


def failed_turn_record(caller_line, answer=None):
    """A turn whose caller line was sent and that brought no answer the Adapter contract allows.

    It holds no agent line. The Scenario's message says what went wrong. `answer` is
    what came back, when anything did: only its round-trip time is kept.
    """
    return {
        "caller_line": caller_line,
        "agent_lines": [],
        "ended": None,
        "details": None,
        "round_trip_ms": answer.round_trip_ms if answer else None,
    }


def write(folder, name, record):
    """Write the Run file into the folder, which is made when it is not there, and return its path."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    file = folder / name
    file.write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return file
