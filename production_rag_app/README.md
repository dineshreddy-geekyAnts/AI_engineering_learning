# Enterprise-Grade RAG Learning Hub

Welcome to the **Enterprise-Grade Retrieval-Augmented Generation (RAG) Learning Hub**. This project is a modular, production-ready RAG application designed to teach you RAG concepts through highly documented code, practical tests, a CLI interface, and a modern, interactive visual dashboard.

---

## 📖 What is Retrieval-Augmented Generation (RAG)?

Large Language Models (LLMs) are trained on massive public datasets, giving them broad general knowledge. However, they suffer from two major limitations in production:
1. **Knowledge Cutoffs**: They cannot know information published after their training cutoff date.
2. **Hallucination**: When asked about proprietary, specialized, or private documents they haven't seen, they often manufacture convincing but incorrect facts.

**RAG** solves this by dynamically fetching relevant context from your private documents and injecting it into the prompt before passing it to the LLM. Essentially, instead of expecting the model to *memorize* the answer, RAG gives the model an open-book exam containing the exact pages needed to answer the question.

---

## 🔄 The 6 Stages of the RAG Lifecycle

This codebase is split into modular files mapping directly to the RAG lifecycle:

```mermaid
graph TD
    A[Raw Documents: PDF, TXT, MD] -->|1. Parse & Ingest| B(document_processor.py)
    B -->|2. Chunk & Split| C[Document Chunks]
    C -->|3. Generate Embeddings| D(embeddings.py)
    D -->|4. Persist & Index| E(vector_store.py: ChromaDB)
    F[User Query] -->|Translate Query to Embedding| D
    D -->|5. Semantic Vector Search| E
    E -->|Retrieve Top-K Chunks| G(rag_chain.py)
    G -->|6. Inject Prompt & Synthesize| H[LLM: Gemini / OpenAI]
    H -->|Fact-Grounded Response| I[User Output]
```

### 1. Ingestion (Parsing)
* **Code location:** [document_processor.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/document_processor.py)
* **Concept:** Raw documents contain styling, layouts, and page breaks. We use libraries like `pypdf` to strip this styling, extracting raw text along with source metadata (filename, page numbers) to enable future citations.

### 2. Chunking (Text Splitting)
* **Code location:** [document_processor.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/document_processor.py)
* **Concept:** We break text into small segments (e.g. 600 characters). 
  * **Chunk Size:** If too large, search queries get diluted; if too small, the text block loses its semantic meaning.
  * **Chunk Overlap (e.g. 120 chars):** Shares text across adjacent boundaries to ensure information split in half (like a phone number or key statistic) is readable in both adjacent blocks.
  * **Recursive Splitting:** Prioritizes splitting on logical paragraph breaks (`\n\n`), then lines (`\n`), then spaces (` `), preventing sentences from getting sliced in half.

