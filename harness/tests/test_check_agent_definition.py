"""`agentproof check` on an Agent definition (Spec C1, decisions 3 and 13)."""

import pytest

SKELETON = """\
---
name: skeleton
description: A small agent with no Skills and no Tools.
model: anthropic:claude-haiku-5-5
languages: [en]
---

You help callers of a fictional company. Keep your answers short.
"""


def test_a_valid_agent_definition_passes_and_its_kind_is_printed(agentproof, tmp_path):
    (tmp_path / "skeleton.md").write_text(SKELETON)

    result = agentproof("check", "skeleton.md")

    assert result.stdout == "skeleton.md: Agent definition, valid\n"
    assert result.returncode == 0


def problem_lines(result):
    """The lines after the first line, which names the kind and the verdict."""
    return result.stdout.splitlines()[1:]


def check(agentproof, tmp_path, text):
    (tmp_path / "agent.md").write_text(text)
    return agentproof("check", "agent.md")


def test_an_empty_body_is_a_problem_because_the_body_is_the_prompt(agentproof, tmp_path):
    result = check(agentproof, tmp_path, SKELETON.split("\nYou help")[0] + "\n  \n")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "agent.md: Agent definition, 1 problem",
        "agent.md: the body must not be empty. It is the agent's prompt.",
    ]


def test_a_file_that_ends_with_the_frontmatter_has_an_empty_body(agentproof, tmp_path):
    result = check(agentproof, tmp_path, SKELETON.split("\n\nYou help")[0])

    assert problem_lines(result) == ["agent.md: the body must not be empty. It is the agent's prompt."]


def test_a_file_without_frontmatter_is_a_problem(agentproof, tmp_path):
    result = check(agentproof, tmp_path, "# Skeleton\n\nYou help callers.\n")

    assert result.returncode == 1
    assert problem_lines(result) == [
        "agent.md: the frontmatter is missing. The file must start with a line of ---, then the settings, then ---."
    ]


def test_frontmatter_that_is_not_closed_is_a_problem(agentproof, tmp_path):
    result = check(agentproof, tmp_path, "---\nname: skeleton\n\nYou help callers.\n")

    assert result.returncode == 1
    assert problem_lines(result) == ["agent.md: the frontmatter is not closed. A line of --- must end it."]


def test_frontmatter_that_is_not_yaml_is_a_problem_with_its_line_in_the_file(agentproof, tmp_path):
    result = check(agentproof, tmp_path, "---\nname: skeleton\nlanguages: [en\n---\n\nYou help callers.\n")

    assert result.returncode == 1
    # The list is opened on line 3 of the file and never closed.
    assert problem_lines(result)[0].startswith("agent.md: the frontmatter is not valid YAML: line 3, column ")


def test_a_line_of_dashes_in_the_body_does_not_end_the_frontmatter_again(agentproof, tmp_path):
    result = check(agentproof, tmp_path, SKELETON + "\n---\n\nname: Not A Setting\n")

    assert result.stdout == "agent.md: Agent definition, valid\n"


def test_windows_line_endings_are_read_the_same(agentproof, tmp_path):
    (tmp_path / "agent.md").write_bytes(SKELETON.replace("\n", "\r\n").encode())

    result = agentproof("check", "agent.md")

    assert result.stdout == "agent.md: Agent definition, valid\n"


KIEZSTROM_LIKE = """\
---
name: example-energy
description: Customer service for a fictional energy supplier.
model: anthropic:claude-sonnet-5-5
languages: [de, en]
skills:
  knowledge_search:
    documents: example/documents
    company: example-energy
    embedding_model: openai:text-embedding-3-small
  caller_verification:
    fields: [customer_number, postcode]
    lookup_tool: get_customer
    max_failures: 2
  handoff:
    reasons:
      danger:
        description: The caller reports a danger to people.
        before_verification: true
      complaint:
        description: The caller wants to make a formal complaint.
tools:
  - mcp: http://example-crm:8080/mcp
    headers:
      Authorization:
        env: EXAMPLE_CRM_TOKEN
    protected: [get_customer, get_invoices]
---

You are the customer service agent of a fictional energy supplier.
"""


def test_an_agent_definition_with_every_field_of_the_contract_passes(agentproof, tmp_path):
    result = check(agentproof, tmp_path, KIEZSTROM_LIKE)

    assert result.stdout == "agent.md: Agent definition, valid\n"


def changed(text, old, new):
    assert old in text
    return text.replace(old, new)


def test_a_name_with_a_capital_letter_or_a_space_is_named(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(SKELETON, "name: skeleton", "name: My Agent"))

    assert result.returncode == 1
    assert problem_lines(result) == [
        'agent.md: name may hold only small letters, digits and hyphens, got "My Agent".'
    ]


def test_each_missing_field_is_named(agentproof, tmp_path):
    result = check(agentproof, tmp_path, "---\nname: skeleton\n---\n\nYou help callers.\n")

    assert problem_lines(result) == [
        "agent.md: description is missing.",
        "agent.md: model is missing.",
        "agent.md: languages is missing.",
    ]


def test_a_model_without_its_provider_is_named(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(SKELETON, "anthropic:claude-haiku-5-5", "claude-haiku-5-5"))

    assert problem_lines(result) == [
        'agent.md: model must name a model as provider:model, got "claude-haiku-5-5".'
    ]


