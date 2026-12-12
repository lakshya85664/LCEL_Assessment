
"""Unit tests for Task 4: Configurability."""

import pytest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from src.chains.configurability import (
    ALLOWED_STYLES,
    DEFAULT_MAX_OUTPUT_CHARS,
    DEFAULT_STYLE,
    MAX_OUTPUT_CHARS,
    MIN_OUTPUT_CHARS,
    apply_runtime_config,
    build_configurable_chain,
    validate_configurable_output,
)


def fake_model():
    """Return a deterministic fake chat model."""

    return RunnableLambda(
        lambda _: AIMessage(
            content=(
                "LCEL stands for LangChain Expression Language. "
                "It allows developers to compose runnable components "
                "using the pipe operator. Components can be chained "
                "together to build reusable workflows."
            )
        )
    )


def test_default_configuration_is_defined():
    assert DEFAULT_STYLE == "detailed"
    assert DEFAULT_MAX_OUTPUT_CHARS == 3000


def test_allowed_styles_are_defined():
    assert ALLOWED_STYLES == {"concise", "detailed"}


def test_concise_runtime_configuration():
    result = apply_runtime_config(
        {"question": "Explain LCEL."},
        {
            "configurable": {
                "response_style": "concise",
                "max_output_chars": 500,
            }
        },
    )

    assert result["response_style"] == "concise"
    assert result["max_output_chars"] == 500
    assert "briefly" in result["style_instruction"]


def test_detailed_runtime_configuration():
    result = apply_runtime_config(
        {"question": "Explain LCEL."},
        {
            "configurable": {
                "response_style": "detailed",
                "max_output_chars": 2000,
            }
        },
    )

    assert result["response_style"] == "detailed"
    assert result["max_output_chars"] == 2000
    assert "detailed explanation" in result["style_instruction"]


def test_default_runtime_configuration():
    result = apply_runtime_config(
        {"question": "Explain LCEL."},
        {},
    )

    assert result["response_style"] == DEFAULT_STYLE
    assert result["max_output_chars"] == DEFAULT_MAX_OUTPUT_CHARS


def test_invalid_response_style_is_rejected():
    with pytest.raises(ValueError, match="response_style"):
        apply_runtime_config(
            {"question": "Explain LCEL."},
            {
                "configurable": {
                    "response_style": "creative",
                }
            },
        )


@pytest.mark.parametrize(
    "invalid_limit",
    [100, 15000, -1, 0, 500.5, True, "1000"],
)
def test_invalid_output_limit_is_rejected(invalid_limit):
    with pytest.raises(ValueError):
        apply_runtime_config(
            {"question": "Explain LCEL."},
            {
                "configurable": {
                    "max_output_chars": invalid_limit,
                }
            },
        )


def test_minimum_output_limit_is_accepted():
    result = apply_runtime_config(
        {"question": "Explain LCEL."},
        {
            "configurable": {
                "max_output_chars": MIN_OUTPUT_CHARS,
            }
        },
    )

    assert result["max_output_chars"] == MIN_OUTPUT_CHARS


def test_maximum_output_limit_is_accepted():
    result = apply_runtime_config(
        {"question": "Explain LCEL."},
        {
            "configurable": {
                "max_output_chars": MAX_OUTPUT_CHARS,
            }
        },
    )

    assert result["max_output_chars"] == MAX_OUTPUT_CHARS


def test_output_is_limited_to_configured_length():
    result = validate_configurable_output(
        {
            "answer": "A" * 1000,
            "max_output_chars": 200,
        }
    )

    assert len(result["answer"]) == 200


def test_empty_output_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        validate_configurable_output(
            {
                "answer": "   ",
                "max_output_chars": 500,
            }
        )


def test_chain_preserves_question_and_configuration():
    chain = build_configurable_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Explain LCEL."},
        config={
            "configurable": {
                "response_style": "concise",
                "max_output_chars": 500,
            }
        },
    )

    assert result["question"] == "Explain LCEL."
    assert result["response_style"] == "concise"
    assert result["max_output_chars"] == 500
    assert isinstance(result["answer"], str)
    assert result["answer"]


def test_chain_uses_detailed_configuration():
    chain = build_configurable_chain(model=fake_model())

    result = chain.invoke(
        {"question": "Explain LCEL."},
        config={
            "configurable": {
                "response_style": "detailed",
                "max_output_chars": 1000,
            }
        },
    )

    assert result["response_style"] == "detailed"
    assert len(result["answer"]) <= 1000


def test_chain_rejects_invalid_runtime_style():
    chain = build_configurable_chain(model=fake_model())

    with pytest.raises(ValueError, match="response_style"):
        chain.invoke(
            {"question": "Explain LCEL."},
            config={
                "configurable": {
                    "response_style": "unknown",
                }
            },
        )


def test_chain_rejects_invalid_question():
    chain = build_configurable_chain(model=fake_model())

    with pytest.raises((ValueError, TypeError)):
        chain.invoke({"question": ""})
