"""
FastAPI Backend Application.
This module defines the REST API endpoints to interface with the RAG pipeline.
It handles file uploads, triggers document ingestion, queries the vector store, 
orchestrates the LLM query chain, and serves the web interface.

Endpoints:
- GET /              : Serves the web interface dashboard.
- GET /api/health    : Endpoint to check if API is running and configured correctly.
- GET /api/documents : Retrieves a list of ingested files.
- POST /api/ingest   : Uploads a document (.txt, .md, .pdf), chunks it, and indexes it in ChromaDB.
- POST /api/query    : Submits a query, executes semantic retrieval and LLM generation.
- DELETE /api/documents/{filename} : Deletes the document vectors and raw file source.
"""

import logging
import shutil
from pathlib import Path
from typing import Dict, Any, List
from fastapi import FastAPI, UploadFile, File, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from production_rag_app.src.config import Config, PROJECT_ROOT
from production_rag_app.src.document_processor import DocumentProcessor
from production_rag_app.src.vector_store import VectorStoreManager
from production_rag_app.src.rag_chain import RAGChain

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI App
app = FastAPI(
    title="Production RAG Learning API",
    description="REST API for exploring Retrieval-Augmented Generation using Google Gemini & ChromaDB.",
    version="1.0.0"
)

# Enable CORS (Cross-Origin Resource Sharing)
# Critical for production if the frontend is hosted on a separate client domain (e.g. S3, Vercel)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact domains e.g., ["https://myragapp.com"]
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Instantiate Core RAG Components
try:
    vector_store_manager = VectorStoreManager()
    rag_chain = RAGChain(vector_store_manager=vector_store_manager)
    document_processor = DocumentProcessor(
        chunk_size=Config.CHUNK_SIZE, 
        chunk_overlap=Config.CHUNK_OVERLAP
    )
except Exception as e:
    logger.critical(f"Failed to initialize RAG pipeline components: {e}")
    # We do not crash the server startup, but log it so the health endpoint can reflect the state.
    vector_store_manager = None
    rag_chain = None
    document_processor = None


class QueryRequest(BaseModel):
    """Schema validation for incoming RAG search queries."""
    query: str


@app.get("/api/health")
async def health_check():
    """
    API Health Endpoint.
    Ensures that the API is active and the required LLM environment keys are configured.
    """
    try:
        Config.validate()
        pipeline_status = "active" if (rag_chain is not None) else "uninitialized"
        return {
            "status": "healthy",
            "provider": {
                "embeddings": Config.EMBEDDING_PROVIDER,
                "llm": Config.LLM_PROVIDER
            },
            "pipeline": pipeline_status
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Service Unhealthy: Config validation failed. {str(e)}"
        )


@app.get("/api/documents", response_model=List[Dict[str, Any]])
async def get_documents():
    """Retrieves a list of files currently ingested in the Vector Database."""
    if not vector_store_manager:
        raise HTTPException(
            status_code=503, 
            detail="Vector database is uninitialized. Check server logs."
        )
    return vector_store_manager.get_ingested_files()


@app.post("/api/ingest")
async def ingest_document(file: UploadFile = File(...)):
    """
    Uploads a document file (.pdf, .txt, .md), chunks the contents, 
    and inserts the embedding vectors into ChromaDB.
    """
    if not vector_store_manager or not document_processor:
        raise HTTPException(status_code=503, detail="RAG system is uninitialized.")

    # Validate file type
    suffix = Path(file.filename).suffix.lower()
    if suffix not in [".pdf", ".txt", ".md"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{suffix}'. We support .pdf, .txt, and .md files."
        )

    # Define target path in the local data directory
    local_file_path = Path(Config.DATA_DIR) / file.filename
    logger.info(f"Saving uploaded file to local storage: {local_file_path}")

    # Write file to disk
    try:
        with local_file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        logger.error(f"Failed to write uploaded file to disk: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file to local directory: {str(e)}"
        )

    # Ingest and Index
    try:
        # Load and split using DocumentProcessor
        chunks = document_processor.process_file(str(local_file_path))
        
        # Add chunks to Vector Database
        chunks_added = vector_store_manager.add_documents(chunks)
        
        return {
            "status": "success",
            "message": f"Successfully ingested '{file.filename}'",
            "file_name": file.filename,
            "chunks_count": chunks_added
        }
    except Exception as e:
        # Clean up file from local storage if ingestion failed
        if local_file_path.exists():
            local_file_path.unlink()
        logger.error(f"Ingestion failed for file {file.filename}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process and index document: {str(e)}"
        )


@app.post("/api/query")
async def query_rag(request: QueryRequest):
    """
    Queries the RAG pipeline.
    Performs vector search, formats the retrieved context,
    invokes the LLM generator, and returns the response.
    """
    if not rag_chain:
        raise HTTPException(status_code=503, detail="RAG chain is uninitialized.")

    if not request.query.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Search query cannot be empty."
        )

    try:
        result = rag_chain.answer_query(request.query)
        return result
    except Exception as e:
        logger.error(f"RAG query generation failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during search: {str(e)}"
        )


@app.delete("/api/documents/{filename}")
async def delete_document(filename: str):
    """
    Removes document vectors from ChromaDB and deletes the raw source file
    from local data storage.
    """
    if not vector_store_manager:
        raise HTTPException(status_code=503, detail="RAG system is uninitialized.")

    try:
        # Delete from DB
        deleted_from_db = vector_store_manager.delete_file_chunks(filename)
        
        # Delete raw file if exists
        local_file = Path(Config.DATA_DIR) / filename
        deleted_from_disk = False
        if local_file.exists():
            local_file.unlink()
            deleted_from_disk = True

        if not deleted_from_db and not deleted_from_disk:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Document '{filename}' not found in database or local storage."
            )

        return {
            "status": "success",
            "message": f"Successfully deleted document '{filename}' from database and disk.",
            "database_cleanup": deleted_from_db,
            "disk_cleanup": deleted_from_disk
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete document {filename}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete document: {str(e)}"
        )


# Serve Static Frontend Files
frontend_dir = PROJECT_ROOT / "src" / "frontend"
if frontend_dir.exists():
    app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    # Serve the main index.html at root "/"
    @app.get("/")
    async def get_frontend():
        index_path = frontend_dir / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path))
        return {"message": "Frontend index.html not found. Backend API is running."}
else:
    @app.get("/")
    async def get_root():
        return {"message": "Backend API is active. Frontend folder is missing."}
