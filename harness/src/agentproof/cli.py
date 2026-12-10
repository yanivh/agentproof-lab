"""The `agentproof` command."""

import argparse
import sys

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
            "at the top level, and a Harness configuration otherwise."
        ),
    )
    check.add_argument("files", nargs="+", metavar="<file>")
    check.add_argument("--kind", choices=list(KINDS), help="check every file as this kind")
    check.set_defaults(run=_check)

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
