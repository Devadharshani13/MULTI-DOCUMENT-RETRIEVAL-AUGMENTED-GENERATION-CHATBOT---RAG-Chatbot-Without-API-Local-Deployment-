"""
core/pipelines.py — Ingestion and RAG execution pipelines (OOP version).
"""

import os
import shutil
import pathlib
from datetime import datetime
from typing import Tuple, List, Dict, Any, Optional
from openai import OpenAI

from core.loaders import LoaderFactory
from core.chunker import TextChunker
from core.embeddings import EmbeddingEngine
from core.vector_store import VectorStoreManager
from core.registry import DocumentRegistry


class IngestionPipeline:
    """Coordinates loading, chunking, embedding, database storage, and registry booking for new files."""

    def __init__(
        self,
        registry: DocumentRegistry,
        chunker: TextChunker,
        embeddings: EmbeddingEngine,
        vector_store: VectorStoreManager,
        documents_dir: str,
    ):
        self.registry = registry
        self.chunker = chunker
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.documents_dir = documents_dir
        os.makedirs(self.documents_dir, exist_ok=True)

    def ingest_file(
        self,
        filepath: str,
        original_filename: Optional[str] = None,
        force_reindex: bool = False,
    ) -> Tuple[bool, str, int]:
        """
        Ingest a file into the vector database and registry.
        
        Args:
            filepath: Absolute path to the file.
            original_filename: User-provided name for display (defaults to base name of filepath).
            force_reindex: If True, deletes and re-embeds the document if it already exists.
            
        Returns:
            (success: bool, user_message: str, chunks_added: int)
        """
        if original_filename is None:
            original_filename = os.path.basename(filepath)

        # 1. Compute SHA256
        try:
            file_hash = self.registry.compute_file_hash(filepath)
        except Exception as e:
            return False, f"❌ Failed to compute file hash: {e}", 0

        # 2. Check for duplicates
        already_registered = self.registry.is_document_registered(file_hash)
        already_vectorized = self.vector_store.hash_exists(file_hash)

        if already_registered and already_vectorized and not force_reindex:
            return False, f"⚠️ Skipped: '{original_filename}' already exists (duplicate).", 0

        # 3. Copy file to documents directory (permanent storage)
        dest_path = os.path.join(self.documents_dir, original_filename)
        
        # Handle filename conflicts by appending hash prefix
        if os.path.exists(dest_path) and self.registry.compute_file_hash(dest_path) != file_hash:
            name, ext = os.path.splitext(original_filename)
            dest_path = os.path.join(self.documents_dir, f"{name}_{file_hash[:8]}{ext}")

        if not os.path.exists(dest_path) or self.registry.compute_file_hash(dest_path) != file_hash:
            shutil.copy2(filepath, dest_path)

        # 4. If re-indexing, remove old vectors and unregister first
        if force_reindex and (already_registered or already_vectorized):
            self.vector_store.delete_by_file_hash(file_hash)
            self.registry.unregister_document(file_hash)

        # 5. Load document via LoaderFactory
        try:
            loader = LoaderFactory.get_loader(dest_path)
            pages = loader.load(dest_path)
        except Exception as e:
            return False, f"❌ Failed to load '{original_filename}': {e}", 0

        # If empty, check if OCR dependencies are missing
        if not pages:
            ocr_available = False
            try:
                import fitz
                try:
                    from rapidocr_onnxruntime import RapidOCR
                    ocr_available = True
                except ImportError:
                    from rapidocr import RapidOCR
                    ocr_available = True
            except ImportError:
                pass

            tip = ""
            if not ocr_available:
                tip = "\n\n💡 Tip: To extract text from scanned or handwritten PDFs, install OCR libraries: run `pip install rapidocr-onnxruntime pymupdf`"
            return False, f"⚠️ No content extracted from '{original_filename}'.{tip}", 0

        # 6. Chunk pages
        chunks = self.chunker.chunk_pages(pages, original_filename, file_hash)

        if not chunks:
            return False, f"⚠️ No chunks generated from '{original_filename}'.", 0

        # Add upload details to chunk metadata
        timestamp = datetime.now().isoformat()
        for chunk in chunks:
            chunk["metadata"]["upload_timestamp"] = timestamp
            chunk["metadata"]["filepath"] = dest_path

        # 7. Embed chunks
        texts = [c["page_content"] for c in chunks]
        try:
            embeddings = self.embeddings.embed_texts(texts)
        except Exception as e:
            return False, f"❌ Embedding failed for '{original_filename}': {e}", 0

        # 8. Store in ChromaDB
        try:
            added = self.vector_store.add_chunks(chunks, embeddings)
        except Exception as e:
            return False, f"❌ Storage failed for '{original_filename}': {e}", 0

        # 9. Register in document registry
        doc_type = pathlib.Path(original_filename).suffix.lower().strip(".")
        total_pages = max((c["metadata"].get("page_number", 1) for c in chunks), default=1)

        self.registry.register_document(
            filename=original_filename,
            filepath=dest_path,
            file_hash=file_hash,
            doc_type=doc_type,
            total_chunks=len(chunks),
            total_pages=total_pages,
        )

        action = "Re-indexed" if force_reindex else "Ingested"
        return True, f"✅ {action}: '{original_filename}' — {len(chunks)} chunks added.", added


