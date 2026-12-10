# 01: The Scenario set, Run file and Harness configuration contracts, and `agentproof check`

**Spec:** C1 — Walking skeleton (`docs/specs/C1-walking-skeleton.md`) · **Implementation Decisions:** 1, 4, 5, 6, 13, 18 · **Acceptance criteria:** 14 (for these three contracts)

**What to build:** The three contracts of the files the harness reads and writes exist as JSON Schemas, version 0: the Scenario set, the Run file and the Harness configuration. Each has at least one valid and one invalid example file next to it. An Agent engineer runs `agentproof check <file>...` on any of these files and gets one line per problem with the file, the field and the reason. The harness package carries its own copy of the schema files.

**Blocked by:** None (can start immediately).

**Status:** ready-for-agent

- [ ] The three schemas are JSON Schema files (draft 2020-12) in `schemas/`. Each carries version 0 and has at least one valid and one invalid example file next to it.
- [ ] The Scenario set schema holds the fields of decision 4, with `caller_lines` and the four kinds of `checks`. An `id` and a Persona's name may hold only small letters, digits and hyphens.
- [ ] The Run file schema holds the fields of decision 5. The fields for checks, Judge scores and cost exist. A check's state is one of: passed, failed, not checked, does not apply.
- [ ] The Harness configuration schema holds the fields and defaults of decision 6. Each header names an environment variable for its value. The Judge's temperature is not a field, and the Judge's model has no default.
- [ ] `agentproof check` accepts every valid example of the three contracts and rejects every invalid one, with the field named (criterion 14, in part). It exits non-zero if any file fails.
- [ ] It tells the kind from the file by the rule of decision 13, prints the kind it checked each file as, and `--kind` forces it.
- [ ] The schemas, their example files, the package and its copy of the schema files sit at the paths of decision 18.
- [ ] A field the schema does not know is ignored.
- [ ] An unquoted date, and words such as `no` and `on`, are read as plain text. One example file has an unquoted date.
- [ ] The harness package carries a copy of the schema files, because it is installed from its own folder.
- [ ] The tests run the `agentproof` command and read its exit code and messages. They call no LLM.
