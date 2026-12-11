"""The schema job of the project's own CI (Spec C1, decisions 1 and 15).

Run it from the top of the repository, with the harness's environment:

    uv run --project harness python scripts/schema-job.py

It runs `agentproof check` on
- every Agent definition: each `.md` file in a folder named `agents`;
- every Scenario set: each `.yaml` file in a folder named `scenarios`;
- every schema's example files: a valid example must pass and an invalid one must fail;
and it compares the harness's copy and the runtime's copy of the schema files with `schemas/`.

Finding no file never counts as a pass. Where files must exist, finding none is a
failure. Where they do not exist yet, the job says "not checked" in its last lines.

It uses the standard library only and calls no LLM. Exit code: 0 when everything
holds, 1 when something failed, 2 when the job itself could not run.
"""

import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# The contracts of decision 1. A folder in `schemas/` is named like the `--kind` value.
CONTRACTS = ["adapter", "agent-definition", "scenario-set", "run-file", "harness-configuration"]

# The copies of the schema files that decision 18 names.
COPIES = ["harness/src/agentproof/schemas", "runtime/schemas"]

# Folders the search never enters. `docs/` holds documents about the project, and
# `docs/agents/` holds notes for coding agents, not Agent definitions. `schemas/` is
# covered by the example files. Hidden folders and `node_modules` hold tools.
SKIPPED_FOLDERS = {"docs", "schemas", "node_modules"}

SYNC_HINT = "Update the copy with the rsync command in AGENTS.md, under Schemas."


class Job:
    def __init__(self, root, command):
        self.root = root
        self.command = command
        self.failures = []
        self.not_checked = []

    def fail(self, file, reason):
        self.failures.append((file, reason))
        print(f"FAILED {file}: {reason}")
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::error file={file}::{reason}")

    def leave_unchecked(self, what):
        """Record what could not be checked. It is printed as "Not checked", never as passed."""
        self.not_checked.append(what)
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::warning::Not checked: {what}")

    def check(self, kind, files, expect_valid=True):
        """Run `agentproof check` on each file by itself and compare the verdict with the expected one."""

        def run(file):
            return subprocess.run(
                [self.command, "check", "--kind", kind, file],
                cwd=self.root,
                capture_output=True,
                text=True,
                timeout=120,
            )

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(run, files))
        for file, result in zip(files, results):
            output = (result.stdout + result.stderr).rstrip()
            if result.returncode not in (0, 1):
                print(output)
                self.fail(file, f"agentproof check stopped with exit code {result.returncode}.")
            elif expect_valid and result.returncode == 1:
                print(output)
                self.fail(file, "agentproof check found a problem in it.")
            elif not expect_valid and result.returncode == 0:
                print(output)
                self.fail(file, "is an invalid example, but agentproof check passed it. An invalid example must fail.")
            elif expect_valid:
                print(output)
            else:
                print(f"{output.splitlines()[0]} (as expected of an invalid example)")


def files_in_folders_named(root, folder_name, endings):
    """Every file with one of the endings whose own folder has this name, as a path from the root."""
    found = []
    for folder, subfolders, names in os.walk(root):
        at_top = Path(folder) == root
        subfolders[:] = sorted(
            name
            for name in subfolders
            if not name.startswith(".") and name != "node_modules" and not (at_top and name in SKIPPED_FOLDERS)
        )
        if Path(folder).name == folder_name and not at_top:
            found += [
                (Path(folder) / name).relative_to(root).as_posix()
                for name in sorted(names)
                if Path(name).suffix.lower() in endings
            ]
    return found