def test_max_failures_as_a_word_is_named_as_the_spec_shows(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "max_failures: 2", "max_failures: two"))

    # The message of Spec C1, decision 7, which the runtime prints for the same file.
    assert problem_lines(result) == [
        'agent.md: skills.caller_verification.max_failures must be a whole number, got "two".'
    ]


def test_caller_verification_without_its_lookup_tool_is_named(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "    lookup_tool: get_customer\n", ""))

    assert problem_lines(result) == ["agent.md: skills.caller_verification.lookup_tool is missing."]


def test_a_handoff_reason_without_a_description_is_named(agentproof, tmp_path):
    text = changed(KIEZSTROM_LIKE, "        description: The caller wants to make a formal complaint.", "        before_verification: false")

    result = check(agentproof, tmp_path, text)

    assert problem_lines(result) == ["agent.md: skills.handoff.reasons.complaint.description is missing."]


def test_a_tool_server_that_is_not_an_http_address_is_named(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "http://example-crm:8080/mcp", "npx example-crm"))

    assert problem_lines(result) == [
        'agent.md: tools[0].mcp must be an HTTP address such as http://localhost:8080/mcp, got "npx example-crm".'
    ]


@pytest.mark.parametrize(
    "address",
    [
        # Synthetic values. Each stands for a secret, so no line may repeat it.
        "http://synthetic-user:synthetic-secret-4711@example-crm:8080/mcp",
        "https://synthetic-secret-4711@example-crm/mcp",
        "http://example-crm:8080/mcp?token=synthetic-secret-4711",
        "http://example-crm:8080/mcp#synthetic-secret-4711",
    ],
)
def test_an_mcp_address_that_may_hold_a_secret_is_refused_and_not_printed(agentproof, tmp_path, address):
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "http://example-crm:8080/mcp", address))

    assert result.returncode == 1
    assert problem_lines(result) == [
        "agent.md: tools[0].mcp must not hold a user name, a password, a query part or a fragment. "
        "A secret goes in headers, which names the environment variable that holds it."
    ]
    assert "synthetic" not in result.stdout + result.stderr


def test_an_mcp_address_with_an_at_sign_in_its_path_only_passes(agentproof, tmp_path):
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "http://example-crm:8080/mcp", "http://example-crm:8080/@crm/mcp"))

    assert result.stdout == "agent.md: Agent definition, valid\n"


def test_a_tool_server_that_is_no_http_address_and_may_hold_a_secret_is_not_printed(agentproof, tmp_path):
    address = "ftp://synthetic-user:synthetic-secret-4711@example-crm/mcp"

    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "http://example-crm:8080/mcp", address))

    assert problem_lines(result) == [
        "agent.md: tools[0].mcp must be an HTTP address such as http://localhost:8080/mcp, got text."
    ]


def test_a_header_value_written_into_the_file_is_reported_but_not_printed(agentproof, tmp_path):
    # Synthetic value. A header's value is never written in an Agent definition (decision 3).
    text = changed(KIEZSTROM_LIKE, "      Authorization:\n        env: EXAMPLE_CRM_TOKEN", "      Authorization: Bearer synthetic-value-1234")

    result = check(agentproof, tmp_path, text)

    assert result.returncode == 1
    assert problem_lines(result) == ["agent.md: tools[0].headers.Authorization must be an object, got text."]
    assert "synthetic-value-1234" not in result.stdout + result.stderr


def test_a_header_must_name_an_environment_variable(agentproof, tmp_path):
    text = changed(KIEZSTROM_LIKE, "env: EXAMPLE_CRM_TOKEN", "env: Bearer synthetic-value-1234")

    result = check(agentproof, tmp_path, text)

    assert problem_lines(result) == [
        "agent.md: tools[0].headers.Authorization.env must be the name of an environment variable, got text."
    ]
    assert "synthetic-value-1234" not in result.stdout + result.stderr


def test_a_field_the_schema_does_not_know_is_ignored(agentproof, tmp_path):
    text = changed(SKELETON, "languages: [en]", "languages: [en]\nvoice: calm\nskills:\n  small_talk: {}")

    result = check(agentproof, tmp_path, text)

    assert result.stdout == "agent.md: Agent definition, valid\n"


def test_a_wrong_field_and_an_empty_body_are_both_reported(agentproof, tmp_path):
    result = check(agentproof, tmp_path, "---\nname: skeleton\ndescription: Small.\nmodel: a:b\nlanguages: []\n---\n")

    assert result.stdout.splitlines() == [
        "agent.md: Agent definition, 2 problems",
        "agent.md: languages must not be empty.",
        "agent.md: the body must not be empty. It is the agent's prompt.",
    ]


def test_an_unreachable_mcp_server_is_no_problem_because_check_does_not_contact_it(agentproof, tmp_path):
    # Port 9 on this machine: nothing answers there, and the check is still done at once.
    result = check(agentproof, tmp_path, changed(KIEZSTROM_LIKE, "http://example-crm:8080/mcp", "http://127.0.0.1:9/mcp"))

    assert result.stdout == "agent.md: Agent definition, valid\n"
