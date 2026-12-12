
"""Failure handling and reliability safeguards for LCEL."""

import json
import time
from concurrent.futures import (
    ThreadPoolExecutor,
    TimeoutError as FutureTimeoutError,
)
from datetime import datetime, timezone
from pathlib import Path

from langchain_core.runnables import RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI


# ---------------------------------------------------------
# Reliability configuration
# ---------------------------------------------------------

MAX_STEPS = 5
MAX_RETRIES = 3

INITIAL_BACKOFF_SECONDS = 1
MAX_BACKOFF_SECONDS = 8

MODEL_TIMEOUT_SECONDS = 30
WORKFLOW_TIMEOUT_SECONDS = 35

MAX_INPUT_CHARS = 2000
MAX_INPUT_TOKENS = 500
MAX_OUTPUT_TOKENS = 1000

CHARS_PER_TOKEN_ESTIMATE = 4


# ---------------------------------------------------------
# Paths
# ---------------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

TRACE_DIR = ROOT / "traces"
QUARANTINE_DIR = ROOT / "quarantine"


# ---------------------------------------------------------
# Exceptions
# ---------------------------------------------------------

class StepLimitExceededError(Exception):
    """Raised when the workflow exceeds its step limit."""


class TokenBudgetExceededError(Exception):
    """Raised when a request exceeds its token budget."""


class ModelExecutionError(Exception):
    """Raised when model execution fails after retries."""

    def __init__(self, message, errors=None):
        super().__init__(message)
        self.errors = errors or []


# ---------------------------------------------------------
# Input validation and token estimation
# ---------------------------------------------------------

def estimate_tokens(text):
    """Estimate tokens using a character-based approximation."""

    if not isinstance(text, str):
        raise TypeError("Token estimation requires a string.")

    return (
        len(text) + CHARS_PER_TOKEN_ESTIMATE - 1
    ) // CHARS_PER_TOKEN_ESTIMATE


def validate_request(data):
    """Validate input and enforce the input token budget."""

    if not isinstance(data, dict):
        raise TypeError("Input must be a dictionary.")

    question = data.get("question")

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must be a non-empty string.")

    question = question.strip()

    if len(question) > MAX_INPUT_CHARS:
        raise ValueError("Question exceeds the character limit.")

    token_count = estimate_tokens(question)

    if token_count > MAX_INPUT_TOKENS:
        raise TokenBudgetExceededError(
            "Input exceeds the token budget."
        )

    return {
        **data,
        "question": question,
        "estimated_input_tokens": token_count,
    }


# ---------------------------------------------------------
# Step limit
# ---------------------------------------------------------

def validate_step_count(step_count):
    """Ensure the workflow stays within its step budget."""

    if isinstance(step_count, bool) or not isinstance(step_count, int):
        raise TypeError("Step count must be an integer.")

    if step_count < 0:
        raise ValueError("Step count cannot be negative.")

    if step_count > MAX_STEPS:
        raise StepLimitExceededError(
            f"Workflow exceeded the maximum of {MAX_STEPS} steps."
        )

    return step_count


# ---------------------------------------------------------
# Exponential backoff
# ---------------------------------------------------------

def calculate_backoff(attempt):
    """Calculate capped exponential backoff."""

    if isinstance(attempt, bool) or not isinstance(attempt, int):
        raise TypeError("Attempt must be an integer.")

    if attempt < 1:
        raise ValueError("Attempt must be at least 1.")

    delay = INITIAL_BACKOFF_SECONDS * (2 ** (attempt - 1))

    return min(delay, MAX_BACKOFF_SECONDS)


# ---------------------------------------------------------
# Retry handling
# ---------------------------------------------------------

def invoke_with_retries(runnable, payload, sleep_fn=time.sleep):
    """Invoke a runnable with bounded retries."""

    attempts = 0
    errors = []

    while attempts <= MAX_RETRIES:
        attempts += 1

        try:
            result = runnable.invoke(payload)

            if result is None:
                raise ValueError("Runnable returned no result.")

            return {
                "result": result,
                "attempts": attempts,
                "errors": errors,
            }

        except Exception as exc:
            error_record = {
                "attempt": attempts,
                "error_type": type(exc).__name__,
                "error": str(exc),
            }

            errors.append(error_record)

            if attempts > MAX_RETRIES:
                raise ModelExecutionError(
                    f"Execution failed after {attempts} attempts.",
                    errors=errors,
                ) from exc

            delay = calculate_backoff(attempts)

            sleep_fn(delay)


# ---------------------------------------------------------
# Workflow timeout
# ---------------------------------------------------------

