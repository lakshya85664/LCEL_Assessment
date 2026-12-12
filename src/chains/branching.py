
"""Task 3: Conditional LCEL execution using RunnableBranch."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import (
    RunnableBranch,
    RunnablePassthrough,
    RunnableLambda,
)
from langchain_google_genai import ChatGoogleGenerativeAI

from src.chains.pipe_chain import validate_input, validate_output

load_dotenv()


TECHNICAL_KEYWORDS = {
    "python", "programming", "code", "coding", "api",
    "database", "sql", "machine learning", "deep learning",
    "langchain", "lcel", "algorithm", "software",
    "docker", "backend", "javascript",
}


def classify_question(data: dict[str, Any]) -> dict[str, str]:
    """Classify a question as technical or general."""
    question = data["question"].lower()

    is_technical = any(
        keyword in question
        for keyword in TECHNICAL_KEYWORDS
    )

    category = "technical" if is_technical else "general"

    return {
        **data,
        "category": category,
    }


def is_technical(data: dict[str, Any]) -> bool:
    """Branch condition for technical questions."""
    return data["category"] == "technical"


def create_branch_model():
    """Create Gemini model."""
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


def build_branching_chain(model=None):
    """Build an LCEL chain with technical and general branches."""

    llm = model if model is not None else create_branch_model()

    technical_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a technical expert. "
                "Provide precise explanations with implementation "
                "details and practical examples where appropriate.",
            ),
            ("human", "{question}"),
        ]
    )

    general_prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful general assistant. "
                "Explain concepts in simple and accessible language.",
            ),
            ("human", "{question}"),
        ]
    )

    technical_chain = (
        technical_prompt
        | llm
        | StrOutputParser()
        | RunnableLambda(validate_output)
    )

    general_chain = (
        general_prompt
        | llm
        | StrOutputParser()
        | RunnableLambda(validate_output)
    )

    branch = RunnableBranch(
        (is_technical, technical_chain),
        general_chain,
    )

    
    chain = (
        RunnableLambda(validate_input)
        | RunnableLambda(classify_question)
        | RunnablePassthrough.assign(
            answer=branch
        )
    )


    return chain
