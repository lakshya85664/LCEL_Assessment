
"""Execute Task 4: Configurability."""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

# Add project root to Python import path.
ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.chains.configurability import build_configurable_chain


def run_example(name, question, configuration):
    """Run one configuration and return its result."""

    chain = build_configurable_chain()

    start = time.perf_counter()

    result = chain.invoke(
        {"question": question},
        config={
            "configurable": configuration,
            "tags": ["task4", name],
            "metadata": {"task": "configurability", "example": name},
        },
    )

    latency_ms = round(
        (time.perf_counter() - start) * 1000,
        2,
    )

    return {
        "example": name,
        "configuration": configuration,
        "response_style": result["response_style"],
        "max_output_chars": result["max_output_chars"],
        "answer": result["answer"],
        "answer_length": len(result["answer"]),
        "latency_ms": latency_ms,
        "status": "passed",
    }


def main():
    question = (
        "Explain how LCEL works in LangChain and "
        "why the pipe operator is useful."
    )

    examples = [
        (
            "concise_response",
            question,
            {
                "response_style": "concise",
                "max_output_chars": 1000,
            },
        ),
        (
            "detailed_response",
            question,
            {
                "response_style": "detailed",
                "max_output_chars": 3000,
            },
        ),
    ]

    results = []

    print("=" * 65)
    print("TASK 4 - CONFIGURABILITY")
    print("=" * 65)

    for name, prompt, configuration in examples:
        print(f"\nRunning: {name}")

        result = run_example(name, prompt, configuration)
        results.append(result)

        print(f"Style: {result['response_style']}")
        print(f"Output length: {result['answer_length']}")
        print(f"Latency: {result['latency_ms']} ms")
        print("\nAnswer:")
        print(result["answer"])

    trace = {
        "task": "task4_configurability",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": "passed",
        "examples": results,
    }

    trace_path = ROOT / "traces" / "task4_configurability.json"
    output_path = (
        ROOT / "evidence" / "outputs"
        / "task4_configurability_output.json"
    )

    trace_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    trace_path.write_text(
        json.dumps(trace, indent=4),
        encoding="utf-8",
    )

    output_path.write_text(
        json.dumps(results, indent=4),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print("TASK 4 EXECUTION COMPLETED")
    print(f"Trace saved: {trace_path}")
    print(f"Output saved: {output_path}")
    print("=" * 65)


if __name__ == "__main__":
    main()
