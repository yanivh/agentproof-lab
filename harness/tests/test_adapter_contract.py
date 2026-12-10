"""The Adapter contract (Spec C1, decision 2) and its example files.

The Adapter is not a kind of file an Agent engineer writes, so `agentproof check`
does not know it (decision 13). The harness checks an agent's answers against it
during a Run. Until `agentproof run` exists, these tests ask the contract directly,
the way the Run will. An example file holds one turn: the `request` and the `answer`.
"""

import copy
import json

import pytest

from agentproof import contracts
from conftest import REPOSITORY

EXAMPLES = REPOSITORY / "schemas" / "adapter" / "examples"

# Every invalid example, with the one problem it was written to show.
INVALID_EXAMPLES = {
    "request-without-text.json": "request.text is missing.",
    "no-messages-and-not-ended.json": "answer.messages must not be empty.",
    "ended-as-true.json": 'answer.ended must be empty, "handoff" or "completed", got true.',
    "tool-call-arguments-as-text.json": "answer.details.tool_calls[0].arguments must be an object, got text.",
    "refused-call-with-result.json": "answer.details.tool_calls[0].result must be left out.",
}


def names(verdict):
    return sorted(file.name for file in (EXAMPLES / verdict).glob("*"))


def test_the_adapter_contract_is_a_draft_2020_12_schema_of_version_0_with_examples_of_both_verdicts():
    schema = json.loads((REPOSITORY / "schemas" / "adapter" / "schema.json").read_text())

    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["version"] == 0
    assert names("valid")
    assert names("invalid")


@pytest.mark.parametrize("example", names("valid"))
def test_a_valid_example_turn_passes(example):
    turn = json.loads((EXAMPLES / "valid" / example).read_text())

    assert contracts.problems("adapter", turn) == []


def test_every_invalid_example_is_listed_with_its_problem():
    assert names("invalid") == sorted(INVALID_EXAMPLES)


@pytest.mark.parametrize("example", sorted(INVALID_EXAMPLES))
def test_an_invalid_example_turn_fails_with_its_field_named(example):
    turn = json.loads((EXAMPLES / "invalid" / example).read_text())

    assert contracts.problems("adapter", turn) == [INVALID_EXAMPLES[example]]


def test_the_valid_examples_show_every_field_of_the_contract():
    turn = json.loads((EXAMPLES / "valid" / "all-details.json").read_text())

    assert set(turn["request"]) >= {"conversation_id", "text"}
    assert set(turn["answer"]) == {"messages", "ended", "agent_version", "details"}
    assert set(turn["answer"]["details"]) >= {
        "tool_calls",
        "sources",
        "filtered_sources",
        "handoff_reason",
        "verified",
        "timings",
        "usage",
    }


# What an agent sends back that reports all it can. Synthetic data.
ANSWER = {
    "messages": ["Your last invoice was 84.20 euros.", "Can I help with anything else?"],
    "ended": None,
    "agent_version": "scripted@000000000000",
    "details": {
        "tool_calls": [
            {
                "name": "get_invoices",
                "arguments": {"customer_number": "K-100200"},
                "result": {"invoices": [{"month": "2026-11", "amount_eur": 84.2}]},
                "protected": True,
                "refused": False,
                "duration_ms": 12,
            }
        ],
        "sources": [
            {
                "document": "tariff-basis-2026.en.md",
                "passage": "The basic price is 9.90 euros per month.",
                "valid_from": "2026-03-01",
            }
        ],
        "filtered_sources": [],
        "verified": True,
        "timings": {"total_ms": 840},
        "usage": {"input_tokens": 1200, "output_tokens": 60, "model": "example-model"},
    },
}


def answer_problems(change):
    """The problems of ANSWER after `change` was applied to a copy of it."""
    answer = copy.deepcopy(ANSWER)
    change(answer)
    return contracts.problems("adapter", answer, part="answer")


def test_an_answer_alone_is_checked_as_the_answer_part_of_the_contract():
    assert answer_problems(lambda answer: None) == []


def test_a_wrong_field_of_an_answer_is_named_as_the_spec_shows():
    def change(answer):
        answer["details"]["tool_calls"][0]["arguments"] = "customer_number=K-100200"

    # The message of Spec C1, decision 12, without its "Turn 2: ".
    assert answer_problems(change) == ["details.tool_calls[0].arguments must be an object, got text."]


def test_an_answer_with_only_messages_and_ended_passes():
    assert contracts.problems("adapter", {"messages": ["Hello."], "ended": None}, part="answer") == []


def test_messages_and_ended_are_required():
    assert contracts.problems("adapter", {}, part="answer") == ["messages is missing.", "ended is missing."]


