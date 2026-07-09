# Professional AI Engineering Course

Welcome to the **AI Engineering Course**. This repository contains a production-grade, structured curriculum designed to take you from a beginner in AI application development to an intermediate AI Engineer. 

The course is split into two core sections:
1. **Conceptual Foundations (Days 1–4):** Deep-dives into the architecture, design patterns, prompt engineering tactics, model selection matrices, and evaluation strategies of modern AI systems.
2. **LangChain Developer Course (Days 1–6):** Hands-on development modules building practical, structured applications using the latest LangChain (v0.2+) ecosystem and LCEL.

---

## 📚 Course Curriculum

```
AI-Engineering-Course/
├── notebooks/
│   ├── Day-01-Introduction-to-AI-Engineering/
│   │   ├── Day-01-Introduction-to-AI-Engineering.ipynb (Conceptual)
│   │   └── AI-Engineer.md (Career Reference Guide)
│   ├── Day-02-Prompt-Engineering/
│   │   └── Day-02-Prompt-Engineering.ipynb (Conceptual)
│   ├── Day-03-Choosing-the-Right-LLM/
│   │   └── Day-03-Choosing-the-Right-Model.ipynb (Conceptual)
│   ├── Day-04-Model-Evaluation/
│   │   └── Day-04-Model-Evaluation.ipynb (Conceptual)
│   │
│   └── LangChain/
│       ├── Day-01/
│       │   └── Day-01-Introduction-to-LangChain.ipynb (Hands-on)
│       ├── Day-02/
│       │   └── Day-02-Prompt-Templates.ipynb (Hands-on)
│       ├── Day-03/
│       │   └── Day-03-Chains.ipynb (Hands-on)
│       ├── Day-04/
│       │   └── Day-04-Memory.ipynb (Hands-on)
│       ├── Day-05/
│       │   └── Day-05-Retrieval.ipynb (Hands-on / RAG)
│       ├── Day-06/
│       │   └── Day-06-Intermediate-LangChain.ipynb (Hands-on / Agents)
│       ├── Day-07/
│       │   ├── Day-07-Advanced-RAG.ipynb (Hands-on / Advanced RAG)
│       │   └── Teacher_Guide.md (Lecture prep & teaching script)
│       ├── Day-08/
│       │   ├── Day-08-LangGraph.ipynb (Hands-on / Stateful Agents)
│       │   └── Teacher_Guide.md (Lecture prep & teaching script)
│       └── Day-09/
│           ├── Day-09-Evaluation-and-Ops.ipynb (Hands-on / LLMOps)
│           └── Teacher_Guide.md (Lecture prep & teaching script)
```

---

## 🛠️ Environment Setup & Quickstart

Follow these instructions to set up your environment and run the code.

### Prerequisites
*   **Python 3.12+** installed on your system.
*   An **OpenAI API Key** (or another model provider API key) for running the LangChain notebooks.

### 1. Clone & Initialize the Virtual Environment
Create a localized Python environment to avoid package dependency conflicts:

```bash
# Create the virtual environment
python -m venv .venv

# Activate the virtual environment
# On macOS / Linux:
source .venv/bin/activate

# On Windows (Command Prompt):
# .venv\Scripts\activate.bat

# On Windows (PowerShell):
# .venv\Scripts\Activate.ps1
```

### 2. Install Project Dependencies
Upgrade `pip` and install all required course dependencies:

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Configure Local API Keys
For the LangChain notebooks, create a `.env` file in the root of the project:

```bash
# Create a .env file
touch .env
```

Open `.env` and add your API keys:

```env
OPENAI_API_KEY=your_openai_api_key_here
```

### 4. Running Jupyter Notebook
Launch Jupyter Notebook to start coding:

```bash
jupyter notebook
```
This will open the Jupyter dashboard in your web browser. Navigate to the `notebooks/` directory to begin.

---

## 💻 VS Code Setup (Recommended)
If you use Visual Studio Code:
1. Open the project root folder in VS Code.
2. Install the **Python** and **Jupyter** extensions.
3. Open any `.ipynb` file.
4. Click **Select Kernel** in the top-right corner of the editor.
5. Select **Python Environments...** and choose `.venv/bin/python`.

---

## 🚀 Target Skills Learned

*   **System Architecture:** Design standard AI application flows, agent loops, and evaluation frameworks.
*   **Prompting Paradigms:** Design structured inputs (XML/JSON), guardrails, few-shot contexts, and reasoning loops (ReAct, CoT).
*   **Model Selection:** Align model capacity, latency, cost, and context limits to business requirements.
*   **LangChain Expression Language (LCEL):** Build clean, parallelizable, streaming-enabled, and type-safe model pipelines.
*   **RAG Architecture:** Build document loader, splitting, embedding, and vector store pipelines for custom data.
*   **Functional Agents:** Bind tools to chat models, manage state, format outputs, and handle errors.
*   **Advanced Retrieval & Compression:** Implement multi-query translation, reranking, contextual document compression, and structured semantic routing.
*   **Stateful Agent Graphs:** Build looping, cyclic state machines using LangGraph, including human-in-the-loop validation checkpoints and multi-agent supervisory networks.
*   **Telemetry & Production Evals:** Configure LangSmith tracing, custom run tags, offline evaluation datasets, LLM-as-a-judge scorers, and input/output schema-correction guardrail chains.

