# LCEL Assessment — System Architecture

## 1. Project Overview

This project demonstrates five core LangChain Expression Language (LCEL) capabilities through independently implemented and tested workflows.

The implementation uses LangChain Core runnables to compose processing steps, route inputs, preserve data, configure execution behavior, and handle failures.

The five assessment tasks are:

1. Pipe Chain
2. Passthrough
3. Branching
4. Configurability
5. Failure Paths

The project also includes automated tests, execution traces, evidence outputs, failure quarantine records, and a Streamlit dashboard.

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[User Input] --> B[Task Execution Scripts]

    B --> C1[Task 1: Pipe Chain]
    B --> C2[Task 2: Passthrough]
    B --> C3[Task 3: Branching]
    B --> C4[Task 4: Configurability]
    B --> C5[Task 5: Failure Paths]

    C1 --> D[LangChain LCEL Components]
    C2 --> D
    C3 --> D
    C4 --> D
    C5 --> D

    D --> E[Gemini Model]
    E --> F[Output Validation]

    F --> G[Execution Results]

    G --> H[JSON Traces]
    G --> I[Evidence Outputs]
    G --> J[Execution Logs]

    C5 --> K[Failure Quarantine]

    H --> L[Streamlit Dashboard]
    I --> L
    J --> L
    K --> L

    M[Automated Tests] --> C1
    M --> C2
    M --> C3
    M --> C4
    M --> C5
```

## 3. Main Components

| Component | Responsibility |
|---|---|
| `src/chains/` | Contains reusable LCEL chain implementations. |
| `tasks/` | Contains executable scripts for the five assessment tasks. |
| `tests/unit/` | Contains automated unit tests. |
| `traces/` | Stores structured JSON execution traces. |
| `evidence/logs/` | Stores execution logs. |
| `evidence/outputs/` | Stores task execution results. |
| `quarantine/` | Stores records of failed executions. |
| `dashboard/` | Contains the Streamlit evidence dashboard. |
| `docs/` | Contains project architecture documentation. |
| `reports/` | Stores final assessment reports. |
| `.env` | Stores local environment secrets and API credentials. |

## 4. Task 1 — Pipe Chain Architecture

### Objective

Build a sequential LCEL pipeline using the pipe operator (`|`).

Each component receives the output of the previous component.

### Execution Flow

```mermaid
flowchart TD
    A[User Question] --> B[validate_input]
    B --> C[normalize_question]
    C --> D[ChatPromptTemplate]
    D --> E[Gemini Chat Model]
    E --> F[StrOutputParser]
    F --> G[validate_output]
    G --> H[Final Response]
```

### Component Responsibilities

1. `validate_input`: Checks that the incoming question is valid.
2. `normalize_question`: Normalizes the question before processing.
3. `ChatPromptTemplate`: Builds the model prompt.
4. `ChatGoogleGenerativeAI`: Generates the response.
5. `StrOutputParser`: Extracts the response as text.
6. `validate_output`: Checks the generated response.

### Key LCEL Concept

The pipe operator connects runnable components into a sequential workflow.

```python
chain = (
    RunnableLambda(validate_input)
    | RunnableLambda(normalize_question)
    | prompt
    | model
    | StrOutputParser()
    | RunnableLambda(validate_output)
)
```

## 5. Task 2 — Passthrough Architecture

### Objective

Preserve the original input while adding calculated fields and generated output.

### Execution Flow

```mermaid
flowchart TD
    A[Original Input Dictionary] --> B[RunnablePassthrough.assign]
    B --> C[Add normalized_question]
    C --> D[Add word_count]
    D --> E[Execute Answer Chain]
    E --> F[Add answer Field]
    F --> G[Final Dictionary]
```

### Component Responsibilities

- `RunnablePassthrough`: Preserves the original input.
- `RunnablePassthrough.assign()`: Adds new fields without discarding existing fields.
- Answer chain: Generates the response using the model.
- Final dictionary: Contains the original question, calculated fields, and answer.

### Key LCEL Concept

Passthrough is useful when a workflow needs to retain input context while progressively enriching the data.

## 6. Task 3 — Branching Architecture

### Objective

Route incoming questions to different processing chains based on their classification.

### Execution Flow

```mermaid
flowchart TD
    A[User Question] --> B[validate_input]
    B --> C[classify_question]

    C --> D{Question Category}

    D -->|Technical| E[Technical Prompt]
    D -->|General| F[General Prompt]

    E --> G[Gemini Model]
    F --> G

    G --> H[StrOutputParser]
    H --> I[Final Answer]
```

### Component Responsibilities

1. Input validation checks the incoming question.
2. Classification identifies whether the question is technical or general.
3. `RunnableBranch` selects the appropriate processing chain.
4. The selected chain generates a response.
5. `StrOutputParser` extracts the final text.

### Key LCEL Concept

`RunnableBranch` supports conditional execution by selecting a runnable based on the input.

This avoids using the same prompt structure for every type of question.

## 7. Task 4 — Configurability Architecture

### Objective

Allow runtime configuration of response behavior without changing the underlying chain implementation.

### Execution Flow

```mermaid
flowchart TD
    A[User Input] --> B[Runtime Configuration]
    B --> C{Response Style}

    C -->|Concise| D[Concise Prompt]
    C -->|Detailed| E[Detailed Prompt]

    D --> F[Configured Model]
    E --> F

    F --> G[Generated Response]
    G --> H[Output Validation]
    H --> I{Within Character Limit?}

    I -->|Yes| J[Return Response]
    I -->|No| K[Raise Validation Error]
