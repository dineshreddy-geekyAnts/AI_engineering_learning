"""
Embedding wrapper module.
This module instantiates the appropriate embedding model (Google GenAI or OpenAI)
based on configuration settings.

Educational Deep Dive:
1. What are Vector Embeddings?
   - Text representation in numbers: Machine Learning models cannot read text directly. Embedding models translate words, sentences, or paragraphs into dense arrays of numbers (e.g., 768 dimensions for Google's 'text-embedding-004' or 1536 for OpenAI).
   - Capture Semantic Meaning: Unlike traditional keyword matching (TF-IDF, BM25) which looks for exact string overlaps, embeddings capture the underlying conceptual meaning. For example, the vectors for "dog" and "puppy" will be extremely close in the vector space, even though the words share no common letters.
   
2. How Embedding Search Works:
   - Step 1 (Ingest): Every document chunk is passed to the embedding model to generate a vector. These vectors are indexed in our database.
   - Step 2 (Query): The user's search query is converted into a vector using the EXACT SAME embedding model.
   - Step 3 (Retrieve): We compute mathematical distance/similarity (like cosine similarity) between the query vector and all document vectors in our database, retrieving the closest ones.
"""

import logging
from langchain_core.embeddings import Embeddings
from production_rag_app.src.config import Config

logger = logging.getLogger(__name__)


def get_embedding_model() -> Embeddings:
    """
    Factory function to return the configured Embeddings provider.
    Currently supports Google GenAI (Gemini) and OpenAI.
    """
    provider = Config.EMBEDDING_PROVIDER
    
    # Ensure config has valid keys loaded
    Config.validate()

    if provider == "google":
        logger.info(f"Initializing Google GenAI Embeddings using model: {Config.GOOGLE_EMBEDDING_MODEL}")
        try:
            from langchain_google_genai import GoogleGenerativeAIEmbeddings
            
            # GoogleGenerativeAIEmbeddings wraps the Google Gemini embedding APIs
            return GoogleGenerativeAIEmbeddings(
                model=Config.GOOGLE_EMBEDDING_MODEL,
                google_api_key=Config.GOOGLE_API_KEY
            )
        except ImportError:
            logger.error("langchain-google-genai package is missing. Please check requirements.")
            raise
            
    elif provider == "openai":
        logger.info(f"Initializing OpenAI Embeddings using model: {Config.OPENAI_EMBEDDING_MODEL}")
        try:
            from langchain_openai import OpenAIEmbeddings
            
            return OpenAIEmbeddings(
                model=Config.OPENAI_EMBEDDING_MODEL,
                api_key=Config.OPENAI_API_KEY
            )
        except ImportError:
            logger.error("langchain-openai package is missing. Please check requirements.")
            raise
            
    else:
        raise ValueError(
            f"Unsupported embedding provider: {provider}. Choose 'google' or 'openai'."
        )
