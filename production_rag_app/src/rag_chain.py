"""
RAG Chain Orchestrator Module.
This module links the retriever (ChromaDB) and the generator (Gemini/OpenAI LLM)
to form the complete Retrieval-Augmented Generation pipeline.

Educational Deep Dive:
1. Prevent Hallucination (Factual Grounding):
   - Out-of-the-box LLMs are trained to be helpful, creative, and conversational. This makes them prone to "hallucinating" (inventing convincing but completely fictional facts) when asked about documents they haven't read.
   - In RAG, we solve this by wrapping the user's query in a strict system prompt. We insert the retrieved text chunks as "the only source of truth" and instruct the model: "Answer the question using ONLY the context provided. If the answer cannot be found in the context, state that you do not know."
   
2. Setting Temperature to 0.0:
   - A higher temperature (e.g., 0.7 or 1.0) increases creativity and variability in LLM outputs.
   - In production RAG, we want factual accuracy and deterministic outputs. Setting `temperature=0` forces the LLM to pick the highest probability words, minimizing the risk of extrapolation.
   
3. Structured Output with Citations:
   - For a production application, it is not enough to just give an answer. Users need to verify *why* the LLM thinks that. Returning the specific source documents, chunk indices, and relevance scores allows the UI to render citations (like academic paper links or footnotes).
"""

import logging
from typing import List, Dict, Any, Tuple
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.documents import Document

from production_rag_app.src.config import Config
from production_rag_app.src.vector_store import VectorStoreManager

logger = logging.getLogger(__name__)


def get_llm():
    """
    Factory function to initialize the LLM.
    Defaults to ChatGoogleGenAI (Gemini) or falls back to ChatOpenAI.
    """
    provider = Config.LLM_PROVIDER
    Config.validate()

    if provider == "google":
        logger.info(f"Initializing Google Gemini Chat LLM: {Config.GOOGLE_LLM_MODEL}")
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            
            # Setting temperature to 0.0 is critical for factuality in RAG
            return ChatGoogleGenerativeAI(
                model=Config.GOOGLE_LLM_MODEL,
                google_api_key=Config.GOOGLE_API_KEY,
                temperature=0.0,
            )
        except ImportError:
            logger.error("langchain-google-genai package is missing.")
            raise

    elif provider == "openai":
        logger.info(f"Initializing OpenAI Chat LLM: {Config.OPENAI_LLM_MODEL}")
        try:
            from langchain_openai import ChatOpenAI
            
            return ChatOpenAI(
                model=Config.OPENAI_LLM_MODEL,
                api_key=Config.OPENAI_API_KEY,
                temperature=0.0,
            )
        except ImportError:
            logger.error("langchain-openai package is missing.")
            raise
    else:
        raise ValueError(f"Unsupported LLM provider: {provider}")


class RAGChain:
    """
    Orchestrates the entire RAG conversation flow:
    Query -> Retrieve Context Chunks -> Construct Prompt -> Generate Answer -> Format Sources.
    """

    def __init__(self, vector_store_manager: VectorStoreManager = None):
        # Use existing manager or initialize a new one
        self.vector_store = vector_store_manager or VectorStoreManager()
        self.llm = get_llm()

    def _format_context(self, retrieved_chunks: List[Tuple[Document, float]]) -> str:
        """
        Combines retrieved chunks into a single formatted string block,
        explicitly labeling each chunk with its source and index so the LLM
        can cite its references.
        """
        if not retrieved_chunks:
            return "No relevant documentation found."

        context_blocks = []
        for doc, score in retrieved_chunks:
            source = doc.metadata.get("source", "unknown")
            chunk_idx = doc.metadata.get("chunk_index", "N/A")
            
            block = (
                f"--- START SOURCE: {source} (Chunk {chunk_idx}) [Relevance: {score:.2f}] ---\n"
                f"{doc.page_content}\n"
                f"--- END SOURCE ---\n"
            )
            context_blocks.append(block)

        return "\n".join(context_blocks)

    def answer_query(self, query: str) -> Dict[str, Any]:
        """
        Processes a search query through the complete retrieval and synthesis pipeline.
        Returns a dictionary containing the answer and fully tracked source metadata.
        """
        # Step 1: Retrieve matching documents from the vector database
        retrieved_results = self.vector_store.retrieve_relevant_chunks(query)
        
        # Step 2: Format the text content of the retrieved chunks
        formatted_context = self._format_context(retrieved_results)
        
        # Step 3: Define the system instructions for the LLM
        system_instruction = (
            "You are a helpful, professional AI assistant equipped with document retrieval capability.\n"
            "You must answer the user's question using ONLY the provided document context below.\n\n"
            "=== PROVIDED DOCUMENT CONTEXT ===\n"
            f"{formatted_context}\n"
            "==================================\n\n"
            "Strict Guidelines:\n"
            "1. Answer the question truthfully and factually based ONLY on the context blocks above.\n"
            "2. Cite your sources in your answer when referencing specific facts (e.g. 'According to [document_name]...').\n"
            "3. If the context does not contain the answer or if the context is empty, respond EXACTLY with:\n"
            "   'I'm sorry, but the provided documentation does not contain information to answer that question.'\n"
            "4. Do NOT attempt to answer using pre-trained external knowledge if it conflicts with or is outside the context."
        )

        # Step 4: Assemble LangChain messages
        messages = [
            SystemMessage(content=system_instruction),
            HumanMessage(content=query)
        ]

        logger.info("Invoking LLM for synthesis...")
        
        # Step 5: Send the prompt to the Chat LLM and receive the response
        try:
            response = self.llm.invoke(messages)
            answer_text = response.content
        except Exception as e:
            logger.error(f"Error invoking LLM: {e}")
            answer_text = f"Error generating answer: {str(e)}"

        # Step 6: Package the results with sources for UI render
        sources_summary = []
        for doc, score in retrieved_results:
            sources_summary.append({
                "source": doc.metadata.get("source"),
                "chunk_index": doc.metadata.get("chunk_index"),
                "relevance_score": float(score),
                "content": doc.page_content
            })

        return {
            "query": query,
            "answer": answer_text,
            "sources": sources_summary
        }
