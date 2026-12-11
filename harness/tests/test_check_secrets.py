"""`agentproof check` never repeats a header's value (roadmap decision D5)."""


def test_a_header_value_written_into_the_file_is_reported_but_not_printed(agentproof, tmp_path):
    # Synthetic value. An engineer who pastes a real one here must not find it in a CI log.
    (tmp_path / "agentproof.yaml").write_text("headers:\n  Authorization: Bearer synthetic-value-1234\n")

    result = agentproof("check", "agentproof.yaml")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "agentproof.yaml: Harness configuration, 1 problem",
        "agentproof.yaml: headers.Authorization must be an object, got text.",
    ]
    assert "synthetic-value-1234" not in result.stdout + result.stderr


def test_a_header_value_in_place_of_the_variable_name_is_not_printed(agentproof, tmp_path):
    (tmp_path / "agentproof.yaml").write_text("headers:\n  Authorization:\n    env: Bearer synthetic-value-1234\n")

    result = agentproof("check", "agentproof.yaml")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        "agentproof.yaml: Harness configuration, 1 problem",
        "agentproof.yaml: headers.Authorization.env must be the name of an environment variable, got text.",
    ]
    assert "synthetic-value-1234" not in result.stdout + result.stderr
