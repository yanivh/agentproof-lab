"""`agentproof check` on files in a throwaway folder (Spec C1, decision 13)."""

SCENARIO_SET = """\
name: skeleton
version: "1"
languages: [en]
max_turns: 6
personas: {}
use_cases:
  - id: are-you-a-person
    intent: Find out whether the agent is a person.
    caller_knows: {}
    good_outcome:
      - The agent says it is an AI.
    expected_handoff: none
    language: en
    caller_lines:
      - Hello, are you a person?
"""


def test_a_valid_scenario_set_passes_and_its_kind_is_printed(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout == "set.yaml: Scenario set, valid\n"


def problem_lines(result):
    """The lines after each file's first line, which names the kind and the verdict."""
    return [line for line in result.stdout.splitlines() if ", valid" not in line and " problem" not in line]


def test_each_problem_is_one_line_with_the_file_the_field_and_the_reason(agentproof, tmp_path):
    broken = SCENARIO_SET.replace("id: are-you-a-person", "id: Are_You").replace("max_turns: 6", "max_turns: six")
    (tmp_path / "set.yaml").write_text(broken)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "set.yaml: Scenario set, 2 problems",
        'set.yaml: max_turns must be a whole number, got "six".',
        'set.yaml: use_cases[0].id may hold only small letters, digits and hyphens, got "Are_You".',
    ]


def test_a_missing_field_is_named(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET.replace("    expected_handoff: none\n", ""))

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == ["set.yaml: use_cases[0].expected_handoff is missing."]


def test_a_persona_name_with_a_capital_letter_is_named(agentproof, tmp_path):
    broken = SCENARIO_SET.replace("personas: {}", "personas:\n  Calm:\n    description: Speaks slowly.")
    (tmp_path / "set.yaml").write_text(broken)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == [
        'set.yaml: personas.Calm may hold only small letters, digits and hyphens, got "Calm".'
    ]


def test_a_check_must_be_of_exactly_one_kind(agentproof, tmp_path):
    checks = "    checks:\n      - says: AI\n        never_says: person\n      - mentions: AI\n"
    (tmp_path / "set.yaml").write_text(SCENARIO_SET + checks)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    one_of = "must hold exactly one of tool_called, tool_not_called, says or never_says"
    assert problem_lines(result) == [
        f"set.yaml: use_cases[0].checks[0] {one_of}, got says and never_says.",
        f"set.yaml: use_cases[0].checks[1] {one_of}, got none of them.",
    ]


def test_a_use_case_with_caller_lines_names_its_language(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET.replace("    language: en\n", ""))

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == ["set.yaml: use_cases[0].language is missing. It is needed with caller_lines."]


def test_a_field_the_schema_does_not_know_is_ignored(agentproof, tmp_path):
    extended = SCENARIO_SET + "    priority: high\nowner: support team\n"
    (tmp_path / "set.yaml").write_text(extended)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 0, result.stdout
    assert result.stdout == "set.yaml: Scenario set, valid\n"


def test_an_unquoted_date_and_the_words_no_and_on_are_read_as_text(agentproof, tmp_path):
    # Each of these fields must be text. A reader that turned them into a date,
    # false and true would make the file fail.
    plain = (
        SCENARIO_SET.replace('version: "1"', "version: 2026-03-01")
        .replace("expected_handoff: none", "expected_handoff: on")
        .replace("- Hello, are you a person?", "- no")
    )
    (tmp_path / "set.yaml").write_text(plain)

    result = agentproof("check", "set.yaml")

    assert result.returncode == 0, result.stdout


def test_a_number_and_true_are_still_not_text(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET.replace("- Hello, are you a person?", "- 12\n      - true"))

    result = agentproof("check", "set.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == [
        "set.yaml: use_cases[0].caller_lines[0] must be text, got 12.",
        "set.yaml: use_cases[0].caller_lines[1] must be text, got true.",
    ]


def test_text_that_is_not_yaml_is_a_problem_with_its_line(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text("name: [skeleton\nuse_cases: 1\n")

    result = agentproof("check", "--kind", "scenario-set", "set.yaml")

    assert result.returncode == 1
    assert result.stdout.startswith("set.yaml: Scenario set, 1 problem\nset.yaml: is not valid YAML: line 2,")


def test_a_key_written_twice_is_a_problem_with_its_line_because_the_runtime_refuses_it_too(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET.replace("    language: en\n", "    language: en\n    language: de\n"))

    result = agentproof("check", "--kind", "scenario-set", "set.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == [
        'set.yaml: is not valid YAML: line 14, column 5: the key "language" is written twice.'
    ]


def test_the_same_key_in_two_maps_is_not_written_twice(agentproof, tmp_path):
    (tmp_path / "set.yaml").write_text(SCENARIO_SET + "    caller_knows_too: {name: a, id: b}\n")

    result = agentproof("check", "set.yaml")

    assert result.stdout == "set.yaml: Scenario set, valid\n"


def test_a_file_that_does_not_exist_is_a_problem(agentproof):
    result = agentproof("check", "missing.yaml")

    assert result.returncode == 1
    assert problem_lines(result) == ["missing.yaml: cannot be read: No such file or directory."]


def test_one_failing_file_among_valid_ones_gives_a_non_zero_exit_code(agentproof, tmp_path):
    (tmp_path / "good.yaml").write_text(SCENARIO_SET)
    (tmp_path / "bad.yaml").write_text(SCENARIO_SET.replace("name: skeleton\n", ""))

    result = agentproof("check", "good.yaml", "bad.yaml", "good.yaml")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "good.yaml: Scenario set, valid",
        "bad.yaml: Scenario set, 1 problem",
        "bad.yaml: name is missing.",
        "good.yaml: Scenario set, valid",
    ]


def test_check_without_a_file_is_a_wrong_command_line(agentproof):
    result = agentproof("check")

    assert result.returncode == 2
    assert result.stdout == ""
