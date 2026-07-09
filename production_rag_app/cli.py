#!/usr/bin/env python3
"""
RAG Command Line Interface (CLI) Tool.
Allows developers and students to ingest files, query the RAG system,
and inspect vector DB status directly from the command line.

Usage:
  python cli.py list
  python cli.py ingest <path_to_file>
  python cli.py query "Your question here"
"""

import sys
import os
import argparse
from pathlib import Path

# Add project root to path to allow direct runner execution
sys.path.append(str(Path(__file__).resolve().parent.parent))

from production_rag_app.src.config import Config
from production_rag_app.src.document_processor import DocumentProcessor
from production_rag_app.src.vector_store import VectorStoreManager
from production_rag_app.src.rag_chain import RAGChain


def init_rag():
    """Helper to initialize and validate the RAG subcomponents."""
    try:
        Config.validate()
        vector_store = VectorStoreManager()
        processor = DocumentProcessor(chunk_size=Config.CHUNK_SIZE, chunk_overlap=Config.CHUNK_OVERLAP)
        chain = RAGChain(vector_store_manager=vector_store)
        return processor, vector_store, chain
    except Exception as e:
        print(f"\033[91mInitialization Error: {e}\033[0m")
        print("\033[93mPlease verify that GOOGLE_API_KEY is configured in your environment or a .env file.\033[0m")
        sys.exit(1)


def handle_list(args):
    """Lists all documents currently indexed in ChromaDB."""
    _, store, _ = init_rag()
    files = store.get_ingested_files()
    
    print("\n\033[1m=== INDEXED DOCUMENTS IN CHROMADB ===\033[0m")
    if not files:
        print("No documents found in ChromaDB vector store.")
        print("Use 'python cli.py ingest <file_path>' to add some documents.\n")
        return
        
    for f in files:
        print(f"- \033[94m{f['source']}\033[0m ({f['file_type'].upper()}) - {f['chunks_count']} chunks")
    print("")


def handle_ingest(args):
    """Processes and indexes a file."""
    file_path = args.file_path
    if not os.path.exists(file_path):
        print(f"\033[91mError: File not found at path: {file_path}\033[0m")
        sys.exit(1)
        
    processor, store, _ = init_rag()
    
    print(f"\n\033[93m[1/2] Processing and chunking '{os.path.basename(file_path)}'...\033[0m")
    try:
        chunks = processor.process_file(file_path)
        print(f"-> Successfully created {len(chunks)} text chunks.")
        
        print(f"\033[93m[2/2] Generating embeddings and saving to ChromaDB...\033[0m")
        added = store.add_documents(chunks)
        print(f"\033[92mSuccess! Ingested {added} chunks into vector store database.\033[0m\n")
    except Exception as e:
        print(f"\033[91mIngestion Failed: {e}\033[0m\n")
        sys.exit(1)


def handle_query(args):
    """Queries the RAG chain and outputs the response & retrieved sources."""
    query_str = args.question
    if not query_str.strip():
        print("\033[91mError: Question cannot be empty.\033[0m")
        sys.exit(1)
        
    _, _, chain = init_rag()
    
    print(f"\n\033[94mQuery:\033[0m {query_str}")
    print("\033[93mRetrieving context and generating response...\033[0m")
    
    try:
        result = chain.answer_query(query_str)
        
        print("\n\033[92m\033[1m=== LLM ANSWER ===\033[0m")
        print(result["answer"])
        print("\033[92m==================\033[0m\n")
        
        print("\033[1m=== RETRIEVED SOURCE CHUNKS (Citations) ===\033[0m")
        if not result["sources"]:
            print("No matching context chunks were retrieved (below similarity threshold).")
        else:
            for idx, source in enumerate(result["sources"]):
                print(f"\n\033[95m[{idx + 1}] Source: {source['source']} (Chunk {source['chunk_index']}) [Relevance: {source['relevance_score']:.2f}]\033[0m")
                # Print first 200 chars of chunk content
                snippet = source["content"].replace("\n", " ").strip()
                if len(snippet) > 220:
                    snippet = snippet[:220] + "..."
                print(f"    \"{snippet}\"")
        print("")
        
    except Exception as e:
        print(f"\033[91mQuery Failed: {e}\033[0m\n")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="Production RAG Application Command Line Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    subparsers = parser.add_subparsers(title="Commands", dest="command", required=True)
    
    # List command
    subparsers.add_parser("list", help="List all documents ingested in the vector store")
    
    # Ingest command
    ingest_parser = subparsers.add_parser("ingest", help="Ingest a text, md, or pdf document")
    ingest_parser.add_argument("file_path", type=str, help="Path to the document file on disk")
    
    # Query command
    query_parser = subparsers.add_parser("query", help="Query the RAG system")
    query_parser.add_argument("question", type=str, help="The question/query to ask")
    
    args = parser.parse_args()
    
    if args.command == "list":
        handle_list(args)
    elif args.command == "ingest":
        handle_ingest(args)
    elif args.command == "query":
        handle_query(args)


if __name__ == "__main__":
    main()