class RAGPipeline:
    """Coordinates search querying, relevance filtering, context building, and LLM text generation."""

    def __init__(
        self,
        embeddings: EmbeddingEngine,
        vector_store: VectorStoreManager,
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
        top_k: int = 5,
        relevance_threshold: Optional[float] = None,
        system_prompt: Optional[str] = None,
    ):
        self.embeddings = embeddings
        self.vector_store = vector_store
        self.base_url = base_url or os.environ.get("LM_STUDIO_URL", "http://localhost:1234/v1")
        self.api_key = api_key or os.environ.get("LM_STUDIO_API_KEY", "lm-studio")
        self.model_name = model_name or os.environ.get("LM_STUDIO_MODEL", "qwen2.5-coder-3b-instruct")
        self.top_k = top_k
        
        # Relevance threshold configurations
        # cosine distance: 0.0 = identical, 2.0 = completely opposite.
        if relevance_threshold is None:
            try:
                self.relevance_threshold = float(os.environ.get("RELEVANCE_THRESHOLD", "0.65"))
            except ValueError:
                self.relevance_threshold = 0.65
        else:
            self.relevance_threshold = relevance_threshold

        self.system_prompt = system_prompt or (
            "You are a helpful document assistant. Your job is to answer questions ONLY based on the provided document context.\n\n"
            "STRICT RULES:\n"
            "1. Answer ONLY from the retrieved document context provided below.\n"
            "2. NEVER hallucinate or invent information not present in the context.\n"
            "3. NEVER use outside knowledge or training data.\n"
            "4. If the answer is not found in the context, respond exactly with: \"Information not found in uploaded documents.\"\n"
            "5. When referencing information, cite the source document and page number.\n"
            "6. Be concise, clear, and accurate.\n"
            "7. Use bullet points or numbered lists when appropriate for clarity."
        )

    def get_llm_client(self) -> OpenAI:
        """Return an OpenAI client pointed at LM Studio."""
        return OpenAI(
            base_url=self.base_url,
            api_key=self.api_key,
        )

    def retrieve_context(self, query: str, top_k: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        Embed the query, search ChromaDB, and discard results exceeding relevance_threshold.
        """
        k = top_k if top_k is not None else self.top_k
        query_emb = self.embeddings.embed_query(query)
        results = self.vector_store.query_similar(query_emb, top_k=k)
        
        # Keep only results where distance <= relevance_threshold
        relevant = [r for r in results if r.get("distance", 1.0) <= self.relevance_threshold]
        return relevant

    def build_context_string(self, results: List[Dict[str, Any]]) -> str:
        """Format retrieval results into a context string block for the LLM."""
        if not results:
            return "No relevant documents found."

        parts = []
        for i, r in enumerate(results, 1):
            meta = r.get("metadata", {})
            filename = meta.get("filename", "Unknown")
            page_num = meta.get("page_number", "?")
            text = r.get("text", "")
            distance = r.get("distance", 1.0)
            score = round((1 - distance) * 100, 1)
            parts.append(
                f"[Source {i}] {filename} (Page {page_num}) [Relevance: {score}%]\n"
                f"{text}\n"
            )

        return "\n---\n".join(parts)

    def format_sources(self, results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Group and extract unique source citations from relevant retrieval results.
        Combines multiple snippets on the same page.
        """
        grouped = {}
        for r in results:
            meta = r.get("metadata", {})
            filename = meta.get("filename", "Unknown")
            page_num = int(meta.get("page_number", 1))
            key = (filename, page_num)
            
            distance = r.get("distance", 1.0)
            text = r.get("text", "")
            
            if key not in grouped:
                grouped[key] = {
                    "filename": filename,
                    "page_number": page_num,
                    "filepath": meta.get("filepath", ""),
                    "doc_type": meta.get("document_type", ""),
                    "chunk_id": meta.get("chunk_id", ""),
                    "min_distance": distance,
                    "texts": [text],
                }
            else:
                grouped[key]["texts"].append(text)
                if distance < grouped[key]["min_distance"]:
                    grouped[key]["min_distance"] = distance
                    grouped[key]["chunk_id"] = meta.get("chunk_id", "")

        sources = []
        for val in grouped.values():
            distance = val["min_distance"]
            sources.append({
                "filename": val["filename"],
                "page_number": val["page_number"],
                "filepath": val["filepath"],
                "doc_type": val["doc_type"],
                "chunk_id": val["chunk_id"],
                "distance": distance,
                "relevance_score": round((1 - distance) * 100, 1),
                "text": "\n\n...[next snippet]...\n\n".join(val["texts"]),
            })
        return sources

    def generate_answer(
        self,
        query: str,
        chat_history: Optional[List[Dict[str, str]]] = None,
    ) -> Tuple[str, List[Dict[str, Any]], List[Dict[str, Any]], Optional[Dict[str, int]]]:
        """
        Run the complete RAG process: search -> threshold filter -> build prompt -> fetch completion.
        
        Args:
            query: User's chat question.
            chat_history: List of prior {role, content} dicts.
            
        Returns:
            (answer_text: str, source_citations: list, raw_results: list, token_usage: dict)
        """
        if chat_history is None:
            chat_history = []

        # 1. Retrieve & filter context
        results = self.retrieve_context(query)

        # Discard queries when no results survive the threshold filter
        if not results:
            return (
                "Information not found in uploaded documents.",
                [],
                [],
                None,
            )

        # 2. Build context text
        context_str = self.build_context_string(results)

        # 3. Compile prompt messages
        user_message = (
            f"DOCUMENT CONTEXT:\n{context_str}\n\n"
            f"USER QUESTION: {query}\n\n"
            "Please answer based ONLY on the above document context."
        )

        messages = [{"role": "system", "content": self.system_prompt}]

        # Append last 4 dialogue turns (8 messages) for conversational continuity
        if chat_history:
            for msg in chat_history[-8:]:
                messages.append({"role": msg["role"], "content": msg["content"]})

        messages.append({"role": "user", "content": user_message})

        # 4. Invoke LLM Client
        token_usage = None
        try:
            client = self.get_llm_client()
            response = client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=0.1,
                max_tokens=1024,
                stream=False,
            )
            answer = response.choices[0].message.content.strip()
            if hasattr(response, "usage") and response.usage:
                print(response.usage)
                token_usage = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                }
        except Exception as e:
            answer = (
                f"❌ LLM Error: {str(e)}\n\n"
                f"Make sure LM Studio is running at {self.base_url} with the model loaded."
            )

        # 5. Build citations list
        sources = self.format_sources(results)

        return answer, sources, results, token_usage

    def test_llm_connection(self) -> Tuple[bool, str]:
        """Verify reachability and list models served by LM Studio."""
        try:
            client = self.get_llm_client()
            models = client.models.list()
            model_ids = [m.id for m in models.data]
            return True, f"✅ Connected. Available models: {', '.join(model_ids)}"
        except Exception as e:
            return False, f"❌ Cannot connect to LM Studio: {e}"