### 3. Embeddings (Vectorization)
* **Code location:** [embeddings.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/embeddings.py)
* **Concept:** Text chunks are sent to an embedding model (like Google's `text-embedding-004`). The model converts the text into a 768-dimensional coordinate array. Words/paragraphs with similar *semantic meanings* will end up close together in this 768-dimensional space, regardless of the actual vocabulary used.

### 4. Vector Database (Indexing & Storage)
* **Code location:** [vector_store.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/vector_store.py)
* **Concept:** ChromaDB persists these high-dimensional vector coordinates to disk. Instead of searching row-by-row, it uses specialized algorithms (like Hierarchical Navigable Small World, or HNSW) to compare search coordinates using **Cosine Similarity** (the angle between vectors).
* **De-duplication:** Our implementation automatically deletes older chunks of a file if you re-upload it, preventing duplicate search results.

### 5. Retrieval & Thresholding
* **Code location:** [vector_store.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/vector_store.py)
* **Concept:** We convert the user's query into a vector and retrieve the top `k=4` closest chunks. However, if the closest match is only a 20% match (completely irrelevant text), we filter it out using a `SIMILARITY_THRESHOLD = 0.40`. This prevents the LLM from synthesizing answers based on garbage context.

### 6. Synthesis (LLM Prompt Orchestration)
* **Code location:** [rag_chain.py](file:///Users/akepatidineshreddy/Desktop/AI_engineering/production_rag_app/src/rag_chain.py)
* **Concept:** The system prompt isolates the retrieved chunks and instructs the LLM: *"Answer the question using ONLY the context provided. If you cannot answer it, reply with a standard apology."* 
  * **Temperature = 0.0:** Disables creativity/randomness, forcing the model to make deterministic, factual inferences.
  * **Citations:** We return source filenames, chunk indexes, and matching scores so the client can audit *exactly* what files were referenced.

---

## 🛠️ Project Structure

```text
production_rag_app/
│
├── chroma_db/                  # Persistent storage directory for Chroma vector database
├── data/                       # Ingested raw files directory (PDF, TXT, MD)
├── src/
│   ├── __init__.py
│   ├── config.py               # Env loaders, hyperparameters, credentials validation
│   ├── document_processor.py   # Document parsing and recursive character chunking
│   ├── embeddings.py           # Embeddings adapter (Google GenAI / OpenAI)
│   ├── vector_store.py         # Persistent ChromaDB collections and retrieval logic
│   ├── rag_chain.py            # System prompting, grounding, and LLM Orchestration
│   └── api.py                  # FastAPI REST endpoints for UI and client integrations
│   └── frontend/               # Premium learning playground dashboard
│       ├── index.html          
│       ├── style.css           # Glassmorphism dark theme, pulsing visual states
│       └── app.js              # Real-time visual trace logic & API polling
│
├── tests/
│   └── test_rag.py             # Automated unit tests for chunking & boundaries
│
├── cli.py                      # Command Line Interface runner
├── requirements.txt            # Target project dependencies
└── README.md                   # This explanation file
```

---

## 🚀 Setup & Execution Guide

### 1. Configure Environment Variables
Make sure you have a `.env` file in your workspace containing your Google Gemini API Key:
```env
GOOGLE_API_KEY=your_google_api_key_here
```
*(If you want to use OpenAI instead, set `EMBEDDING_PROVIDER=openai`, `LLM_PROVIDER=openai`, and add `OPENAI_API_KEY=your_openai_key`)*

---

### 2. Run Automated Verification Tests
Verify the document parsing and text splitting logic runs successfully on your system:
```bash
python -m unittest production_rag_app/tests/test_rag.py
```

---

### 3. Use the Command Line Interface (CLI)
You can ingest documents and query them directly in the terminal without running a server:

* **List Ingested Files:**
  ```bash
  python production_rag_app/cli.py list
  ```

* **Ingest a Document:**
  Provide a markdown, plain text, or PDF file:
  ```bash
  python production_rag_app/cli.py ingest path/to/your_document.pdf
  ```

* **Query the RAG Pipeline:**
  ```bash
  python production_rag_app/cli.py query "What are the main findings in my document?"
  ```

---

### 4. Run the Web Interface (FastAPI + HTML Playground)
Start the local FastAPI development server:
```bash
uvicorn production_rag_app.src.api:app --reload --port 8000
```
Once started, open your web browser and navigate to:
👉 **[http://localhost:8000](http://localhost:8000)**

### 🖥️ Interactive Web UI Features:
1. **Ingest Form:** Drag-and-drop text/PDF files to watch ChromaDB parse and save them in real-time.
2. **Execution Flow Visualizer:** When you query the chat, watch the flowchart highlight steps sequentially (Query -> Embed -> Vector Search -> Context Inject -> LLM Synthesis) and see the educational tips update dynamically to explain what occurs at each step.
3. **Citation Inspector:** Click **Show Retrieved Chunks** inside the agent responses to view matching scores, chunk IDs, and the raw text snippets utilized by the LLM.
