"""
Unit Tests for the RAG Application.
This file implements automated test cases to verify document loading,
text splitting (chunk size and overlap calculations), and configuration validation.

Usage:
  python -m unittest production_rag_app/tests/test_rag.py
"""

import os
import unittest
from pathlib import Path
from langchain_core.documents import Document

from production_rag_app.src.config import Config
from production_rag_app.src.document_processor import DocumentProcessor


class TestRAGPipeline(unittest.TestCase):
    """
    Test suite for RAG Pipeline components.
    """

    def setUp(self):
        # Create a temporary file path for testing text loading
        self.test_dir = Path(__file__).resolve().parent
        self.test_file_path = self.test_dir / "test_sample.txt"
        
        # Test content - exactly 1000 characters to make chunk size predictions predictable
        self.sample_content = (
            "Introduction to AI Engineering and Retrieval-Augmented Generation.\n"
            "Retrieval-Augmented Generation (RAG) is a powerful pattern designed to optimize LLM outputs.\n"
            "It works by pulling relevant paragraphs from external files and merging them into the prompt context.\n"
            "This gives the model temporary access to factual details, countering model hallucination.\n"
            "In this RAG application, we split documents using recursive splitters.\n"
            "Chunk size controls the number of characters per fragment, while overlap preserves continuity.\n"
            "For example, if chunk size is 300 and overlap is 50, consecutive fragments share 50 characters.\n"
            "This ensures sentences cut at boundary blocks are kept readable in adjacent fragments.\n"
            "This is a sample sentence designed to populate our text file to a reasonable length for parsing.\n"
            "Finally, chunks are embedded. An embedding is a dense mathematical vector representing text meanings.\n"
            "ChromaDB indexes these vectors for quick cosine similarity querying at search time.\n"
        )
        
        # Write dummy file
        with open(self.test_file_path, "w", encoding="utf-8") as f:
            f.write(self.sample_content)

    def tearDown(self):
        # Clean up temporary test files
        if self.test_file_path.exists():
            self.test_file_path.unlink()

    def test_config_defaults(self):
        """Verify configuration attributes are loaded with appropriate data types."""
        self.assertIsInstance(Config.CHUNK_SIZE, int)
        self.assertIsInstance(Config.CHUNK_OVERLAP, int)
        self.assertGreater(Config.CHUNK_SIZE, Config.CHUNK_OVERLAP)
        self.assertIsInstance(Config.RETRIEVAL_K, int)
        self.assertIsInstance(Config.SIMILARITY_THRESHOLD, float)

    def test_document_processor_loading(self):
        """Verify the DocumentProcessor correctly loads files and creates metadata."""
        processor = DocumentProcessor(chunk_size=300, chunk_overlap=50)
        doc = processor.load_document(str(self.test_file_path))
        
        self.assertIsInstance(doc, Document)
        self.assertEqual(doc.metadata["source"], "test_sample.txt")
        self.assertEqual(doc.metadata["file_type"], "txt")
        self.assertIn("Retrieval-Augmented Generation", doc.page_content)

    def test_document_splitting_boundaries(self):
        """Verify the splitter segments content and attaches positional chunk indices."""
        # Using small chunk sizes to force multiple chunks
        chunk_size = 200
        overlap = 40
        processor = DocumentProcessor(chunk_size=chunk_size, chunk_overlap=overlap)
        
        doc = processor.load_document(str(self.test_file_path))
        chunks = processor.split_document(doc)
        
        self.assertGreater(len(chunks), 1)
        for idx, chunk in enumerate(chunks):
            self.assertIsInstance(chunk, Document)
            # Verify parent metadata is retained
            self.assertEqual(chunk.metadata["source"], "test_sample.txt")
            # Verify position index is injected correctly
            self.assertEqual(chunk.metadata["chunk_index"], idx)
            # Verify chunk size constraint
            self.assertLessEqual(len(chunk.page_content), chunk_size + 50)  # Splitting margin

    def test_invalid_file_handling(self):
        """Ensure loading unsupported files raises correct exceptions."""
        processor = DocumentProcessor()
        with self.assertRaises(FileNotFoundError):
            processor.load_document("non_existent_file.pdf")
            
        # Write unsupported suffix file
        bad_file = self.test_dir / "bad.csv"
        bad_file.touch()
        try:
            with self.assertRaises(ValueError):
                processor.load_document(str(bad_file))
        finally:
            if bad_file.exists():
                bad_file.unlink()


if __name__ == "__main__":
    unittest.main()
