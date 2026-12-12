
"""Task 2: Preserve original input and add derived values using LCEL."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableLambda,
    RunnablePassthrough,
)
from langchain_google_genai import ChatGoogleGenerativeAI

from src.chains.pipe_chain import (
    validate_input,
    validate_output,
)

load_dotenv()


def normalize_question(data: dict[str, Any]) -> str:
    """Normalize whitespace without modifying the original input."""
    return " ".join(data["question"].split())


def count_words(data: dict[str, Any]) -> int:
    """Count words in the normalized question."""
    return len(normalize_question(data).split())


def create_passthrough_model():
    """Create Gemini with bounded request settings."""
    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY is missing.")

    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        temperature=0,
        timeout=30,
        max_retries=0,
        google_api_key=api_key,
    )


def build_passthrough_chain(model=None):
    """Build an LCEL chain that preserves original input."""

    llm = model if model is not None else create_passthrough_model()

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a clear and concise technical assistant. "
                "Answer the user's question in a few sentences.",
            ),
            ("human", "{normalized_question}"),
        ]
    )

    answer_chain = (
        prompt
        | llm
        | StrOutputParser()
        | RunnableLambda(validate_output)
    )

    chain = (
        RunnableLambda(validate_input)
        | RunnablePassthrough.assign(
            normalized_question=RunnableLambda(normalize_question),
            word_count=RunnableLambda(count_words),
        )
        | RunnablePassthrough.assign(
            answer=answer_chain
        )
    )

    return chain


def make_passthrough_trace(
    input_data: dict,
    result: dict | None,
    status: str,
    latency_ms: float,
    error: str | None = None,
) -> dict:
    """Create structured trace for passthrough execution."""

    from datetime import datetime, timezone

    return {
        "task": "task_2_passthrough",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "input": input_data,
        "output": result,
        "latency_ms": round(latency_ms, 2),
        "error": error,
        "preserved_original_input": (
            result.get("question") == input_data.get("question")
            if result else False
        ),
        "derived_fields": [
            "normalized_question",
            "word_count",
        ],
        "used_runnable_passthrough_assign": True,
    }
