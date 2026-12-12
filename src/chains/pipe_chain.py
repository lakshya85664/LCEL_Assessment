
"""Task 1: LCEL pipe chain with validation and output parsing."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnableSerializable
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

MAX_INPUT_CHARS = 2000
MAX_OUTPUT_CHARS = 10000
APPROX_TOKEN_BUDGET = 500


def validate_input(data: dict[str, Any]) -> dict[str, str]:
    """Validate the incoming question and enforce basic input limits."""
    if not isinstance(data, dict):
        raise TypeError("Input must be a dictionary.")

    question = data.get("question")

    if not isinstance(question, str):
        raise TypeError("The 'question' field must be a string.")

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    if len(question) > MAX_INPUT_CHARS:
        raise ValueError(
            f"Question exceeds the {MAX_INPUT_CHARS}-character limit."
        )

    estimated_tokens = (len(question) + 3) // 4

    if estimated_tokens > APPROX_TOKEN_BUDGET:
        raise ValueError("Question exceeds the approximate token budget.")

    return {"question": question}


def normalize_question(data: dict[str, str]) -> dict[str, str]:
    """Normalize whitespace before sending the question to the prompt."""
    question = " ".join(data["question"].split())
    return {"question": question}


def validate_output(output: str) -> str:
    """Reject empty or excessively long model output."""
    if not isinstance(output, str):
        raise TypeError("Parsed model output must be a string.")

    output = output.strip()

    if not output:
        raise ValueError("Model returned an empty response.")

    if len(output) > MAX_OUTPUT_CHARS:
        raise ValueError("Model response exceeds the output character limit.")

    return output


def create_model() -> ChatGoogleGenerativeAI:
    """Create the Gemini chat model using an environment variable."""
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is missing. Configure it in your local .env file."
        )

    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
        timeout=30,
        max_retries=0,
        google_api_key=api_key,
    )


def build_pipe_chain(model=None) -> RunnableSerializable:
    """Build the LCEL pipeline. A model can be injected for testing."""
    llm = model if model is not None else create_model()

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a concise and accurate assistant. "
                "Answer the user's question clearly in a few sentences.",
            ),
            ("human", "{question}"),
        ]
    )

    chain = (
        RunnableLambda(validate_input)
        | RunnableLambda(normalize_question)
        | prompt
        | llm
        | StrOutputParser()
        | RunnableLambda(validate_output)
    )

    return chain


def run_pipe_chain(question: str, model=None) -> str:
    """Convenience function to execute the pipe chain."""
    chain = build_pipe_chain(model=model)
    return chain.invoke({"question": question})


def make_trace(
    question: str,
    output: str | None,
    status: str,
    latency_ms: float,
    error: str | None = None,
) -> dict:
    """Create a structured execution trace without storing secrets."""
    from datetime import datetime, timezone

    return {
        "task": "task_1_pipe_chain",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "input": {"question": question},
        "output": output,
        "latency_ms": round(latency_ms, 2),
        "error": error,
        "runnable_components": [
            "RunnableLambda(validate_input)",
            "RunnableLambda(normalize_question)",
            "ChatPromptTemplate",
            "ChatGoogleGenerativeAI",
            "StrOutputParser",
            "RunnableLambda(validate_output)",
        ],
    }
