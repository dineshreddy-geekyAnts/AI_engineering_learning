"""
Document processing and text chunking module.
This module is responsible for loading files (PDF, Markdown, TXT) and splitting them
into semantically logical segments (chunks) that can be embedded and indexed.

Educational Deep Dive:
1. Why do we need Document Chunking?
   - Context Limitations: Large Language Models (LLMs) have maximum context window limits (e.g., 8k tokens, 128k tokens, etc.). Feeding an entire book or a large PDF directly to the prompt is inefficient, expensive, and can cause the model to lose focus ("lost in the middle" phenomenon).
   - Retrieval Precision: By splitting documents into smaller blocks, our vector search retrieves only the specific sections containing relevant answers, keeping the final LLM prompt highly concise and relevant.

2. Selecting Chunk Size and Overlap:
   - Chunk Size (e.g., 600 characters): Controls how much context each block contains. If too small (e.g., 50 chars), the chunk loses its meaning. If too large (e.g., 5000 chars), the specific detail gets diluted.
   - Chunk Overlap (e.g., 120 characters): Serves as a buffer between consecutive chunks. It ensures that sentences or ideas split across boundaries are not cut in half, preserving context across chunks.

3. RecursiveCharacterTextSplitter:
   - Unlike naive character splitters that slice text strictly at N characters, the recursive splitter prioritizes split points in a hierarchical list: paragraphs (`\\n\\n`), lines (`\\n`), spaces (` `), and finally individual characters.
   - This keeps paragraphs, sentences, and words intact as much as possible, preserving natural human language structures.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Handles ingestion of various document formats and splitting them into chunks.
    """

    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 120):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        
        # Initialize the LangChain RecursiveCharacterTextSplitter.
        # This will recursively split the text using delimiters in order: [\n\n, \n, " ", ""]
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            is_separator_regex=False,
        )

    def load_pdf(self, file_path: Path) -> str:
        """
        Extract text from a PDF file using PyPDF.
        """
        logger.info(f"Extracting text from PDF: {file_path}")
        text = []
        try:
            reader = PdfReader(str(file_path))
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                if page_text:
                    # Append text and preserve page numbers in metadata if needed
                    text.append(page_text)
            return "\n\n".join(text)
        except Exception as e:
            logger.error(f"Error reading PDF {file_path}: {e}")
            raise IOError(f"Could not parse PDF file {file_path.name}: {str(e)}")

    def load_txt_or_md(self, file_path: Path) -> str:
        """
        Read text from a plain text or Markdown file.
        """
        logger.info(f"Loading text/markdown file: {file_path}")
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            logger.error(f"Error reading text file {file_path}: {e}")
            raise IOError(f"Could not read text file {file_path.name}: {str(e)}")

    def load_document(self, file_path: str) -> Document:
        """
        Determines file type and loads it into a single LangChain Document object
        containing the raw text content and source metadata.
        """
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"File not found at path: {file_path}")

        suffix = path.suffix.lower()
        if suffix == ".pdf":
            content = self.load_pdf(path)
        elif suffix in [".txt", ".md"]:
            content = self.load_txt_or_md(path)
        else:
            raise ValueError(f"Unsupported file format: {suffix}. Supported formats: .pdf, .txt, .md")

        # Create a single LangChain Document.
        # Metadata dictionary stores the origin file name and source path, 
        # which is crucial for citation generation in the RAG output.
        return Document(
            page_content=content,
            metadata={
                "source": path.name,
                "file_path": str(path.absolute()),
                "file_type": suffix[1:]  # e.g., 'pdf', 'txt', 'md'
            }
        )

    def split_document(self, doc: Document) -> List[Document]:
        """
        Splits a single Document into multiple chunk Documents.
        Copies over parent metadata and appends chunk offsets to each chunk document.
        """
        logger.info(f"Splitting document '{doc.metadata['source']}' into chunks (Size: {self.chunk_size}, Overlap: {self.chunk_overlap})")
        
        # split_documents takes a list of Documents and returns a list of split Documents
        chunks = self.splitter.split_documents([doc])
        
        # Inject positional indices to aid debug and citations
        for idx, chunk in enumerate(chunks):
            chunk.metadata["chunk_index"] = idx
            
        logger.info(f"Created {len(chunks)} chunks from document '{doc.metadata['source']}'")
        return chunks

    def process_file(self, file_path: str) -> List[Document]:
        """
        Convenience pipeline: Load file, parse, and split into chunks.
        """
        raw_doc = self.load_document(file_path)
        return self.split_document(raw_doc)
