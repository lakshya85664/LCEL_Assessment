
"""Runtime-configurable LCEL chain."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnableLambda, RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI

from src.chains.pipe_chain import validate_input


DEFAULT_STYLE = "detailed"
DEFAULT_MAX_OUTPUT_CHARS = 3000

ALLOWED_STYLES = {"concise", "detailed"}
MIN_OUTPUT_CHARS = 200
MAX_OUTPUT_CHARS = 10000


def create_configurable_model():
    """Create the default Gemini model."""

    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        timeout=30,
        max_retries=0,
    )


def apply_runtime_config(data, config: RunnableConfig):
    """Apply validated runtime configuration to the input."""

    configurable = (config or {}).get("configurable", {})

    style = configurable.get("response_style", DEFAULT_STYLE)
    max_chars = configurable.get(
        "max_output_chars",
        DEFAULT_MAX_OUTPUT_CHARS,
    )

    if style not in ALLOWED_STYLES:
        raise ValueError(
            "response_style must be 'concise' or 'detailed'."
        )

    if isinstance(max_chars, bool) or not isinstance(max_chars, int):
        raise ValueError("max_output_chars must be an integer.")

    if not MIN_OUTPUT_CHARS <= max_chars <= MAX_OUTPUT_CHARS:
        raise ValueError(
            f"max_output_chars must be between "
            f"{MIN_OUTPUT_CHARS} and {MAX_OUTPUT_CHARS}."
        )

    if style == "concise":
        instruction = (
            "Answer briefly and directly. "
            "Use only the essential points."
        )
    else:
        instruction = (
            "Provide a detailed explanation with clear reasoning, "
            "practical examples, and useful details."
        )

    return {
        **data,
        "style_instruction": instruction,
        "response_style": style,
        "max_output_chars": max_chars,
    }


def validate_configurable_output(data):
    """Validate and enforce the configured output limit."""

    answer = data.get("answer")

    if not isinstance(answer, str) or not answer.strip():
        raise ValueError("The model returned an empty response.")

    max_chars = data["max_output_chars"]

    return {
        **data,
        "answer": answer.strip()[:max_chars],
    }


def build_configurable_chain(model=None):
    """Build the runtime-configurable LCEL chain."""

    llm = model if model is not None else create_configurable_model()

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a helpful AI assistant. "
                "{style_instruction}",
            ),
            ("human", "{question}"),
        ]
    )

    answer_chain = (
        prompt
        | llm
        | StrOutputParser()
    )

    chain = (
        RunnableLambda(validate_input)
        | RunnableLambda(apply_runtime_config)
        | RunnableLambda(
            lambda data: {
                **data,
                "answer": answer_chain.invoke(data),
            }
        )
        | RunnableLambda(validate_configurable_output)
    )

    return chain