```

### Configurable Parameters

| Parameter | Purpose |
|---|---|
| `response_style` | Selects concise or detailed response behavior. |
| `max_output_chars` | Controls the permitted response length. |
| Model injection | Allows a model implementation to be supplied for testing or execution. |
| `RunnableConfig` | Supplies runtime configuration to the chain. |

### Key LCEL Concept

Runnable configuration separates execution settings from the chain's underlying composition.

The output character limit is validated after generation. It should not be confused with a provider-side token limit.

## 8. Task 5 — Failure Paths Architecture

### Objective

Improve workflow reliability through validation, bounded retries, timeouts, output checks, and failure quarantine.

### Execution Flow

```mermaid
flowchart TD
    A[Incoming Request] --> B[Validate Request]
    B --> C[Validate Step Count]
    C --> D[Estimate Input Token Budget]
    D --> E[Invoke Model]

    E --> F{Execution Successful?}

    F -->|Yes| G[Validate Model Output]
    G --> H{Output Valid?}

    H -->|Yes| I[Return Successful Result]
    H -->|No| J[Record Failure]

    F -->|No| K{Retries Remaining?}

    K -->|Yes| L[Calculate Capped Backoff]
    L --> M[Retry Model Execution]
    M --> F

    K -->|No| J

    J --> N[Save Failure Trace]
    N --> O[Quarantine Failed Output]
```

### Reliability Controls

| Control | Implementation |
|---|---|
| Maximum steps | `MAX_STEPS = 5` |
| Maximum retries | `MAX_RETRIES = 3` |
| Backoff | Exponential backoff with a capped delay. |
| Model timeout | `MODEL_TIMEOUT_SECONDS = 30` |
| Workflow timeout | `WORKFLOW_TIMEOUT_SECONDS = 35` |
| Input character limit | `MAX_INPUT_CHARS = 2000` |
| Input token estimate | `MAX_INPUT_TOKENS = 500` |
| Output token estimate | `MAX_OUTPUT_TOKENS = 1000` |
| Failure handling | Failure traces and quarantine records. |

### Retry Strategy

The retry strategy uses exponential backoff with a maximum delay.

Example delay progression:

- First retry: 1 second
- Second retry: 2 seconds
- Third retry: 4 seconds
- Subsequent calculated delays are capped at 8 seconds.

The implementation limits retries to prevent uncontrolled repeated execution.

### Failure Quarantine

Failed execution records are stored separately from successful outputs.

This helps with:

- Debugging failed model calls.
- Inspecting execution errors.
- Reviewing retry behavior.
- Maintaining failure evidence.
- Preventing failed outputs from being treated as successful results.

### Timeout Consideration

The timeout wrapper uses a separate execution thread. A timed-out thread cannot necessarily be forcibly terminated. The model's own timeout is therefore also configured to limit network execution duration.

## 9. Data and Evidence Flow

```mermaid
flowchart LR
    A[Task Execution] --> B[Execution Result]
    B --> C[JSON Trace]
    B --> D[Output JSON]
    B --> E[Execution Log]

    A --> F[Failure Handling]
    F --> G[Quarantine JSON]

    C --> H[Evidence Dashboard]
    D --> H
    E --> H
    G --> H
```

### Evidence Categories

**Execution traces**

JSON files record structured information about task execution.

**Evidence outputs**

Output files preserve the results produced by each task.

**Execution logs**

Text logs provide readable execution information.

**Quarantine records**

JSON records preserve information about failed executions.

## 10. Automated Testing Architecture

The project uses pytest for automated verification.

```mermaid
flowchart TD
    A[pytest] --> B[Unit Test Suite]

    B --> C[Pipe Chain Tests]
    B --> D[Passthrough Tests]
    B --> E[Branching Tests]
    B --> F[Configurability Tests]
    B --> G[Failure Paths Tests]

    C --> H[Test Results]
    D --> H
    E --> H
    F --> H
    G --> H

    H --> I[82 Passing Tests]
```

### Verified Test Results

| Assessment Task | Tests Passed |
|---|---:|
| Pipe Chain | 11 |
| Passthrough | 11 |
| Branching | 9 |
| Configurability | 21 |
| Failure Paths | 30 |
| **Total** | **82** |

The complete test suite was verified using:

```cmd
python -m pytest -q
```

Verified result:

```text
82 passed
```

## 11. Streamlit Dashboard Architecture

The Streamlit dashboard provides a read-only interface for inspecting the project's evidence.

It reads local project artifacts rather than making additional Gemini API calls.

Its responsibilities include:

- Displaying assessment progress.
- Showing task completion information.
- Exploring execution traces.
- Viewing task output files.
- Inspecting execution logs.
- Reviewing quarantine records.

The dashboard is launched using:

```cmd
streamlit run dashboard\app.py
```

## 12. Security and Reliability Principles

The project follows these principles:

1. API credentials are stored in local environment variables.
2. `.env` must not be committed to version control.
3. `.env.example` documents the expected configuration without exposing secrets.
4. Input validation occurs before model execution.
5. Execution steps and retries are bounded.
6. Model and workflow timeouts are configured.
7. Generated outputs are validated.
8. Failed executions are recorded separately.
9. JSON traces support debugging and auditability.
10. Automated tests validate expected behavior.

## 13. Overall Architecture Summary

This project demonstrates how LCEL can be used to build modular and maintainable LLM workflows.

The five tasks cover sequential composition, input preservation, conditional routing, runtime configurability, and failure handling.

Together, these capabilities provide a foundation for building more reliable LangChain applications.

The architecture separates chain implementation, task execution, automated testing, evidence collection, and dashboard visualization.

This separation makes the project easier to test, maintain, extend, and debug.