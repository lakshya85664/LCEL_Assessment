
"""Execute Task 2: RunnablePassthrough.assign()."""

import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.chains.passthrough import (
    build_passthrough_chain,
    make_passthrough_trace,
)

TRACE_DIR = PROJECT_ROOT / "traces"
OUTPUT_DIR = PROJECT_ROOT / "evidence" / "outputs"
LOG_DIR = PROJECT_ROOT / "evidence" / "logs"

for directory in (TRACE_DIR, OUTPUT_DIR, LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def main():
    input_data = {
        "question": (
            "   Explain   how RunnablePassthrough.assign "
            "preserves   original input in LCEL.   "
        )
    }

    print("=" * 65)
    print("TASK 2 — RUNNABLE PASSTHROUGH")
    print("=" * 65)

    chain = build_passthrough_chain()

    print("\nLCEL GRAPH:")
    print(chain.get_graph().draw_mermaid())

    start = time.perf_counter()

    try:
        result = chain.invoke(input_data)
        latency_ms = (time.perf_counter() - start) * 1000

        trace = make_passthrough_trace(
            input_data=input_data,
            result=result,
            status="success",
            latency_ms=latency_ms,
        )

        output_path = OUTPUT_DIR / "task2_passthrough_output.json"
        output_path.write_text(
            json.dumps(result, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        print("\nORIGINAL INPUT:")
        print(result["question"])

        print("\nNORMALIZED QUESTION:")
        print(result["normalized_question"])

        print("\nWORD COUNT:")
        print(result["word_count"])

        print("\nMODEL ANSWER:")
        print(result["answer"])

        print(f"\nLatency: {latency_ms:.2f} ms")
        print("Status: SUCCESS")

    except Exception as exc:
        latency_ms = (time.perf_counter() - start) * 1000

        trace = make_passthrough_trace(
            input_data=input_data,
            result=None,
            status="failed",
            latency_ms=latency_ms,
            error=f"{type(exc).__name__}: {exc}",
        )

        print("\nStatus: FAILED")
        print(f"Error: {type(exc).__name__}: {exc}")

    trace_path = TRACE_DIR / "task2_passthrough.json"
    log_path = LOG_DIR / "task2_passthrough.txt"

    serialized_trace = json.dumps(
        trace, indent=2, ensure_ascii=False
    )

    trace_path.write_text(serialized_trace, encoding="utf-8")
    log_path.write_text(serialized_trace, encoding="utf-8")

    print(f"\nTrace saved: {trace_path}")
    print(f"Log saved: {log_path}")


if __name__ == "__main__":
    main()
