
"""Unit tests for Task 1: LCEL pipe chain."""

import pytest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.chains.pipe_chain import (
    build_pipe_chain,
    normalize_question,
    validate_input,
    validate_output,
)


def fake_model(response="LCEL composes runnable components into a pipeline."):
    """Return a deterministic runnable instead of calling the live API."""
    return RunnableLambda(
        lambda _: AIMessage(content=response)
    )


def test_valid_input():
    result = validate_input({"question": "Explain LCEL"})
    assert result == {"question": "Explain LCEL"}


def test_empty_question_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_input({"question": "   "})


def test_non_string_question_is_rejected():
    with pytest.raises(TypeError, match="must be a string"):
        validate_input({"question": 123})


def test_question_over_character_limit_is_rejected():
    with pytest.raises(ValueError, match="character limit"):
        validate_input({"question": "x" * 2001})


def test_normalize_question_whitespace():
    result = normalize_question(
        {"question": "  Explain   LCEL \n clearly "}
    )
    assert result == {"question": "Explain LCEL clearly"}


def test_valid_model_output():
    assert validate_output("  Hello LCEL  ") == "Hello LCEL"


def test_empty_model_output_is_rejected():
    with pytest.raises(ValueError, match="empty response"):
        validate_output("   ")


def test_pipe_chain_success():
    chain = build_pipe_chain(model=fake_model())

    result = chain.invoke(
        {"question": "What is LCEL?"}
    )

    assert isinstance(result, str)
    assert "LCEL" in result


def test_pipe_chain_failure_for_invalid_input():
    chain = build_pipe_chain(model=fake_model())

    with pytest.raises(ValueError, match="cannot be empty"):
        chain.invoke({"question": ""})


def test_pipe_chain_failure_for_empty_model_response():
    chain = build_pipe_chain(model=fake_model(""))

    with pytest.raises(ValueError, match="empty response"):
        chain.invoke({"question": "Explain LCEL"})



def test_pipe_chain_graph_contains_components():
    chain = build_pipe_chain(model=fake_model())

    graph = chain.get_graph().draw_mermaid()

    expected_nodes = [
        "validate_input",
        "normalize_question",
        "ChatPromptTemplate",
        "StrOutputParser",
        "validate_output",
    ]

    for node in expected_nodes:
        assert node in graph

