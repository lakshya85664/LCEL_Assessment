
"""Execute Task 1: LCEL pipe chain and save evidence."""

import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.chains.pipe_chain import build_pipe_chain, make_trace


TRACE_DIR = PROJECT_ROOT / "traces"
OUTPUT_DIR = PROJECT_ROOT / "evidence" / "outputs"
LOG_DIR = PROJECT_ROOT / "evidence" / "logs"

for directory in (TRACE_DIR, OUTPUT_DIR, LOG_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def main():
    question = (
        "Explain how LangChain Expression Language helps compose "
        "multiple processing steps into a pipeline."
    )

    chain = build_pipe_chain()

    print("=" * 65)
    print("TASK 1 — LCEL PIPE CHAIN")
    print("=" * 65)

    print("\nLCEL GRAPH:")
    print(chain.get_graph().draw_mermaid())

    print("\nRUNNING PIPE CHAIN...")

    start = time.perf_counter()

    try:
        result = chain.invoke({"question": question})
        latency_ms = (time.perf_counter() - start) * 1000

        trace = make_trace(
            question=question,
            output=result,
            status="success",
            latency_ms=latency_ms,
        )

        output_path = OUTPUT_DIR / "task1_pipe_chain_output.txt"
        output_path.write_text(result, encoding="utf-8")

        print("\nMODEL OUTPUT:")
        print(result)
        print(f"\nLatency: {latency_ms:.2f} ms")
        print("Status: SUCCESS")

    except Exception as exc:
        latency_ms = (time.perf_counter() - start) * 1000

        trace = make_trace(
            question=question,
            output=None,
            status="failed",
            latency_ms=latency_ms,
            error=f"{type(exc).__name__}: {exc}",
        )

        print(f"\nStatus: FAILED")
        print(f"Error: {type(exc).__name__}: {exc}")

    trace_path = TRACE_DIR / "task1_pipe_chain.json"
    trace_path.write_text(
        json.dumps(trace, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    log_path = LOG_DIR / "task1_pipe_chain.txt"
    log_path.write_text(
        json.dumps(trace, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    print(f"\nTrace saved: {trace_path}")
    print(f"Log saved: {log_path}")


if __name__ == "__main__":
    main()
