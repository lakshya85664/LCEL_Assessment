
"""Unit tests for Task 2: RunnablePassthrough."""

import pytest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.chains.passthrough import (
    build_passthrough_chain,
    count_words,
    normalize_question,
)


def fake_model(response="RunnablePassthrough preserves input data."):
    """Deterministic model substitute for unit tests."""
    return RunnableLambda(
        lambda _: AIMessage(content=response)
    )


def test_normalize_question():
    result = normalize_question(
        {"question": "  Explain   LCEL   clearly "}
    )

    assert result == "Explain LCEL clearly"


def test_count_words():
    result = count_words(
        {"question": "Explain LCEL clearly"}
    )

    assert result == 3


def test_passthrough_preserves_original_question():
    chain = build_passthrough_chain(model=fake_model())

    original = "  Explain   RunnablePassthrough  "

    result = chain.invoke({"question": original})

    assert result["question"] == original


def test_passthrough_adds_normalized_question():
    chain = build_passthrough_chain(model=fake_model())

    result = chain.invoke(
        {"question": "  Explain   LCEL   clearly "}
    )

    assert result["normalized_question"] == "Explain LCEL clearly"


def test_passthrough_adds_word_count():
    chain = build_passthrough_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Explain LCEL clearly"}
    )

    assert result["word_count"] == 3


def test_passthrough_adds_answer():
    chain = build_passthrough_chain(
        model=fake_model("This is the generated answer.")
    )

    result = chain.invoke({"question": "Explain LCEL"})

    assert result["answer"] == "This is the generated answer."


def test_passthrough_preserves_all_fields():
    chain = build_passthrough_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Explain LCEL"}
    )

    assert set(result.keys()) == {
        "question",
        "normalized_question",
        "word_count",
        "answer",
    }


def test_passthrough_rejects_empty_question():
    chain = build_passthrough_chain(model=fake_model())

    with pytest.raises(ValueError, match="cannot be empty"):
        chain.invoke({"question": ""})


def test_passthrough_rejects_invalid_input():
    chain = build_passthrough_chain(model=fake_model())

    with pytest.raises(TypeError):
        chain.invoke({"question": 123})


def test_passthrough_rejects_empty_model_response():
    chain = build_passthrough_chain(model=fake_model(""))

    with pytest.raises(ValueError, match="empty response"):
        chain.invoke({"question": "Explain LCEL"})



def test_passthrough_graph_contains_assign_components():
    chain = build_passthrough_chain(model=fake_model())

    graph = chain.get_graph().draw_mermaid()

    assert "Passthrough" in graph
    assert "normalized_question" in graph
    assert "word_count" in graph
    assert "ChatPromptTemplate" in graph
    assert "StrOutputParser" in graph

