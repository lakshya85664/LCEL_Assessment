# LCEL Assessment — LangChain Expression Language

A practical implementation of LangChain Expression Language (LCEL), demonstrating runnable composition, passthrough operations, conditional branching, runtime configurability, and reliable failure handling.

## 1. Project Overview

This project implements five LCEL engineering exercises as part of the Tayana Activities — LangChain for Agent Engineering course.

The implementation uses LangChain Runnables and Google's Gemini model to demonstrate how modular AI workflows can be composed, configured, tested, and monitored.

### Assessment Tasks

| Task | Topic | Marks |
|---|---|---:|
| 1 | Pipe Chain | 15 |
| 2 | Passthrough | 20 |
| 3 | Branching | 20 |
| 4 | Configurability | 25 |
| 5 | Failure Paths | 20 |
| **Total** | | **100** |

## 2. Technology Stack

- Python 3.13.9
- LangChain 1.6.0
- LangChain Core 1.9.4
- LangChain Google GenAI 4.6.0
- Google Gemini API
- Streamlit 1.68.0
- Pytest 9.2.0
- Pydantic 2.14.4
- Python-dotenv

## 3. Project Structure

```text
LCEL_Assessment/
│
├── dashboard/
│   └── app.py
│
├── docs/
│
├── evidence/
│   ├── logs/
│   └── outputs/
│
├── prompts/
│
├── quarantine/
│
├── reports/
│
├── src/
│   ├── __init__.py
│   └── chains/
│       ├── __init__.py
│       ├── pipe_chain.py
│       ├── passthrough.py
│       ├── branching.py
│       ├── configurability.py
│       └── failure_paths.py
│
├── tasks/
│   ├── task1_pipe_chain.py
│   ├── task2_passthrough.py
│   ├── task3_branching.py
│   ├── task4_configurability.py
│   └── task5_failure_paths.py
│
├── tests/
│   └── unit/
│       ├── test_pipe_chain.py
│       ├── test_passthrough.py
│       ├── test_branching.py
│       ├── test_configurability.py
│       └── test_failure_paths.py
│
├── traces/
│   ├── task1_pipe_chain.json
│   ├── task2_passthrough.json
│   ├── task3_branching.json
│   ├── task4_configurability.json
│   └── task5_failure_paths.json
│
├── .env
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The `evidence`, `docs`, `reports`, and `dashboard` directories also contain their generated project artifacts.

## 4. Installation and Setup

### Prerequisites

- Python 3.13 or compatible Python installation.
- Git (optional).
- Google Gemini API key.

### Step 1: Open the project

```cmd
cd /d E:\Tayana_Projects\Langchain_For_Agent_Engineering\LCEL_Assessment
```

### Step 2: Activate the virtual environment

```cmd
.venv\Scripts\activate
```

### Step 3: Install dependencies

```cmd
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Never commit the actual `.env` file or expose API credentials in source code.

## 5. Assessment Implementations

### Task 1 — Pipe Chain

File: `src/chains/pipe_chain.py`

Demonstrates sequential LCEL composition using the pipe operator (`|`).

Key components:

- RunnableLambda
- Input validation
- Question normalization
- ChatPromptTemplate
- ChatGoogleGenerativeAI
- StrOutputParser
- Output validation

Workflow:

```text
Input
  |
Validate Input
  |
Normalize Question
  |
Prompt Template
  |
Gemini Model
  |
String Output Parser
  |
Validate Output
  |
Final Response
```

### Task 2 — Passthrough

File: `src/chains/passthrough.py`

Demonstrates preserving original input while adding derived information.

Key components:

- RunnablePassthrough
- RunnablePassthrough.assign()
- Question normalization
- Word counting
- Answer generation

The original question is preserved while additional fields are added to the workflow state.

### Task 3 — Branching

File: `src/chains/branching.py`

Demonstrates conditional routing using RunnableBranch.

The implementation classifies questions into:

- Technical
- General

Each category follows a different prompt and response path.

### Task 4 — Configurability

File: `src/chains/configurability.py`

Demonstrates runtime configuration using RunnableConfig.

Features:

- Concise response style.
- Detailed response style.
- Configurable maximum output characters.
- Model injection for testing.
- Output validation.

