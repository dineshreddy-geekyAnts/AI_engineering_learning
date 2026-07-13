# 🤖 Autonomous Market Research & Competitor Analysis Agent

This project is a complete, educational, and production-grade implementation of a multi-step agent designed to solve a real-world business problem: **automated market research and competitor intelligence gathering**.

It is built using **LangChain** and **LangGraph**, powered by **Google Gemini** (`gemini-2.5-flash`).

---

## 🎯 The Real-World Use Case

Gathering competitor intelligence—such as feature checklists, pricing plans, and SWOT metrics—is a highly manual and time-consuming process. Market researchers, product managers, and founders spend hours:
1. Searching the web for competitor names and offerings.
2. Parsing multiple blogs, pricing pages, and community forums.
3. Comparing company offerings against standard industry benchmarks.
4. Structuring findings into a SWOT matrix and writing a report.

This **Competitor Analysis Agent** automates the entire workflow. By providing a target company and its industry, the agent autonomously formulates search queries, extracts competitor details, pulls industry-specific performance benchmarks, executes a SWOT analysis, and compiles a comprehensive Markdown report.

---

## 🧩 Key Concepts & Architecture

Unlike traditional linear LLM chains, this application is built as an **Agentic Workflow** using **LangGraph**. Below are the core architectural concepts demonstrated in this project:

```mermaid
graph TD
    Start([Start: Target & Industry]) --> ResearchNode[1. Research Node]
    ResearchNode -- Formulates queries & fetches web data --> SynthesisNode[2. Synthesis Node]
    SynthesisNode -- Parses features, pricing & retrieves industry benchmarks --> SwotNode[3. SWOT Node]
    SwotNode -- Generates SWOT matrix based on data vs. benchmarks --> CompilerNode[4. Report Compiler Node]
    CompilerNode -- Formats and saves markdown report --> End([End: Report Saved])
```

### 1. The Shared State (`state.py`)
In LangGraph, the agent's progress is managed via a **centralized state**. The state is a typed structure (`AgentState`) passed between compute units called nodes. Each node reads from this state, performs operations, and writes updates back to it.
* **Benefits**: Type safety, visibility into intermediate steps, and clean separation of concerns.

### 2. Nodes (`nodes.py`)
Nodes represent the execution steps or "brain centers" of the agent. A node takes the current state, performs logic (such as call an LLM or run a search tool), and returns a dictionary of state updates.
* **Research Node**: Asks the LLM to generate exactly 3 targeted search queries, then runs web searches to compile raw snippets.
* **Synthesis Node**: Evaluates raw web data, extracts structured competitor data (features, pricing, strengths/weaknesses), and looks up industry standards.
* **SWOT Node**: Synthesizes a strategic SWOT analysis by comparing competitor details with industry standards.
* **Compiler Node**: Compiles all findings into a polished Markdown report and writes it to a file.

### 3. Tools (`tools.py`)
Tools are interfaces that allow the LLM to interact with the external world or local databases.
* **Web Search**: Interfaces with LangChain's `DuckDuckGoSearchRun` to get real-time info without needing an API key.
* **Retrieve Benchmarks**: Queries a local database (`industry_benchmarks.json`) to find typical operational metrics (like gross margins or CAC payback times) for sectors like SaaS, E-commerce, or FinTech.
* **Save Report**: Writes the generated markdown report to the local file system.

### 4. Structured Output Processing
To avoid parsing unstructured text (which is brittle), this agent uses **Pydantic schemas** and LangChain's `.with_structured_output()` method:
* Formulates queries matching a `SearchQueries` schema.
* Extracts competitor profiles matching a `CompetitorList` schema.
* Formulates SWOT matrices matching a `SwotAnalysis` schema.
This guarantees the LLM outputs conform exactly to the Python data types required by the application.

---

## 📂 Project Directory Structure

```text
competitor_analysis_agent/
├── data/
│   └── industry_benchmarks.json   # Mock local database for industry standards
├── reports/                       # Directory where final markdown reports are saved
├── README.md                      # Detailed flow and concepts explanation (this file)
├── requirements.txt               # Project dependency package definitions
├── config.py                      # Environment config & API credential loader
├── state.py                       # LangGraph state schema definition
├── tools.py                       # Helper tools (Search, Database, File Writer)
├── nodes.py                       # Business logic for graph execution steps
├── graph.py                       # Connects nodes and compiles the StateGraph
└── main.py                        # Command Line Interface (CLI) runner script
```

---

## ⚙️ Installation & Setup

### 1. Install Dependencies
Ensure you are in the project directory and install the requirements:
```bash
pip install -r requirements.txt
```

### 2. Configure API Credentials
The agent requires a `GOOGLE_API_KEY` to run Gemini. 
* It automatically searches for a `.env` file in the workspace or the parent `notebooks/LangChain/` directories.
* You can also create a `.env` file directly inside `competitor_analysis_agent/`:
  ```env
  GOOGLE_API_KEY=your_gemini_api_key_here
  ```

---

## 🚀 Running the Agent

Run the agent via the command line, providing a company name and the industry:

### Example 1: Analyze a SaaS Company
```bash
python main.py --company "Linear" --industry "SaaS"
```

### Example 2: Analyze an EV Automotive Company
```bash
python main.py --company "Tesla" --industry "Automotive"
```

### Enable Verbose Logging
To view full background logs and agent reasoning outputs as they happen, add the `--verbose` flag:
```bash
python main.py --company "Shopify" --industry "E-commerce" --verbose
```

---

## 📈 Visualizing the Agent Output
Once execution completes:
1. The terminal streams the execution logs node-by-node.
2. A SWOT analysis summary preview is printed in the terminal.
3. The full detailed report is written to:
   `competitor_analysis_agent/reports/<company_name>_competitor_analysis.md`
