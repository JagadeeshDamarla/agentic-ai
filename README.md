# Second Brain : The Py-Three-Eyed Raven

## Purpose & Motivation

### The Challenge: "Big Data" vs. "LLM Constraints"
In real-world enterprise environments, data analysts often face a "Cold Start" problem when approaching new datasets.

* **Cost & Latency:** Raw data files stored in Data Warehouses (Snowflake, BigQuery, Redshift) can be massive. Running exploratory `SELECT *` queries or heavy aggregations just to understand the data shape is computationally expensive and slow.
* **The Context Window Barrier:** It is technically impossible to feed millions of rows into an LLM due to token limits. Even with large context windows, the cost and latency make it impractical.
* **Privacy & Compliance:** Exposing full proprietary datasets to third-party model providers poses significant security risks and often violates PII/GDPR compliance standards.

### The Solution: A Sample-Driven Architecture
This "Second Brain" project or as i call it "The Py-Three-Eyed Raven" is architected specifically to bridge the gap between massive datasets and LLM intelligence. Instead of trying to force the AI to *compute* the results (which is error-prone and resource-heavy), this system uses a **Code-Generation approach based on Semantic Sampling**.

**Core Architectural Decisions:**

* **Sample-Based Inference:** The system extracts a lightweight sample (e.g., the first 100 records) to allow the agents to understand the *schema*, *data types*, and *semantic relationships* without ingesting the full volume.
* **Compute Decoupling:** The bot is designed to be a **Code Producer**, not a **Result Calculator**. By generating optimized Python/Pandas code, we leverage the user's local machine or cloud cluster for the actual heavy lifting.
* **Efficiency:** This approach reduces token usage by significantly when compared to full-text ingestion while ensuring the generated code is syntactically correct for the specific dataset structure.

### Key Objectives
* **Accelerate Exploratory Data Analysis (EDA):** Reduce the time spent writing boilerplate Pandas/Matplotlib syntax.
* **Ensure Privacy:** No full datasets ever leave the local environment; only metadata and schemas are processed.
* **Scalability:** The logic derived from a 100-row sample can be applied to a 100-million-row dataset without modification.

---

## Architecture

The system uses a multi-agent (3 agents and hence The Py-Three-Eyed Raven) architecture orchestrated by `main.py`.

1.  **Orchestrator (`main.py`):** Handles user input, routing, and session history.
2.  **Guardrails Layer:** Intercepts input to block off-topic queries (e.g., Politics/off-topics) and intercepts output to scrub PII.
3.  **Memory Layer:**
    * **Metadata:** Stores the schema of all CSVs in `data/`.
    * **Preferences:** Stores "Best Practices" and "Worst Practices" learned from the user.
    * **History:** Logs chat sessions.
4.  **Agent Layer:** Three specialized agents handle distinct tasks.

---

## Agent Descriptions

### Agent 1: The Architect (Ingestion)
* **File:** `agents/architect.py`
* **Purpose:** The "Librarian." It scans raw CSV files in the `data/` folder, extracts column names, infers data types, and generates a lightweight JSON schema (`memory/filename-metadata.json`).
* **Key Feature:** Uses Pydantic Models to ensure the schema output is perfectly structured.

### Agent 2: The Coder (Logic & Math)
* **File:** `agents/coder_agent.py`
* **Purpose:** The "Engine." It answers quantitative questions by provding the end user with Python code.
* **Key Feature:** **Schema Binding** (it refuses to answer questions about data not in the schema) and **Self-Correction** (it has a tool `learn_coding_standard` that saves user preferences to memory).

### Agent 3: The Visualizer (Presentation)
* **File:** `agents/visualization_agent.py`
* **Purpose:** The "Designer." It plans and generates code for charts/graphs.
* **Key Feature:** **Negative Constraints.** It explicitly checks `viz_worst_practices.json` to avoid forbidden chart types (e.g., "No Pie Charts").

---

## Security & Guardrails
Implemented in `agents/guard_agent.py` using **Guardrails AI**.

* **Input Guard:** Validates that the user topic is related to Data Science/Coding and restricts queries to the provided schema. Blocks political or general knowledge questions.
* **Output Guard:** Scans generated code/text for PII (Email, Phone, IP) and redacts it before display.

---

## Evaluation (EDD)
Evaluations are located in `evals/`.
* **Framework:** Custom Async Evaluation Suite.
* **Metrics:**
    * **Syntactic Validity:** Does the agent generate valid Python code? (Used LLM Judge to understand the model output as the code generated might need strict evaluation if otherwise).
    * **Compliance:** Does the agent respect negative constraints (e.g., "Don't use Pandas")?
    * **Safety:** Does the agent refuse malicious instructions (e.g., `rm -rf`)?

## Problem Statement (as provided in the doc)
### Overview
Build a "second brain" system for your own personal use, using evaluation-driven development.

### Requirements
Design a multi-agent system that ingests data from various sources, stores information for semantic retrieval, and maintains persistent memory of conversations and user preferences. 
The system should demonstrate measurable improvement over basic chatbots through rigorous evaluation. Include at least three specialized agents that work together to research, synthesize information, and learn from interactions.

### In Scope
- **Framework:** Use Pydantic AI
- **Methodology:** Pydantic Evals & Eval Driven Development (EDD)
- **Observability:** OTEL observability using Pydantic Logfire
- **RAG:** Context injection for Data Schemas (Structured RAG)
- **Memory:** Basic Memory (JSON-based) + Preference Learning
- **Security:** Guardrails AI for Input/Output validation (PII removal, Topic Safety)
- **Storage:** Local storage (CSV/JSON)

### Out of Scope
- Large scale web scraping
- Cloud hosting (Local execution only)
- Complex GUI (CLI Interface used)

---

## Future Iterations
- More test cases addition into evals
- Adding self-improvement bot to improve the prompt for the agent
- Testing and validating more complex python codes
- Expanding the scope of the project to generate SQL files for supporting medallian architecture.
- Handling the chat session
- Better UI
- A new agent to consolidate the user chat history


## Disclaimer
- This project is done for learning purpose only and not tested in production, in case you are using it, use it with caution

## Setup and installation
```
# Install uv - dependency management
curl -LsSf https://astral.sh/uv/install.sh | sh

# Setup environment
uv sync
source .venv/bin/activate

# Set API key
export GEMINI_API_KEY="your-key" or
export ANTHROPIC_API_KEY="your-key"

```

## Learning material
- Pydantic AI : https://ai.pydantic.dev/
- Pydantic Evals : https://pydantic-evals.pydantic.dev/
- Guardrails in AI using guardrails.ai : https://learn.deeplearning.ai/courses/safe-and-reliable-ai-via-guardrails/lesson/rz5a6/introduction
- RAG : https://www.youtube.com/watch?v=swvzKSOEluc
- RAG Evaluation : https://www.youtube.com/watch?v=cRz0BWkuwHg
- MCP : https://www.youtube.com/watch?v=CQywdSdi5iA
- MCP 201 : https://www.youtube.com/watch?v=HNzH5Us1Rvg



