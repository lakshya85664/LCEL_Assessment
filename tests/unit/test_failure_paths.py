
"""Unit tests for Task 5: Failure Paths."""

import json
import time

import pytest

from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

import src.chains.failure_paths as fp

from src.chains.failure_paths import (
    MAX_RETRIES,
    MAX_STEPS,
    MAX_INPUT_TOKENS,
    MAX_OUTPUT_TOKENS,
    StepLimitExceededError,
    TokenBudgetExceededError,
    ModelExecutionError,
    build_failure_chain,
    calculate_backoff,
    estimate_tokens,
    invoke_with_retries,
    invoke_with_timeout,
    quarantine_failure,
    save_failure_trace,
    validate_model_output,
    validate_request,
    validate_step_count,
)


# ---------------------------------------------------------
# Fake model
# ---------------------------------------------------------

def fake_model():
    """Return a deterministic fake model."""

    return RunnableLambda(
        lambda _: AIMessage(
            content="This is a successful test response."
        )
    )


# ---------------------------------------------------------
# Token estimation
# ---------------------------------------------------------

def test_estimate_tokens():
    assert estimate_tokens("LangChain LCEL") == 4


def test_estimate_tokens_rejects_non_string():
    with pytest.raises(TypeError):
        estimate_tokens(123)


# ---------------------------------------------------------
# Input validation
# ---------------------------------------------------------

def test_valid_request():
    result = validate_request(
        {"question": "Explain LCEL."}
    )

    assert result["question"] == "Explain LCEL."
    assert result["estimated_input_tokens"] > 0


def test_empty_question_is_rejected():
    with pytest.raises(ValueError):
        validate_request({"question": ""})


def test_missing_question_is_rejected():
    with pytest.raises(ValueError):
        validate_request({})


def test_invalid_input_type_is_rejected():
    with pytest.raises(TypeError):
        validate_request("Explain LCEL")


def test_oversized_question_is_rejected():
    with pytest.raises(ValueError, match="character"):
        validate_request(
            {"question": "A" * 2001}
        )


def test_input_token_budget_is_enforced(monkeypatch):
    monkeypatch.setattr(
        fp,
        "MAX_INPUT_TOKENS",
        2,
    )

    with pytest.raises(TokenBudgetExceededError):
        validate_request(
            {"question": "This question is too long."}
        )


# ---------------------------------------------------------
# Step limits
# ---------------------------------------------------------

def test_valid_step_count():
    assert validate_step_count(3) == 3


def test_maximum_step_count_is_allowed():
    assert validate_step_count(MAX_STEPS) == MAX_STEPS


def test_excessive_step_count_is_rejected():
    with pytest.raises(StepLimitExceededError):
        validate_step_count(MAX_STEPS + 1)


def test_negative_step_count_is_rejected():
    with pytest.raises(ValueError):
        validate_step_count(-1)


def test_invalid_step_type_is_rejected():
    with pytest.raises(TypeError):
        validate_step_count("3")


# ---------------------------------------------------------
# Exponential backoff
# ---------------------------------------------------------

def test_backoff_values():
    assert [
        calculate_backoff(i)
        for i in range(1, 6)
    ] == [1, 2, 4, 8, 8]


def test_backoff_rejects_zero_attempt():
    with pytest.raises(ValueError):
        calculate_backoff(0)


def test_backoff_rejects_invalid_attempt():
    with pytest.raises(TypeError):
        calculate_backoff("1")


# ---------------------------------------------------------
# Retry handling
# ---------------------------------------------------------

def test_retry_succeeds_after_failure():
    state = {"calls": 0}
    delays = []

    def unstable(_):
        state["calls"] += 1

        if state["calls"] < 3:
            raise RuntimeError("Temporary failure")

        return "success"

    runnable = RunnableLambda(unstable)

    result = invoke_with_retries(
        runnable,
        {"question": "test"},
        sleep_fn=delays.append,
    )

    assert result["result"] == "success"
    assert result["attempts"] == 3
    assert len(result["errors"]) == 2
    assert delays == [1, 2]


