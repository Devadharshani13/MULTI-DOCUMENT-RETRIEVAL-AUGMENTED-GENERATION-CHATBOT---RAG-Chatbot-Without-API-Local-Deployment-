"""
core/chunker.py — OOP Text Chunker wrapping RecursiveCharacterTextSplitter.
"""

from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter


class TextChunker:
    """Handles splitting of document texts into cohesive, overlapping chunks."""

    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""],
        )

    def chunk_pages(self, pages: List[Dict[str, Any]], filename: str, file_hash: str) -> List[Dict[str, Any]]:
        """Split a list of page dicts into overlapping chunks."""
        chunks = []
        chunk_id_counter = 0

        for page in pages:
            page_content = page["page_content"]
            page_metadata = page["metadata"]

            splits = self.splitter.split_text(page_content)

            for split_text in splits:
                split_text = split_text.strip()
                if not split_text:
                    continue

                chunk_metadata = {
                    **page_metadata,
                    "filename": filename,
                    "file_hash": file_hash,
                    "chunk_id": f"{file_hash}_{chunk_id_counter}",
                }
                chunks.append({
                    "page_content": split_text,
                    "metadata": chunk_metadata,
                })
                chunk_id_counter += 1

        return chunks
