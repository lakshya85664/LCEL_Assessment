
"""Unit tests for Task 3: RunnableBranch."""

import pytest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.chains.branching import (
    build_branching_chain,
    classify_question,
    is_technical,
)


def fake_model(response="This is a test response."):
    return RunnableLambda(
        lambda _: AIMessage(content=response)
    )


def test_classifies_python_as_technical():
    result = classify_question(
        {"question": "Explain Python programming"}
    )

    assert result["category"] == "technical"


def test_classifies_general_question():
    result = classify_question(
        {"question": "Why is communication important?"}
    )

    assert result["category"] == "general"


def test_technical_condition():
    assert is_technical({"category": "technical"}) is True


def test_general_condition():
    assert is_technical({"category": "general"}) is False


def test_technical_branch_execution():
    chain = build_branching_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Explain Python programming"}
    )

    assert result["category"] == "technical"
    assert result["answer"] == "This is a test response."


def test_general_branch_execution():
    chain = build_branching_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Why is communication important?"}
    )

    assert result["category"] == "general"
    assert result["answer"] == "This is a test response."


def test_invalid_question_is_rejected():
    chain = build_branching_chain(model=fake_model())

    with pytest.raises(ValueError, match="cannot be empty"):
        chain.invoke({"question": ""})


def test_invalid_input_type_is_rejected():
    chain = build_branching_chain(model=fake_model())

    with pytest.raises(TypeError):
        chain.invoke({"question": 123})



def test_branching_graph_contains_branches():
    chain = build_branching_chain(model=fake_model())

    graph = chain.get_graph().draw_mermaid()

    assert "Branch" in graph
    assert "validate_input" in graph
    assert "classify_question" in graph
    assert "Passthrough" in graph
    assert "Parallel" in graph