def test_retry_exhaustion_raises_error():
    state = {"calls": 0}
    delays = []

    def always_fails(_):
        state["calls"] += 1
        raise RuntimeError("Permanent failure")

    runnable = RunnableLambda(always_fails)

    with pytest.raises(ModelExecutionError):
        invoke_with_retries(
            runnable,
            {"question": "test"},
            sleep_fn=delays.append,
        )

    assert state["calls"] == MAX_RETRIES + 1
    assert len(delays) == MAX_RETRIES


# ---------------------------------------------------------
# Output validation
# ---------------------------------------------------------

def test_valid_output():
    result = validate_model_output("Valid answer")

    assert result["answer"] == "Valid answer"
    assert result["estimated_output_tokens"] > 0


def test_empty_output_is_rejected():
    with pytest.raises(ValueError):
        validate_model_output("   ")


def test_non_string_output_is_rejected():
    with pytest.raises(ValueError):
        validate_model_output(None)


def test_output_token_budget_is_enforced(monkeypatch):
    monkeypatch.setattr(
        fp,
        "MAX_OUTPUT_TOKENS",
        2,
    )

    with pytest.raises(TokenBudgetExceededError):
        validate_model_output(
            "This output exceeds the token budget."
        )


# ---------------------------------------------------------
# Quarantine
# ---------------------------------------------------------

def test_quarantine_creates_json_record(
    tmp_path,
    monkeypatch,
):
    quarantine_dir = tmp_path / "quarantine"

    monkeypatch.setattr(
        fp,
        "QUARANTINE_DIR",
        quarantine_dir,
    )

    error = RuntimeError("Test failure")

    path = quarantine_failure(
        question="Explain LCEL.",
        error=error,
        attempts=4,
    )

    assert path.exists()

    record = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert record["status"] == "quarantined"
    assert record["question"] == "Explain LCEL."
    assert record["attempts"] == 4
    assert record["error_type"] == "RuntimeError"


# ---------------------------------------------------------
# JSON trace
# ---------------------------------------------------------

def test_failure_trace_is_saved(
    tmp_path,
    monkeypatch,
):
    trace_dir = tmp_path / "traces"

    monkeypatch.setattr(
        fp,
        "TRACE_DIR",
        trace_dir,
    )

    record = {
        "task": "task5_failure_paths",
        "status": "failed",
        "attempts": 4,
        "error": "Test failure",
    }

    path = save_failure_trace(record)

    assert path.exists()

    saved = json.loads(
        path.read_text(encoding="utf-8")
    )

    assert saved["task"] == "task5_failure_paths"
    assert saved["status"] == "failed"


# ---------------------------------------------------------
# LCEL integration
# ---------------------------------------------------------

def test_failure_chain_successful_execution():
    chain = build_failure_chain(
        model=fake_model()
    )

    result = chain.invoke(
        {"question": "Explain LCEL."}
    )

    assert result["question"] == "Explain LCEL."
    assert result["answer"]
    assert result["estimated_output_tokens"] > 0


def test_failure_chain_rejects_invalid_input():
    chain = build_failure_chain(
        model=fake_model()
    )

    with pytest.raises(ValueError):
        chain.invoke(
            {"question": ""}
        )


def test_failure_chain_rejects_excessive_output(
    monkeypatch,
):
    monkeypatch.setattr(
        fp,
        "MAX_OUTPUT_TOKENS",
        2,
    )

    chain = build_failure_chain(
        model=fake_model()
    )

    with pytest.raises(TokenBudgetExceededError):
        chain.invoke(
            {"question": "Explain LCEL."}
        )


# ---------------------------------------------------------
# Workflow timeout
# ---------------------------------------------------------

def test_workflow_timeout_returns_result():
    runnable = RunnableLambda(
        lambda data: "success"
    )

    result = invoke_with_timeout(
        runnable,
        {"question": "test"},
        timeout_seconds=2,
    )

    assert result == "success"


def test_workflow_timeout_raises_error():
    runnable = RunnableLambda(
        lambda data: (
            time.sleep(1)
            or "success"
        )
    )

    with pytest.raises(
        TimeoutError,
        match="exceeded",
    ):
        invoke_with_timeout(
            runnable,
            {"question": "test"},
            timeout_seconds=0.1,
        )


def test_workflow_timeout_rejects_invalid_value():
    runnable = RunnableLambda(
        lambda data: "success"
    )

    with pytest.raises(ValueError):
        invoke_with_timeout(
            runnable,
            {"question": "test"},
            timeout_seconds=0,
        )
