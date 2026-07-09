/**
 * Production RAG Sandbox Frontend Logic
 * Implements AJAX calls to the FastAPI backend, local state management,
 * drag-and-drop file upload, custom citations rendering, and
 * the sequential RAG pipeline visualizer.
 */

// API Configuration Constants
const API_URL = ""; // Relative path (endpoints hosted on same FastAPI port)

// Global Application State
const state = {
    documents: [],
    selectedFile: null,
    isProcessingQuery: false
};

// Pipeline Explanations for each step (Educational text)
const pipelineExplanations = {
    idle: "The pipeline is idle. Ingest documents and type a message below to watch how Retrieval-Augmented Generation bridges the gap between static documents and LLM reasoning in real-time.",
    query: "<strong>Step 1: User Query.</strong> The user asks a question. In normal LLM systems, this goes straight to the model. In RAG, we first route it through a retriever to gather relevant knowledge chunks.",
    embed: "<strong>Step 2: Embed Query.</strong> The user's query text is sent to Google's <em>text-embedding-004</em> model. It is translated into a 768-dimensional vector (coordinate array) representing its mathematical semantic meaning.",
    retrieve: "<strong>Step 3: Vector Similarity Search.</strong> ChromaDB compares the query vector against all indexed chunk vectors using Cosine Similarity. The top matching chunks (closest angles) are retrieved.",
    prompt: "<strong>Step 4: Prompt Construction.</strong> The retrieved text chunks are formatted and injected directly into a system prompt. This forces the LLM to restrict its answers to only the provided document content.",
    llm: "<strong>Step 5: LLM Synthesis.</strong> The Gemini 1.5 Flash model processes the context-enriched prompt, synthesizes the facts, and compiles a final fact-grounded answer containing accurate citations."
};

// DOM Elements
const apiStatusDot = document.querySelector(".pulse-dot");
const apiStatusTxt = document.getElementById("api-status");
const docList = document.getElementById("document-list");
const uploadForm = document.getElementById("upload-form");
const fileInput = document.getElementById("file-input");
const dropArea = document.getElementById("drop-area");
const fileSelectedDiv = document.getElementById("file-selected");
const selectedFilenameSpan = document.getElementById("selected-filename");
const clearFileBtn = document.getElementById("clear-file");
const submitBtn = document.getElementById("submit-btn");
const ingestStatusDiv = document.getElementById("ingest-status");
const refreshDocsBtn = document.getElementById("refresh-docs");
const chatMessages = document.getElementById("chat-messages");
const chatForm = document.getElementById("chat-form");
const queryInput = document.getElementById("query-input");
const sendBtn = document.getElementById("send-btn");
const clearChatBtn = document.getElementById("clear-chat");
const pipelineText = document.getElementById("explanation-text");

// Pipeline visualizer step elements
const stepElements = {
    query: document.getElementById("step-query"),
    embed: document.getElementById("step-embed"),
    retrieve: document.getElementById("step-retrieve"),
    prompt: document.getElementById("step-prompt"),
    llm: document.getElementById("step-llm")
};

// --- INITIALIZATION ---
document.addEventListener("DOMContentLoaded", () => {
    checkHealth();
    fetchDocuments();
    setupEventListeners();
});

// --- API CLIENT METHODS ---

/**
 * Check backend server connectivity and model config health
 */
async function checkHealth() {
    try {
        const res = await fetch(`${API_URL}/api/health`);
        const data = await res.json();
        if (data.status === "healthy") {
            apiStatusDot.className = "pulse-dot"; // emerald green
            apiStatusTxt.innerText = `Connected (${data.provider.llm.toUpperCase()})`;
        } else {
            setApiError("Config incomplete");
        }
    } catch (e) {
        setApiError("Backend Offline");
    }
}

function setApiError(msg) {
    apiStatusDot.className = "pulse-dot error"; // ruby red
    apiStatusTxt.innerText = msg;
}

/**
 * Fetch list of ingested documents from vector database
 */
