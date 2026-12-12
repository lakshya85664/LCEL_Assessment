
"""Execute Task 5: Failure Paths."""

import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

# Load API credentials from the project .env file.
load_dotenv(ROOT / ".env")

from langchain_core.runnables import RunnableLambda

from src.chains.failure_paths import (
    MAX_RETRIES,
    MAX_STEPS,
    WORKFLOW_TIMEOUT_SECONDS,
    ModelExecutionError,
    build_failure_chain,
    invoke_with_retries,
    invoke_with_timeout,
    quarantine_failure,
    save_failure_trace,
    validate_step_count,
)


def main():
    """Run the failure-aware LCEL workflow."""

    question = (
        "Explain how LCEL works in LangChain and "
        "describe two benefits of using the pipe operator."
    )

    start = time.perf_counter()

    attempts = 0
    errors = []
    status = "failed"
    answer = None
    quarantine_path = None
    error_type = None
    error_message = None

    print("=" * 65)
    print("TASK 5 - FAILURE PATHS")
    print("=" * 65)

    try:
        # Enforce workflow step limit.
        steps = 3

        validate_step_count(steps)

        print(f"Workflow steps: {steps}/{MAX_STEPS}")
        print(
            f"Workflow timeout: "
            f"{WORKFLOW_TIMEOUT_SECONDS} seconds"
        )
        print(f"Maximum retries: {MAX_RETRIES}")

        # Build LCEL chain.
        chain = build_failure_chain()

        # Retry wrapper.
        def execute_with_retries(payload):
            nonlocal attempts, errors

            result = invoke_with_retries(
                chain,
                payload,
            )

            attempts = result["attempts"]
            errors = result["errors"]

            return result["result"]

        retry_runnable = RunnableLambda(
            execute_with_retries
        )

        # Apply overall caller-side timeout.
        result = invoke_with_timeout(
            retry_runnable,
            {"question": question},
            timeout_seconds=WORKFLOW_TIMEOUT_SECONDS,
        )

        answer = result["answer"]
        status = "passed"

        print("\nExecution successful.")
        print(f"Attempts: {attempts}")
        print(
            "Estimated output tokens: "
            f"{result['estimated_output_tokens']}"
        )
        print(
            f"Answer length: {len(answer)} characters"
        )

        print("\nMODEL RESPONSE:")
        print("-" * 65)
        print(answer)

    except Exception as exc:
        if isinstance(exc, ModelExecutionError):
            attempts = MAX_RETRIES + 1
            errors = exc.errors

        elif attempts == 0:
            attempts = 1

        error_type = type(exc).__name__
        error_message = str(exc)

        print("\nExecution failed.")
        print(f"Error type: {error_type}")
        print(f"Error: {error_message}")

        if errors:
            print("\nINDIVIDUAL ATTEMPT ERRORS:")

            for item in errors:
                print(
                    f"Attempt {item['attempt']}: "
                    f"{item['error_type']} - "
                    f"{item['error']}"
                )

        quarantine_path = quarantine_failure(
            question=question,
            error=exc,
            attempts=attempts,
        )

        print(f"\nQuarantined at: {quarantine_path}")

    latency_ms = round(
        (time.perf_counter() - start) * 1000,
        2,
    )

    # Build execution trace.
    trace = {
        "task": "task5_failure_paths",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "status": status,
        "question": question,
        "steps_used": 3,
        "max_steps": MAX_STEPS,
        "attempts": attempts,
        "max_retries": MAX_RETRIES,
        "workflow_timeout_seconds": WORKFLOW_TIMEOUT_SECONDS,
        "latency_ms": latency_ms,
        "answer": answer,
        "error_type": error_type,
        "error_message": error_message,
        "errors": errors,
        "quarantine_path": (
            str(quarantine_path)
            if quarantine_path
            else None
        ),
    }

    # Save trace.
    trace_path = save_failure_trace(trace)

    # Save execution output.
    output_path = (
        ROOT
        / "evidence"
        / "outputs"
        / "task5_failure_paths_output.json"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(trace, indent=4),
        encoding="utf-8",
    )

    # Save execution log.
    log_path = (
        ROOT
        / "evidence"
        / "logs"
        / "task5_failure_paths.txt"
    )

    log_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    log_content = [
        "TASK 5 - FAILURE PATHS",
        f"Status: {status}",
        f"Attempts: {attempts}",
        f"Latency: {latency_ms} ms",
        f"Error type: {error_type}",
        f"Error: {error_message}",
        f"Trace: {trace_path}",
        f"Output: {output_path}",
        f"Quarantine: {quarantine_path}",
    ]

    if errors:
        log_content.append("")
        log_content.append("INDIVIDUAL ATTEMPT ERRORS:")

        for item in errors:
            log_content.append(
                f"Attempt {item['attempt']}: "
                f"{item['error_type']} - {item['error']}"
            )

    log_path.write_text(
        "\n".join(log_content),
        encoding="utf-8",
    )

    print("\n" + "=" * 65)
    print(f"FINAL STATUS: {status.upper()}")
    print(f"Attempts: {attempts}")
    print(f"Latency: {latency_ms} ms")
    print(f"Trace: {trace_path}")
    print(f"Output: {output_path}")
    print(f"Log: {log_path}")
    print("=" * 65)

    if status != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
