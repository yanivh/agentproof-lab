"""The `agentproof` command."""

import argparse
import sys

from agentproof import inputs, run
from agentproof.check import KINDS, check_file


def main(arguments=None):
    parser = argparse.ArgumentParser(
        prog="agentproof",
        description="Test a customer-service agent against Scenarios, through the Adapter.",
    )
    commands = parser.add_subparsers(dest="command", required=True, metavar="<command>")

    check = commands.add_parser(
        "check",
        help="check files against their contracts",
        description=(
            "Check each file against the contract of its kind and print one line per problem. "
            "The kind is told from the file: a .md file is an Agent definition and a .json file "
            "is a Run file; a YAML file is a Scenario set when it is in a folder named scenarios or has use_cases or personas "
            "at the top level, and a Harness configuration otherwise. One turn through the Adapter, a request "
            "and its answer in a JSON file, is checked only with --kind adapter."
        ),
    )
    check.add_argument("files", nargs="+", metavar="<file>")
    check.add_argument("--kind", choices=list(KINDS), help="check every file as this kind")
    check.set_defaults(run=_check)

    run_command = commands.add_parser(
        "run",
        help="run a Scenario set against an agent and write a Run file",
        description=(
            "Send the fixed caller lines of each Use case to the agent, through the Adapter, and write "
            "a Run file with the transcript and the Agent version. A Use case without caller_lines is "
            "listed as not run. Exit code: 0 when the Run finished and no Scenario ended in error, "
            "1 otherwise, 2 for a wrong command line or an invalid input file."
        ),
    )
    run_command.add_argument("scenario_set", metavar="<Scenario set>", help="the Scenario set, a YAML file")
    run_command.add_argument(
        "--agent",
        required=True,
        metavar="<base address>",
        help=(
            "the agent's Base address, such as http://localhost:8000; the Evaluation harness adds /turn. "
            "It must not hold a secret: a user name, a password or a query part is refused"
        ),
    )
    run_command.add_argument(
        "--config",
        metavar="<file>",
        help=(
            "the Harness configuration, a YAML file. Its headers are sent to the agent with every turn; "
            "each names the environment variable that holds its value, which is never written to the Run file"
        ),
    )
    run_command.add_argument(
        "--agent-version",
        metavar="<label>",
        help="your name for the Agent version, used and marked unconfirmed when the agent reports none",
    )
    run_command.add_argument(
        "--out", default="runs", metavar="<folder>", help="the folder for the Run file (default: runs/)"
    )
    run_command.set_defaults(run=_run)

    options = parser.parse_args(arguments)
    sys.exit(options.run(options))


def _check(options):
    """Exit code 0 when every file is valid, 1 otherwise."""
    failed = False
    for file in options.files:
        checked = check_file(file, options.kind)
        print("\n".join(checked.lines()))
        failed = failed or bool(checked.problems)
    return 1 if failed else 0


def _run(options):
    """Exit code 2 when the Base address or an input file is invalid, otherwise the exit code of the Run."""
    try:
        base_address = inputs.read_base_address(options.agent)
        scenario_set = inputs.read_scenario_set(options.scenario_set)
        configuration = inputs.read_harness_configuration(options.config)
    except inputs.InvalidInput as invalid:
        print("\n".join(invalid.lines), file=sys.stderr)
        return 2
    return run.run(scenario_set, base_address, configuration, options.agent_version, options.out)
