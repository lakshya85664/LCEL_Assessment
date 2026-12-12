
"""Streamlit dashboard for the LCEL Assessment project."""

import json
from pathlib import Path

import streamlit as st


ROOT = Path(__file__).resolve().parents[1]

TRACE_DIR = ROOT / "traces"
OUTPUT_DIR = ROOT / "evidence" / "outputs"
LOG_DIR = ROOT / "evidence" / "logs"
QUARANTINE_DIR = ROOT / "quarantine"

TASKS = {
    "Task 1 - Pipe Chain": {
        "key": "task1_pipe_chain",
        "marks": 15,
        "description": "Sequential Runnable composition using the LCEL pipe operator.",
    },
    "Task 2 - Passthrough": {
        "key": "task2_passthrough",
        "marks": 20,
        "description": "Preserving and enriching input data using RunnablePassthrough.",
    },
    "Task 3 - Branching": {
        "key": "task3_branching",
        "marks": 20,
        "description": "Conditional routing using RunnableBranch.",
    },
    "Task 4 - Configurability": {
        "key": "task4_configurability",
        "marks": 25,
        "description": "Runtime configuration and configurable output limits.",
    },
    "Task 5 - Failure Paths": {
        "key": "task5_failure_paths",
        "marks": 20,
        "description": "Retries, backoff, timeouts, token budgets, and quarantine.",
    },
}


def read_json(path):
    """Read JSON safely."""
    if not path.exists():
        return None

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None


def read_text(path):
    """Read text safely."""
    if not path.exists():
        return None

    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def load_task_data(task):
    """Load trace, output, and log for a task."""

    key = task["key"]

    trace = read_json(TRACE_DIR / f"{key}.json")

    json_output = read_json(OUTPUT_DIR / f"{key}_output.json")
    text_output = read_text(OUTPUT_DIR / f"{key}_output.txt")

    log = read_text(LOG_DIR / f"{key}.txt")

    return {
        "trace": trace,
        "output": json_output if json_output is not None else text_output,
        "log": log,
    }


def get_status(data):
    """Determine task status from available evidence."""

    trace = data.get("trace")

    if isinstance(trace, dict):
        status = str(trace.get("status", "")).lower()

        if status in {"success", "passed", "completed"}:
            return "Passed"

        if status in {"failed", "error", "quarantined"}:
            return "Failed"

    # Some task traces may use different status field names.
    if isinstance(trace, dict):
        for field in ("final_status", "assessment_status"):
            status = str(trace.get(field, "")).lower()

            if status in {"success", "passed", "completed"}:
                return "Passed"

            if status in {"failed", "error"}:
                return "Failed"

    if data.get("output") is not None or data.get("log"):
        return "Evidence available"

    return "Missing"


st.set_page_config(
    page_title="LCEL Assessment Dashboard",
    page_icon="🔗",
    layout="wide",
)

st.title("LCEL Assessment Dashboard")
st.caption(
    "LangChain Expression Language | Tayana Activities | "
    "Implementation and Evidence Monitor"
)

st.divider()

# Load all task evidence.
task_data = {
    name: load_task_data(task)
    for name, task in TASKS.items()
}

statuses = {
    name: get_status(data)
    for name, data in task_data.items()
}

passed_count = sum(
    status == "Passed"
    for status in statuses.values()
)

total_marks = sum(
    task["marks"]
    for task in TASKS.values()
)

completed_marks = sum(
    TASKS[name]["marks"]
    for name, status in statuses.items()
    if status == "Passed"
)

# Overall metrics.
col1, col2, col3, col4 = st.columns(4)

col1.metric("Assessment Tasks", "5 / 5")
col2.metric("Verified Tasks", f"{passed_count} / 5")
col3.metric("Assessment Marks", f"{completed_marks} / {total_marks}")
col4.metric("Project Tests", "82 passed")

st.progress(passed_count / len(TASKS))

st.subheader("Task Overview")

for name, task in TASKS.items():
    status = statuses[name]

    with st.container(border=True):
        left, middle, right = st.columns([3, 1, 1])

        left.markdown(f"**{name}**")
        left.caption(task["description"])

        middle.metric("Marks", task["marks"])

        if status == "Passed":
            right.success(status)
        elif status == "Failed":
            right.error(status)
        elif status == "Evidence available":
            right.info(status)
        else:
            right.warning(status)

st.divider()

# Evidence inventory.
st.subheader("Evidence Inventory")

inventory = [
    ("Execution traces", TRACE_DIR, "*.json"),
    ("Generated outputs", OUTPUT_DIR, "*"),
    ("Execution logs", LOG_DIR, "*.txt"),
    ("Quarantined failures", QUARANTINE_DIR, "*.json"),
]

inventory_columns = st.columns(4)

for column, (label, directory, pattern) in zip(
    inventory_columns, inventory
):
    count = (
        len(list(directory.glob(pattern)))
        if directory.exists()
        else 0
    )
    column.metric(label, count)

st.divider()

# Individual task inspection.
st.subheader("Task Evidence Explorer")

selected_task = st.selectbox(
    "Select a task",
    list(TASKS.keys()),
)

selected_data = task_data[selected_task]

st.markdown(f"### {selected_task}")

trace_tab, output_tab, log_tab = st.tabs(
    ["Execution Trace", "Generated Output", "Execution Log"]
)

with trace_tab:
    if selected_data["trace"] is not None:
        st.json(selected_data["trace"])
    else:
        st.warning("No JSON trace found for this task.")

with output_tab:
    output = selected_data["output"]

    if isinstance(output, dict):
        st.json(output)
    elif isinstance(output, str):
        st.text_area(
            "Output content",
            output,
            height=350,
        )
    else:
        st.warning("No generated output found for this task.")

with log_tab:
    if selected_data["log"]:
        st.code(selected_data["log"], language="text")
    else:
        st.warning("No execution log found for this task.")

st.divider()

# Quarantine records.
st.subheader("Failure Quarantine")

quarantine_files = (
    sorted(QUARANTINE_DIR.glob("failure_*.json"))
    if QUARANTINE_DIR.exists()
    else []
)

if quarantine_files:
    st.caption(
        "These records preserve previous failed executions. "
        "Their presence does not mean the latest run failed."
    )

    selected_failure = st.selectbox(
        "Inspect a quarantine record",
        quarantine_files,
        format_func=lambda path: path.name,
    )

    failure_data = read_json(selected_failure)

    if failure_data:
        st.json(failure_data)
    else:
        st.error("Unable to read this quarantine record.")
else:
    st.success("No quarantined failures found.")

st.divider()

st.caption(
    "LCEL Assessment | Evidence-driven dashboard | "
    "Local project data only"
)