### Task 5 — Failure Paths

File: `src/chains/failure_paths.py`

Demonstrates reliability safeguards for LCEL workflows.

Features:

- Maximum workflow step limit.
- Input and output token-budget estimation.
- Bounded retries.
- Exponential backoff.
- Model-level timeout.
- Workflow-level timeout.
- Failed execution quarantine.
- JSON execution traces.
- Detailed error records.

Retry configuration:

- Maximum retries: 3
- Maximum total attempts: 4
- Initial backoff: 1 second
- Maximum backoff: 8 seconds

Failed executions are stored in the `quarantine/` directory for inspection.

## 6. Running Individual Tasks

Run each task from the project root:

```cmd
python tasks\task1_pipe_chain.py
```

```cmd
python tasks\task2_passthrough.py
```

```cmd
python tasks\task3_branching.py
```

```cmd
python tasks\task4_configurability.py
```

```cmd
python tasks\task5_failure_paths.py
```

Tasks that call Gemini require a valid API key in the local environment.

## 7. Running Automated Tests

Run all tests:

```cmd
python -m pytest -v
```

Run tests with compact output:

```cmd
python -m pytest -q
```

Run an individual test module:

```cmd
python -m pytest tests\unit\test_pipe_chain.py -v
```

```cmd
python -m pytest tests\unit\test_passthrough.py -v
```

```cmd
python -m pytest tests\unit\test_branching.py -v
```

```cmd
python -m pytest tests\unit\test_configurability.py -v
```

```cmd
python -m pytest tests\unit\test_failure_paths.py -v
```

### Verified Test Results

| Test Module | Passed |
|---|---:|
| Pipe Chain | 11 |
| Passthrough | 11 |
| Branching | 9 |
| Configurability | 21 |
| Failure Paths | 30 |
| **Total** | **82** |

Latest recorded result:

```text
82 passed
```

## 8. Streamlit Dashboard

The project includes a local Streamlit dashboard for inspecting assessment progress and generated evidence.

Start the dashboard:

```cmd
streamlit run dashboard\app.py
```

Dashboard features:

- Assessment overview.
- Task completion status.
- Marks summary.
- Evidence inventory.
- Execution trace explorer.
- Generated output viewer.
- Execution log viewer.
- Quarantine record inspection.

The dashboard reads existing project evidence and does not automatically execute Gemini requests or rerun tests.

## 9. Evidence and Monitoring

The project maintains execution evidence in the following directories:

### `traces/`

Contains JSON execution traces for all five assessment tasks.

### `evidence/logs/`

Contains task execution logs.

### `evidence/outputs/`

Contains generated task outputs.

### `quarantine/`

Contains records of failed executions, including historical failures that were subsequently resolved.

### `reports/`

Reserved for final assessment and evidence reports.

## 10. Architecture Principles

The implementation follows these engineering principles:

1. Modular Runnable composition.
2. Clear input and output validation.
3. Reusable LCEL components.
4. Separation of implementation and task execution.
5. Automated unit testing.
6. Configurable model behavior.
7. Bounded retries and execution time.
8. Token-budget safeguards.
9. Failure quarantine and traceability.
10. Environment-based secret management.

## 11. Security Considerations

- API credentials are stored in environment variables.
- `.env` must remain excluded from version control.
- Input and output sizes are validated.
- Model calls have configured timeouts.
- Retry attempts are bounded.
- Failed executions are recorded for inspection.

## 12. Project Verification

The five assessment tasks have been implemented.

The latest recorded verification confirms:

- 82 automated tests passed.
- Task 5 live Gemini execution succeeded.
- Task 5 completed on its first attempt.
- A successful response was generated and validated.
- Execution trace, output JSON, and log were created.

## 13. Future Improvements

Potential extensions include:

- Distributed tracing and observability.
- More advanced token counting.
- Streaming response support.
- Multiple model providers.
- Persistent execution history.
- Production deployment.
- Human approval and review workflows.

## 14. Conclusion

This project demonstrates practical LCEL engineering through sequential composition, passthrough operations, conditional branching, runtime configurability, and failure handling.

It combines modular implementation, automated testing, live model execution, evidence generation, and a Streamlit monitoring dashboard into one assessment project.