def invoke_with_timeout(
    runnable,
    payload,
    timeout_seconds=WORKFLOW_TIMEOUT_SECONDS,
):
    """Bound how long the caller waits for a runnable."""

    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or timeout_seconds <= 0
    ):
        raise ValueError(
            "timeout_seconds must be a positive number."
        )

    executor = ThreadPoolExecutor(max_workers=1)
    future = executor.submit(runnable.invoke, payload)

    try:
        return future.result(timeout=timeout_seconds)

    except FutureTimeoutError as exc:
        future.cancel()

        raise TimeoutError(
            f"Workflow exceeded {timeout_seconds} seconds."
        ) from exc

    finally:
        # A running thread cannot be forcibly terminated.
        executor.shutdown(
            wait=False,
            cancel_futures=True,
        )


# ---------------------------------------------------------
# Model factory
# ---------------------------------------------------------

def create_reliable_model():
    """Create Gemini with a provider-side request timeout."""

    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        timeout=MODEL_TIMEOUT_SECONDS,
        max_retries=0,
    )


# ---------------------------------------------------------
# Output validation
# ---------------------------------------------------------

def validate_model_output(result):
    """Validate model output and enforce output token budget."""

    if not isinstance(result, str) or not result.strip():
        raise ValueError(
            "Model output must be a non-empty string."
        )

    result = result.strip()
    output_tokens = estimate_tokens(result)

    if output_tokens > MAX_OUTPUT_TOKENS:
        raise TokenBudgetExceededError(
            "Output exceeds the token budget."
        )

    return {
        "answer": result,
        "estimated_output_tokens": output_tokens,
    }


# ---------------------------------------------------------
# Quarantine
# ---------------------------------------------------------

def quarantine_failure(question, error, attempts):
    """Save failed execution details in a quarantine JSON file."""

    QUARANTINE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    timestamp = datetime.now(timezone.utc)

    record = {
        "timestamp": timestamp.isoformat(),
        "question": question,
        "attempts": attempts,
        "error_type": type(error).__name__,
        "error": str(error),
        "individual_errors": getattr(error, "errors", []),
        "status": "quarantined",
    }

    filename = (
        "failure_"
        + timestamp.strftime("%Y%m%d_%H%M%S_%f")
        + ".json"
    )

    path = QUARANTINE_DIR / filename

    path.write_text(
        json.dumps(record, indent=4),
        encoding="utf-8",
    )

    return path


# ---------------------------------------------------------
# JSON trace
# ---------------------------------------------------------

def save_failure_trace(record):
    """Persist execution information as JSON."""

    TRACE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    path = TRACE_DIR / "task5_failure_paths.json"

    path.write_text(
        json.dumps(record, indent=4),
        encoding="utf-8",
    )

    return path

# ---------------------------------------------------------
# Gemini response extraction
# ---------------------------------------------------------

def extract_model_text(response):
    """Extract text safely from a LangChain model response."""

    # AIMessage.text handles both string content and supported
    # structured text-content blocks.
    response_text = getattr(response, "text", None)

    if isinstance(response_text, str) and response_text.strip():
        return response_text.strip()

    # Fallback: inspect the content field directly.
    content = getattr(response, "content", None)

    if isinstance(content, str) and content.strip():
        return content.strip()

    if isinstance(content, list):
        text_parts = []

        for block in content:
            if isinstance(block, str) and block.strip():
                text_parts.append(block)

            elif isinstance(block, dict):
                block_text = block.get("text")

                if isinstance(block_text, str) and block_text.strip():
                    text_parts.append(block_text)

        combined_text = "\n".join(text_parts).strip()

        if combined_text:
            return combined_text

    # Include safe diagnostic metadata, not credentials or request data.
    metadata = getattr(response, "response_metadata", {}) or {}

    finish_reason = metadata.get("finish_reason")
    block_reason = metadata.get("block_reason")

    raise ValueError(
        "Gemini returned no extractable text. "
        f"Response type: {type(response).__name__}; "
        f"content type: {type(content).__name__}; "
        f"finish reason: {finish_reason}; "
        f"block reason: {block_reason}."
    )


def invoke_model(data, model):
    """Invoke the model and attach its extracted answer."""

    response = model.invoke(data["question"])
    answer = extract_model_text(response)

    return {
        **data,
        "raw_answer": answer,
    }


# ---------------------------------------------------------
# LCEL failure-aware chain
# ---------------------------------------------------------

def build_failure_chain(model=None):
    """Build an LCEL chain with input and output validation."""

    llm = (
        model
        if model is not None
        else create_reliable_model()
    )

    chain = (
        RunnableLambda(validate_request)
        | RunnableLambda(
            lambda data: invoke_model(data, llm)
        )
        | RunnableLambda(
            lambda data: {
                **data,
                **validate_model_output(data["raw_answer"]),
            }
        )
    )

    return chain
