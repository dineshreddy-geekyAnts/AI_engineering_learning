"""
Vector Store Management Module.
This module interfaces with ChromaDB (a fast, lightweight, open-source vector database)
to store and retrieve embedded document chunks.

Educational Deep Dive:
1. What is a Vector Database?
   - Relational databases (like PostgreSQL or MySQL) are built to index and query structured rows/columns using exact keyword matching or indexes.
   - Vector databases (like ChromaDB, Pinecone, or FAISS) are optimized specifically for high-dimensional vector search. They index floating-point arrays using algorithms like HNSW (Hierarchical Navigable Small World) to perform Approximate Nearest Neighbor (ANN) searches in milliseconds.

2. Vector Similarity Metrics:
   - Cosine Similarity: Measures the angle between two vectors. If the vectors point in the exact same direction, cosine similarity is 1.0 (highly similar), regardless of how long the texts are. This is the industry standard for text RAG.
   - L2 (Euclidean) Distance: Measures the straight-line distance between two vector coordinates. Lower means closer.
   - Dot Product: Measures both direction and magnitude. If vectors are normalized (magnitude of 1), Dot Product is mathematically equivalent to Cosine Similarity.

3. Production Best Practice: Deduplication & Management
   - In production, users will upload updated versions of files. Simply appending chunks would create duplicates and pollute search results.
   - This implementation checks existing database metadata and removes any older chunks belonging to the same file before indexing new ones.
"""

import logging
from pathlib import Path
from typing import List, Tuple, Dict, Any, Set
from langchain_core.documents import Document
from langchain_chroma import Chroma

from production_rag_app.src.config import Config
from production_rag_app.src.embeddings import get_embedding_model

logger = logging.getLogger(__name__)


class VectorStoreManager:
    """
    Manages vector store lifecycle operations (indexing, querying, deletion, and listing files).
    """

    def __init__(self):
        # Retrieve the embedding model we configured (Gemini/OpenAI)
        self.embeddings = get_embedding_model()
        self.persist_directory = Config.VECTOR_DB_DIR
        
        logger.info(f"Initializing ChromaDB vector store persistent at: {self.persist_directory}")
        
        # Load or initialize persistent ChromaDB index
        # We specify the persist_directory and pass the embedding function
        # Chroma will handle generating embeddings automatically when documents are added
        self.db = Chroma(
            collection_name="rag_collection",
            embedding_function=self.embeddings,
            persist_directory=self.persist_directory,
        )

    def get_ingested_files(self) -> List[Dict[str, Any]]:
        """
        Queries Chroma metadata to return a list of unique file names and chunk counts
        currently stored in the database.
        """
        # Fetch raw data from ChromaDB
        data = self.db.get()
        if not data or not data.get("metadatas"):
            return []

        # Aggregate unique file info
        files_map: Dict[str, Dict[str, Any]] = {}
        for metadata in data["metadatas"]:
            if not metadata or "source" not in metadata:
                continue
            
            source = metadata["source"]
            file_type = metadata.get("file_type", "unknown")
            file_path = metadata.get("file_path", "")
            
            if source not in files_map:
                files_map[source] = {
                    "source": source,
                    "file_type": file_type,
                    "file_path": file_path,
                    "chunks_count": 0
                }
            files_map[source]["chunks_count"] += 1

        return list(files_map.values())

    def delete_file_chunks(self, source_filename: str) -> bool:
        """
        Deletes all chunks corresponding to a specific source filename.
        Enables document cleanup and replacement.
        """
        logger.info(f"Checking for existing chunks of file: {source_filename}")
        
        # Query matching IDs
        data = self.db.get(where={"source": source_filename})
        if data and data.get("ids"):
            ids_to_delete = data["ids"]
            logger.info(f"Deleting {len(ids_to_delete)} existing chunks for file: {source_filename}")
            self.db.delete(ids_to_delete)
            return True
        
        return False

    def add_documents(self, documents: List[Document]) -> int:
        """
        Adds split documents to the vector store.
        Automatically deduplicates: deletes prior versions of the file if present.
        """
        if not documents:
            return 0

        # Extract unique sources in this batch
        sources: Set[str] = {doc.metadata["source"] for doc in documents}
        
        # Perform deduplication for each source file
        for source in sources:
            self.delete_file_chunks(source)

        logger.info(f"Adding {len(documents)} document chunks to the vector database.")
        
        # Add documents to database. Chroma calls the embedding model internally in batches.
        self.db.add_documents(documents)
        return len(documents)

    def retrieve_relevant_chunks(
        self, 
        query: str, 
        k: int = None, 
        threshold: float = None
    ) -> List[Tuple[Document, float]]:
        """
        Retrieves the top-k document chunks closest to the query.
        Filters out matches with relevance scores below the threshold.
        
        Relevance Score Interpretation (LangChain Chroma):
        In modern LangChain, relevance score is normalized between 0.0 (completely dissimilar)
        and 1.0 (identical/highest similarity).
        """
        k = k or Config.RETRIEVAL_K
        threshold = threshold if threshold is not None else Config.SIMILARITY_THRESHOLD

        logger.info(f"Retrieving top {k} chunks for query: '{query}' with relevance threshold >= {threshold}")
        
        # similarity_search_with_relevance_scores returns List[Tuple[Document, float]]
        # where score is normalized similarity.
        results = self.db.similarity_search_with_relevance_scores(query, k=k)
        
        filtered_results = []
        for doc, score in results:
            # Log individual scores for transparency & inspection
            logger.info(f"Retrieved chunk from '{doc.metadata['source']}' [Score: {score:.4f}]")
            if score >= threshold:
                filtered_results.append((doc, score))
            else:
                logger.info(f"Filtered out chunk from '{doc.metadata['source']}' due to low score {score:.4f} < {threshold}")
                
        return filtered_results