def check_agent_definitions_and_scenario_sets(job):
    kinds = [
        ("agent-definition", "Agent definition", "agents", {".md"}, "an .md file"),
        ("scenario-set", "Scenario set", "scenarios", {".yaml", ".yml"}, "a .yaml file"),
    ]
    has_examples = (job.root / "examples").is_dir()
    for kind, name, folder_name, endings, a_file in kinds:
        print(f"\n== Every {name}: {a_file} in a folder named {folder_name} ==")
        files = files_in_folders_named(job.root, folder_name, endings)
        job.check(kind, files)

        # The one under `examples/` (decision 18). It must be there once `examples/` is.
        example_folder = f"examples/{folder_name}"
        if has_examples:
            if not any(file.startswith(example_folder + "/") for file in files):
                job.fail(example_folder, f"holds no {name}. Decision 18 of Spec C1 puts the example {name} there.")
        else:
            job.leave_unchecked(f"the example {name} in {example_folder}/, because examples/ does not exist yet.")

        if not files:
            if kind == "agent-definition":
                # The Reference agent's file exists since before C1, so none found means the search is broken.
                job.fail(folder_name, f"no {name} was found in the whole repository.")
            elif not has_examples:
                print(f"No {name} exists yet.")
                job.leave_unchecked(f"any {name}, because no folder named {folder_name} holds one yet.")


def check_example_files(job):
    for contract in CONTRACTS:
        print(f"\n== The example files of schemas/{contract} ==")
        folder = job.root / "schemas" / contract
        if not (folder / "schema.json").is_file():
            job.fail(f"schemas/{contract}/schema.json", "is missing.")
            continue
        for verdict in ("valid", "invalid"):
            examples = folder / "examples" / verdict
            files = sorted(file.relative_to(job.root).as_posix() for file in examples.glob("*") if file.is_file())
            if not files:
                job.fail(f"schemas/{contract}/examples/{verdict}", f"holds no example. Each schema needs one {verdict} example.")
            job.check(contract, files, expect_valid=verdict == "valid")

    for folder in sorted((job.root / "schemas").glob("*/")):
        if folder.name not in CONTRACTS and not folder.name.startswith("."):
            job.fail(f"schemas/{folder.name}", "is a contract this job does not know. Add it to CONTRACTS in scripts/schema-job.py.")


def check_copies(job):
    source_folder = job.root / "schemas"
    source = {file.relative_to(source_folder).as_posix(): file.read_bytes() for file in source_folder.glob("*/schema.json")}
    for copy in COPIES:
        print(f"\n== The copy of the schema files in {copy} ==")
        copy_folder = job.root / copy
        found = {
            file.relative_to(copy_folder).as_posix(): file.read_bytes() for file in copy_folder.rglob("*") if file.is_file()
        }
        before = len(job.failures)
        for name in sorted(set(source) | set(found)):
            if name not in found:
                job.fail(f"{copy}/{name}", f"is missing, but schemas/{name} exists. {SYNC_HINT}")
            elif name not in source:
                job.fail(f"{copy}/{name}", f"has no file schemas/{name} to be a copy of. {SYNC_HINT}")
            elif found[name] != source[name]:
                job.fail(f"{copy}/{name}", f"differs from schemas/{name}. {SYNC_HINT}")
        if len(job.failures) == before:
            print(f"{copy}: equals schemas/ in all {len(source)} schema files")


def agentproof_command():
    """The `agentproof` command of the environment this script runs in, or the one on the PATH."""
    beside_python = Path(sys.executable).parent / "agentproof"
    if beside_python.is_file():
        return str(beside_python)
    return shutil.which("agentproof")


def main():
    parser = argparse.ArgumentParser(description="The schema job of the project's own CI (Spec C1, decision 15).")
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="the top of the repository to check (default: the repository this script is in)",
    )
    root = parser.parse_args().root.resolve()

    command = agentproof_command()
    if command is None:
        print(
            "Cannot find the agentproof command. Run this from the top of the repository as: "
            "uv run --project harness python scripts/schema-job.py",
            file=sys.stderr,
        )
        return 2
    if not (root / "schemas").is_dir():
        print(f"{root} has no schemas/ folder, so it is not the top of the repository.", file=sys.stderr)
        return 2

    job = Job(root, command)
    check_agent_definitions_and_scenario_sets(job)
    check_example_files(job)
    check_copies(job)

    print()
    for what in job.not_checked:
        print(f"Not checked: {what}")
    if job.failures:
        print(f"The schema job failed: {len(job.failures)} problem{'s' if len(job.failures) > 1 else ''}.")
        for file, reason in job.failures:
            print(f"  {file}: {reason}")
        return 1
    print("The schema job passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