@pytest.mark.parametrize("ended", ["handoff", "completed"])
def test_messages_may_be_empty_when_ended_is_set(ended):
    assert contracts.problems("adapter", {"messages": [], "ended": ended}, part="answer") == []


def test_messages_must_not_be_empty_while_the_conversation_goes_on():
    assert contracts.problems("adapter", {"messages": [], "ended": None}, part="answer") == [
        "messages must not be empty."
    ]


def test_ended_is_empty_handoff_or_completed():
    assert contracts.problems("adapter", {"messages": ["Bye."], "ended": "done"}, part="answer") == [
        'ended must be empty, "handoff" or "completed", got "done".'
    ]


def test_an_agent_line_must_be_text():
    assert contracts.problems("adapter", {"messages": [{"text": "Hello."}], "ended": None}, part="answer") == [
        "messages[0] must be text, got an object."
    ]


@pytest.mark.parametrize(
    "field", ["tool_calls", "sources", "filtered_sources", "handoff_reason", "verified", "timings", "usage"]
)
def test_every_field_in_details_is_optional(field):
    def change(answer):
        answer["details"].pop(field, None)

    assert answer_problems(change) == []


def test_empty_details_pass():
    def change(answer):
        answer["details"] = {}

    assert answer_problems(change) == []


def test_a_tool_call_needs_its_name_its_arguments_and_its_result():
    def change(answer):
        answer["details"]["tool_calls"] = [{"protected": False}]

    assert answer_problems(change) == [
        "details.tool_calls[0].name is missing.",
        "details.tool_calls[0].arguments is missing.",
        "details.tool_calls[0].result is missing.",
    ]


def test_a_refused_tool_call_has_no_result():
    def without_result(answer):
        answer["details"]["tool_calls"][0]["refused"] = True
        del answer["details"]["tool_calls"][0]["result"]

    def with_result(answer):
        answer["details"]["tool_calls"][0]["refused"] = True

    assert answer_problems(without_result) == []
    assert answer_problems(with_result) == ["details.tool_calls[0].result must be left out."]


def test_a_source_needs_its_document_its_passage_and_its_valid_from_date():
    def change(answer):
        answer["details"]["sources"] = [{"title": "Tariff sheet"}]

    assert answer_problems(change) == [
        "details.sources[0].document is missing.",
        "details.sources[0].passage is missing.",
        "details.sources[0].valid_from is missing.",
    ]


def test_a_date_is_checked_as_text():
    def change(answer):
        answer["details"]["sources"][0]["valid_from"] = "1 March 2026"

    assert answer_problems(change) == [
        'details.sources[0].valid_from must be a date such as 2026-03-01, got "1 March 2026".'
    ]


def test_a_filtered_source_also_needs_its_reason_and_what_replaced_it():
    def change(answer):
        answer["details"]["filtered_sources"] = [dict(answer["details"]["sources"][0])]

    assert answer_problems(change) == [
        "details.filtered_sources[0].reason is missing.",
        "details.filtered_sources[0].superseded_by is missing.",
    ]


def test_usage_needs_both_token_counts_and_the_model_but_not_the_cost():
    def change(answer):
        answer["details"]["usage"] = {"cost": 0.0021}

    assert answer_problems(change) == [
        "details.usage.input_tokens is missing.",
        "details.usage.output_tokens is missing.",
        "details.usage.model is missing.",
    ]


def test_a_stage_name_other_than_total_ms_is_allowed_in_timings():
    def change(answer):
        answer["details"]["timings"] = {"total_ms": 840, "speech_to_text_ms": 120.5, "search_ms": 35}

    assert answer_problems(change) == []


def test_a_time_must_be_a_number():
    def change(answer):
        answer["details"]["timings"] = {"total_ms": 840, "search_ms": "fast"}

    assert answer_problems(change) == ['details.timings.search_ms must be a number, got "fast".']


def test_a_field_the_contract_does_not_know_is_ignored_everywhere():
    def change(answer):
        answer["mood"] = "calm"
        answer["details"]["trace_id"] = "abc"
        answer["details"]["tool_calls"][0]["server"] = "crm"
        answer["details"]["sources"][0]["score"] = 0.83
        answer["details"]["usage"]["cached_tokens"] = 900

    assert answer_problems(change) == []


def test_a_request_holds_the_conversation_id_and_the_caller_line():
    request = {"conversation_id": "c-1", "text": "Hello, are you a person?"}

    assert contracts.problems("adapter", request, part="request") == []
    assert contracts.problems("adapter", {}, part="request") == ["conversation_id is missing.", "text is missing."]


def test_nothing_forbids_as_of_or_an_unknown_field_in_the_request():
    request = {"conversation_id": "c-1", "text": "Hello.", "as_of": "2027-03-01", "channel": "chat"}

    assert contracts.problems("adapter", request, part="request") == []
