
"""Execute Task 3: RunnableBranch."""

import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.chains.branching import build_branching_chain

TRACE_DIR = PROJECT_ROOT / "traces"
LOG_DIR = PROJECT_ROOT / "evidence" / "logs"
OUTPUT_DIR = PROJECT_ROOT / "evidence" / "outputs"

for directory in (TRACE_DIR, LOG_DIR, OUTPUT_DIR):
    directory.mkdir(parents=True, exist_ok=True)


def main():
    questions = [
        "Explain how Python decorators work.",
        "Why is communication important in everyday life?",
    ]

    chain = build_branching_chain()
    traces = []

    print("=" * 65)
    print("TASK 3 — RUNNABLE BRANCH")
    print("=" * 65)

    print("\nLCEL GRAPH:")
    print(chain.get_graph().draw_mermaid())

    for question in questions:
        print("\n" + "-" * 65)
        print("QUESTION:", question)

        start = time.perf_counter()

        try:
            result = chain.invoke({"question": question})
            latency_ms = (time.perf_counter() - start) * 1000

            record = {
                "question": question,
                "category": result["category"],
                "answer": result["answer"],
                "status": "success",
                "latency_ms": round(latency_ms, 2),
            }

            print("SELECTED BRANCH:", result["category"])
            print("ANSWER:", result["answer"])
            print(f"LATENCY: {latency_ms:.2f} ms")

        except Exception as exc:
            latency_ms = (time.perf_counter() - start) * 1000

            record = {
                "question": question,
                "status": "failed",
                "error": f"{type(exc).__name__}: {exc}",
                "latency_ms": round(latency_ms, 2),
            }

            print("STATUS: FAILED")
            print("ERROR:", record["error"])

        traces.append(record)

    trace_path = TRACE_DIR / "task3_branching.json"
    output_path = OUTPUT_DIR / "task3_branching_output.json"
    log_path = LOG_DIR / "task3_branching.txt"

    serialized = json.dumps(
        traces, indent=2, ensure_ascii=False
    )

    trace_path.write_text(serialized, encoding="utf-8")
    output_path.write_text(serialized, encoding="utf-8")
    log_path.write_text(serialized, encoding="utf-8")

    print("\nTrace saved:", trace_path)
    print("Output saved:", output_path)
    print("Log saved:", log_path)


if __name__ == "__main__":
    main()
