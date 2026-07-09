"""
Configuration settings for the Production RAG Application.
This module defines all configuration variables required by the RAG pipeline.
It handles environment variable loading and sets default parameters for text chunking,
embedding generation, vector database storage, and LLM orchestration.

Production Best Practice:
Using environment variables for secrets (like API keys) and keeping pipeline hyperparameters
(like chunk sizes and similarity thresholds) configurable allows the application to be deployed
across staging/production environments without code changes.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from a .env file if present
load_dotenv()

# Fallback: check if the user's curriculum workspace .env exists and load it
curriculum_env = Path(__file__).resolve().parent.parent.parent / "notebooks" / "LangChain" / ".env"
if curriculum_env.exists():
    load_dotenv(dotenv_path=curriculum_env)

# Define project base directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DB_DIR = PROJECT_ROOT / "chroma_db"

# Ensure crucial directories exist
DEFAULT_DATA_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_DB_DIR.mkdir(parents=True, exist_ok=True)


class Config:
    """
    RAG Pipeline Configuration.
    Reads values from the environment or uses sensible defaults for local development.
    """

    # --- API Keys ---
    # Retrieve the Google API Key (used for Gemini models)
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")
    # Retrieve the OpenAI API Key (optional fallback)
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

    # --- Pipeline Providers ---
    # We support 'google' and 'openai'.
    # Defaulting to Google Gemini as the workspace environment has it pre-configured.
    EMBEDDING_PROVIDER = os.getenv("EMBEDDING_PROVIDER", "google").lower()
    LLM_PROVIDER = os.getenv("LLM_PROVIDER", "google").lower()

    # --- Model Settings ---
    # Google GenAI Models
    # 'gemini-2.5-flash' is fast, low latency, and highly capable, making it ideal for standard RAG synthesis.
    # 'gemini-embedding-2' is the embedding model with 768 dimensions.
    GOOGLE_LLM_MODEL = os.getenv("GOOGLE_LLM_MODEL", "models/gemini-2.5-flash")
    GOOGLE_EMBEDDING_MODEL = os.getenv("GOOGLE_EMBEDDING_MODEL", "models/gemini-embedding-2")

    # OpenAI Models (Fallback)
    OPENAI_LLM_MODEL = os.getenv("OPENAI_LLM_MODEL", "gpt-4o-mini")
    OPENAI_EMBEDDING_MODEL = os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small")

    # --- Chunking Hyperparameters ---
    # Chunk Size: The max number of characters in each text chunk.
    # Too small: Loss of semantic context (sentences cut off).
    # Too large: Diluted search queries and higher token costs.
    CHUNK_SIZE = int(os.getenv("RAG_CHUNK_SIZE", "600"))

    # Chunk Overlap: The number of characters shared between adjacent chunks.
    # Crucial for maintaining narrative/context continuity across split boundaries.
    # Typically 10% to 20% of the chunk size.
    CHUNK_OVERLAP = int(os.getenv("RAG_CHUNK_OVERLAP", "120"))

    # --- Vector DB & Ingestion Storage ---
    VECTOR_DB_DIR = os.getenv("VECTOR_DB_DIR", str(DEFAULT_DB_DIR))
    DATA_DIR = os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR))

    # --- Retrieval Settings ---
    # Top K: The number of most relevant chunks to retrieve for LLM synthesis.
    RETRIEVAL_K = int(os.getenv("RETRIEVAL_K", "4"))
    
    # Similarity Score Threshold: Filter out search results below this confidence level.
    # Helps prevent the LLM from synthesizing answers based on irrelevant information.
    # Range is 0.0 to 1.0 (higher means closer semantic matching).
    SIMILARITY_THRESHOLD = float(os.getenv("SIMILARITY_THRESHOLD", "0.4"))

    @classmethod
    def validate(cls):
        """
        Validate that necessary credentials are present based on the selected provider.
        """
        if cls.EMBEDDING_PROVIDER == "google" or cls.LLM_PROVIDER == "google":
            if not cls.GOOGLE_API_KEY:
                raise ValueError(
                    "GOOGLE_API_KEY is not set. Please provide it in your environment or .env file "
                    "to use Google Gemini models."
                )
        if cls.EMBEDDING_PROVIDER == "openai" or cls.LLM_PROVIDER == "openai":
            if not cls.OPENAI_API_KEY:
                raise ValueError(
                    "OPENAI_API_KEY is not set. Please provide it in your environment or .env file "
                    "to use OpenAI models."
                )
