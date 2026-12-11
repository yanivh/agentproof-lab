"""Every test runs the `agentproof` command and reads its exit code and messages."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
COMMAND = Path(sys.executable).parent / "agentproof"


def run_file(folder):
    """The one Run file in the folder, as its path and its data."""
    (file,) = folder.glob("*.json")
    return file, json.loads(file.read_text())


@pytest.fixture
def agentproof(tmp_path):
    """Run the installed `agentproof` command, by default from a throwaway folder.

    `env` adds environment variables to the ones the tests run with.
    """

    def run(*arguments, cwd=tmp_path, env=None):
        return subprocess.run(
            [str(COMMAND), *map(str, arguments)],
            cwd=cwd,
            env={**os.environ, **(env or {})},
            capture_output=True,
            text=True,
            timeout=60,
        )

    return run


@pytest.fixture
def scripted_agent():
    """Start a Scripted agent with this script. Every agent is stopped after the test."""
    from scripted_agent import DEFAULT_AGENT_VERSION, ScriptedAgent

    started = []

    def start(script=None, agent_version=DEFAULT_AGENT_VERSION):
        agent = ScriptedAgent(script or {}, agent_version).start()
        started.append(agent)
        return agent

    yield start
    for agent in started:
        agent.stop()