async function fetchDocuments() {
    try {
        const res = await fetch(`${API_URL}/api/documents`);
        if (!res.ok) throw new Error("Database fetch failed");
        
        state.documents = await res.json();
        renderDocuments();
    } catch (e) {
        console.error(e);
        docList.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-triangle-exclamation" style="color: var(--danger)"></i>
                <p>Failed to load database files. Check server connection.</p>
            </div>
        `;
    }
}

/**
 * Render the document list in the sidebar library
 */
function renderDocuments() {
    docList.innerHTML = "";
    
    if (state.documents.length === 0) {
        docList.innerHTML = `
            <div class="empty-state">
                <i class="fa-solid fa-folder-open"></i>
                <p>No documents indexed yet. Upload one to get started!</p>
            </div>
        `;
        return;
    }

    state.documents.forEach(doc => {
        const li = document.createElement("li");
        li.className = "document-item";
        li.innerHTML = `
            <div class="doc-info">
                <span class="doc-name" title="${doc.source}">${doc.source}</span>
                <div class="doc-meta">
                    <span class="doc-meta-badge">${doc.file_type}</span>
                    <span>${doc.chunks_count} chunks</span>
                </div>
            </div>
            <button class="btn-icon delete-doc-btn" data-filename="${doc.source}" title="Delete document">
                <i class="fa-solid fa-trash-can"></i>
            </button>
        `;

        // Bind delete event handler
        li.querySelector(".delete-doc-btn").addEventListener("click", async (e) => {
            const filename = e.currentTarget.getAttribute("data-filename");
            if (confirm(`Are you sure you want to delete "${filename}" from ChromaDB and disk?`)) {
                await deleteDocument(filename);
            }
        });

        docList.appendChild(li);
    });
}

/**
 * Delete a document from ChromaDB and local directory
 */
async function deleteDocument(filename) {
    try {
        const res = await fetch(`${API_URL}/api/documents/${encodeURIComponent(filename)}`, {
            method: "DELETE"
        });
        const data = await res.json();
        if (res.ok) {
            showIngestStatus(`Deleted ${filename}`, "success");
            await fetchDocuments();
        } else {
            showIngestStatus(`Delete failed: ${data.detail}`, "error");
        }
    } catch (e) {
        showIngestStatus("Delete failed: Connection error", "error");
    }
}

/**
 * Upload and ingest file
 */
async function uploadFile(file) {
    showIngestStatus("Parsing file and generating embeddings...", "progress");
    submitBtn.disabled = true;

    const formData = new FormData();
    formData.append("file", file);

    try {
        const res = await fetch(`${API_URL}/api/ingest`, {
            method: "POST",
            body: formData
        });
        
        const data = await res.json();
        if (res.ok) {
            showIngestStatus(`Success! Ingested ${data.chunks_count} chunks for ${data.file_name}.`, "success");
            clearSelectedFile();
            await fetchDocuments();
        } else {
            showIngestStatus(`Ingestion Failed: ${data.detail}`, "error");
            submitBtn.disabled = false;
        }
    } catch (e) {
        showIngestStatus("Ingestion Failed: Connection error", "error");
        submitBtn.disabled = false;
    }
}

/**
 * Helper to display ingestion status in the sidebar
 */
function showIngestStatus(msg, type) {
    ingestStatusDiv.className = `status-msg status-${type}`;
    ingestStatusDiv.innerText = msg;
    ingestStatusDiv.classList.remove("hidden");
    
    // Auto hide success messages after 5 seconds
    if (type === "success") {
        setTimeout(() => {
            ingestStatusDiv.classList.add("hidden");
        }, 5000);
    }
}

// --- RAG PIPELINE VISUAL ANIMATION ---

/**
 * Reset pipeline UI step colors back to idle state
 */
function resetPipelineVisuals() {
    Object.values(stepElements).forEach(el => {
        el.className = "flow-step";
    });
    pipelineText.innerHTML = pipelineExplanations.idle;
}

/**
 * Runs a simulated sequential lighting workflow on the pipeline header
 * to represent the back-end computation flow visually to the user.
 */
async function animatePipelineTrace() {
    const sleep = (ms) => new Promise(resolve => setTimeout(resolve, ms));
    
    resetPipelineVisuals();
    
    // Step 1: User Query Input
    stepElements.query.classList.add("active-step");
    pipelineText.innerHTML = pipelineExplanations.query;
    await sleep(900);
    
    // Step 2: Embed Query
    stepElements.query.className = "flow-step completed-step";
    stepElements.embed.classList.add("active-step");
    pipelineText.innerHTML = pipelineExplanations.embed;
    await sleep(900);
    
    // Step 3: Vector DB retrieve
    stepElements.embed.className = "flow-step completed-step";
    stepElements.retrieve.classList.add("active-step");
    pipelineText.innerHTML = pipelineExplanations.retrieve;
    await sleep(900);
    
    // Step 4: Prompt Construction
    stepElements.retrieve.className = "flow-step completed-step";
    stepElements.prompt.classList.add("active-step");
    pipelineText.innerHTML = pipelineExplanations.prompt;
    await sleep(900);
    
    // Step 5: LLM Synthesis (Waiting for LLM server)
    stepElements.prompt.className = "flow-step completed-step";
    stepElements.llm.classList.add("active-step");
    pipelineText.innerHTML = pipelineExplanations.llm;
}

/**
 * Completes the pipeline trace highlighting once server response returns
 */
function completePipelineVisuals() {
    Object.values(stepElements).forEach(el => {
        el.className = "flow-step completed-step";
    });
    setTimeout(resetPipelineVisuals, 4000);
}

// --- CHAT INTERACTION & RENDERING ---

/**
 * Handle query request submission
 */
async function handleQuerySubmit(queryText) {
    if (state.isProcessingQuery || !queryText.trim()) return;
    
    state.isProcessingQuery = true;
    toggleChatInputs(true);
    
    // Add user bubble
    appendMessage(queryText, "user");
    
    // Add dummy typing indicator bubble
    const typingBubble = appendTypingIndicator();
    
    // Animate the pipeline dashboard trace
    const animationPromise = animatePipelineTrace();
    
    const apiStartTime = Date.now();
    try {
        const res = await fetch(`${API_URL}/api/query`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ query: queryText })
        });
        
        const data = await res.json();
        
        // Wait for pipeline visual trace animation to complete if it finishes faster than API call
        await animationPromise;
        
        typingBubble.remove();
        
        if (res.ok) {
            completePipelineVisuals();
            appendMessage(data.answer, "bot", data.sources);
        } else {
            resetPipelineVisuals();
            appendMessage(`Error: ${data.detail}`, "system");
        }
    } catch (e) {
        typingBubble.remove();
        resetPipelineVisuals();
        appendMessage("Failed to contact the RAG query API. Ensure FastAPI server is running.", "system");
    } finally {
        state.isProcessingQuery = false;
        toggleChatInputs(false);
    }
}

/**
 * Toggle input states during API queries
 */
function toggleChatInputs(disabled) {
    queryInput.disabled = disabled;
    sendBtn.disabled = disabled;
    if (!disabled) {
        queryInput.focus();
    }
}

/**
 * Appends standard message bubbles to the UI
 */
function appendMessage(text, sender, sources = []) {
    const msgDiv = document.createElement("div");
    msgDiv.className = `message ${sender}-msg`;
    
    let avatarIcon = "fa-robot";
    if (sender === "user") avatarIcon = "fa-user";
    if (sender === "system") avatarIcon = "fa-circle-nodes";
    
    let textHTML = text;
    // Format simple bullet points and code text from raw response string (Gemini markdown format)
    if (sender === "bot") {
        textHTML = formatLLMOutputMarkdown(text);
    } else {
        textHTML = `<p>${escapeHTML(text)}</p>`;
    }

    let citationsHTML = "";
    if (sources && sources.length > 0) {
        const citationId = `citation-${Date.now()}`;
        citationsHTML = `
            <div class="citations-box">
                <button class="citations-toggle" onclick="toggleCitations('${citationId}')">
                    <i class="fa-solid fa-chevron-down"></i> Show Retrieved Chunks (${sources.length})
                </button>
                <div id="${citationId}" class="citations-list hidden">
                    ${sources.map(src => {
                        let matchClass = "high-match";
                        if (src.relevance_score < 0.6) matchClass = "mid-match";
                        return `
                            <div class="citation-card">
                                <div class="citation-card-header">
                                    <span class="citation-source"><i class="fa-solid fa-file-invoice"></i> ${src.source} (Chunk ${src.chunk_index})</span>
                                    <span class="citation-score ${matchClass}">Match: ${(src.relevance_score * 100).toFixed(0)}%</span>
                                </div>
                                <div class="citation-content">${escapeHTML(src.content)}</div>
                            </div>
                        `;
                    }).join("")}
                </div>
            </div>
        `;
    }

    msgDiv.innerHTML = `
        <div class="message-avatar"><i class="fa-solid ${avatarIcon}"></i></div>
        <div class="message-content">
            ${textHTML}
            ${citationsHTML}
        </div>
    `;

    chatMessages.appendChild(msgDiv);
    scrollToBottom();
    return msgDiv;
}

/**
 * Append typing bubbles for asynchronous waiting
 */
function appendTypingIndicator() {
    const msgDiv = document.createElement("div");
    msgDiv.className = "message bot-msg";
    msgDiv.innerHTML = `
        <div class="message-avatar"><i class="fa-solid fa-robot"></i></div>
        <div class="message-content">
            <div class="typing-dots">
                <span></span>
                <span></span>
                <span></span>
            </div>
        </div>
    `;
    chatMessages.appendChild(msgDiv);
    scrollToBottom();
    return msgDiv;
}

// Toggle citations block display
window.toggleCitations = function(id) {
    const container = document.getElementById(id);
    const btn = container.previousElementSibling;
    const isHidden = container.classList.contains("hidden");
    
    if (isHidden) {
        container.classList.remove("hidden");
        btn.classList.add("active");
    } else {
        container.classList.add("hidden");
        btn.classList.remove("active");
    }
};

// Scroll to bottom of chat list
function scrollToBottom() {
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

// Escape simple HTML input tags to prevent XSS
function escapeHTML(str) {
    return str.replace(/[&<>'"]/g, 
        tag => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;' }[tag] || tag)
    );
}

// Quick helper to format response markdown-like text to nice HTML
function formatLLMOutputMarkdown(text) {
    let html = escapeHTML(text);
    
    // Replace double newlines with paragraphs
    html = html.split('\n\n').map(p => {
        if (!p.trim()) return '';
        
        // Handle bullet lists
        if (p.startsWith('- ') || p.startsWith('* ')) {
            const items = p.split(/\n[-*]\s/).map(li => `<li>${li.replace(/^[-*]\s/, '')}</li>`).join('');
            return `<ul>${items}</ul>`;
        }
        
        // Handle bolding
        let formatted = p.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
        // Handle inline code block highlights
        formatted = formatted.replace(/`(.*?)`/g, '<code style="font-family: var(--font-code); background: rgba(255,255,255,0.08); padding: 2px 5px; border-radius: 4px;">$1</code>');
        
        return `<p>${formatted}</p>`;
    }).join('');
    
    return html;
}

// --- EVENT LISTENERS & DROP ZONE HANDLERS ---

function setupEventListeners() {
    // Refresh documents btn
    refreshDocsBtn.addEventListener("click", () => {
        fetchDocuments();
        checkHealth();
    });

    // Upload form and selected file tracking
    fileInput.addEventListener("change", (e) => {
        if (e.target.files.length > 0) {
            handleFileSelection(e.target.files[0]);
        }
    });

    // Drag and drop handlers
    ['dragenter', 'dragover'].forEach(eventName => {
        dropArea.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropArea.classList.add("dragover");
        }, false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropArea.addEventListener(eventName, (e) => {
            e.preventDefault();
            dropArea.classList.remove("dragover");
        }, false);
    });

    dropArea.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFileSelection(files[0]);
        }
    });

    clearFileBtn.addEventListener("click", (e) => {
        e.stopPropagation();
        clearSelectedFile();
    });

    uploadForm.addEventListener("submit", (e) => {
        e.preventDefault();
        if (state.selectedFile) {
            uploadFile(state.selectedFile);
        }
    });

    // Chat form handlers
    chatForm.addEventListener("submit", (e) => {
        e.preventDefault();
        const queryText = queryInput.value.trim();
        if (queryText) {
            queryInput.value = "";
            handleQuerySubmit(queryText);
        }
    });

    // Clear conversation
    clearChatBtn.addEventListener("click", () => {
        // Leave the initial welcome message, remove others
        const messages = Array.from(chatMessages.children);
        messages.forEach((msg, idx) => {
            if (idx > 0) msg.remove();
        });
        resetPipelineVisuals();
    });
}

function handleFileSelection(file) {
    const suffix = file.name.split('.').pop().toLowerCase();
    if (!['txt', 'md', 'pdf'].includes(suffix)) {
        showIngestStatus("Unsupported file type! Please choose a .txt, .md, or .pdf file.", "error");
        clearSelectedFile();
        return;
    }

    state.selectedFile = file;
    selectedFilenameSpan.innerText = file.name;
    
    // Toggle UI displays
    dropArea.classList.add("hidden");
    fileSelectedDiv.classList.remove("hidden");
    submitBtn.disabled = false;
    ingestStatusDiv.classList.add("hidden");
}

function clearSelectedFile() {
    state.selectedFile = null;
    fileInput.value = "";
    
    // Toggle UI displays back
    dropArea.classList.remove("hidden");
    fileSelectedDiv.classList.add("hidden");
    submitBtn.disabled = true;
}
