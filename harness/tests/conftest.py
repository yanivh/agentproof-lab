"""Every test runs the `agentproof` command and reads its exit code and messages."""

import subprocess
import sys
from pathlib import Path

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
COMMAND = Path(sys.executable).parent / "agentproof"


@pytest.fixture
def agentproof(tmp_path):
    """Run the installed `agentproof` command, by default from a throwaway folder."""

    def run(*arguments, cwd=tmp_path):
        return subprocess.run(
            [str(COMMAND), *map(str, arguments)],
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=60,
        )

    return run
