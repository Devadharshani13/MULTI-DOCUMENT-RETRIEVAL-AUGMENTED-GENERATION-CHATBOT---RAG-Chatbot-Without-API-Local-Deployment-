"""
core/vector_store.py — OOP ChromaDB vector store manager.
"""

import os
import chromadb
from typing import List, Dict, Any, Optional


class VectorStoreManager:
    """Manages ChromaDB vector store client lifecycle and operations."""

    def __init__(self, db_path: str, collection_name: str = "rag_documents"):
        self.db_path = db_path
        self.collection_name = collection_name
        self._client: Optional[chromadb.PersistentClient] = None
        self._collection = None
        os.makedirs(self.db_path, exist_ok=True)

    def _get_client(self) -> chromadb.PersistentClient:
        if self._client is None:
            os.makedirs(self.db_path, exist_ok=True)
            try:
                self._client = chromadb.PersistentClient(path=self.db_path)
            except Exception as e:
                self._client = None
                raise RuntimeError(
                    f"ChromaDB failed to initialise at '{self.db_path}': {e}"
                ) from e
        return self._client

    def get_collection(self):
        if self._collection is None:
            client = self._get_client()
            try:
                self._collection = client.get_or_create_collection(
                    name=self.collection_name,
                    metadata={"hnsw:space": "cosine"},
                )
            except Exception as e:
                self._collection = None
                raise RuntimeError(f"Failed to get/create collection '{self.collection_name}': {e}") from e
        return self._collection

    def add_chunks(self, chunks: List[Dict[str, Any]], embeddings: List[List[float]]) -> int:
        """
        Add chunks + embeddings to ChromaDB.
        Skips any chunk whose chunk_id already exists.
        """
        collection = self.get_collection()
        if not chunks:
            return 0

        chunk_ids = [c["metadata"]["chunk_id"] for c in chunks]

        # Query existing IDs to avoid duplication
        existing_ids = set()
        batch_size = 100
        for i in range(0, len(chunk_ids), batch_size):
            batch = chunk_ids[i : i + batch_size]
            try:
                result = collection.get(ids=batch)
                existing_ids.update(result["ids"])
            except Exception:
                pass

        # Filter out already-existing chunks
        new_chunks = []
        new_embeddings = []
        for chunk, emb in zip(chunks, embeddings):
            cid = chunk["metadata"]["chunk_id"]
            if cid not in existing_ids:
                new_chunks.append(chunk)
                new_embeddings.append(emb)

        if not new_chunks:
            return 0

        # Prepare data for ChromaDB
        ids = [c["metadata"]["chunk_id"] for c in new_chunks]
        documents = [c["page_content"] for c in new_chunks]
        metadatas = []
        for c in new_chunks:
            # ChromaDB metadata values must be str/int/float/bool
            meta = {}
            for k, v in c["metadata"].items():
                if isinstance(v, (str, int, float, bool)):
                    meta[k] = v
                else:
                    meta[k] = str(v)
            metadatas.append(meta)

        # Upsert in batches to handle large documents
        upsert_batch = 500
        for i in range(0, len(ids), upsert_batch):
            collection.add(
                ids=ids[i : i + upsert_batch],
                embeddings=new_embeddings[i : i + upsert_batch],
                documents=documents[i : i + upsert_batch],
                metadatas=metadatas[i : i + upsert_batch],
            )

        return len(new_chunks)

    def query_similar(self, query_embedding: List[float], top_k: int = 5) -> List[Dict[str, Any]]:
        """Query ChromaDB for top_k most similar chunks."""
        collection = self.get_collection()
        count = collection.count()
        if count == 0:
            return []

        actual_k = min(top_k, count)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=actual_k,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        if results and results["ids"] and results["ids"][0]:
            for doc, meta, dist in zip(
                results["documents"][0],
                results["metadatas"][0],
                results["distances"][0],
            ):
                output.append({
                    "text": doc,
                    "metadata": meta,
                    "distance": dist,
                })

        return output

    def delete_by_file_hash(self, file_hash: str) -> int:
        """Delete all chunks belonging to a given file_hash."""
        collection = self.get_collection()
        results = collection.get(
            where={"file_hash": file_hash},
            include=["metadatas"],
        )
        ids_to_delete = results.get("ids", [])
        if ids_to_delete:
            collection.delete(ids=ids_to_delete)
        return len(ids_to_delete)

    def get_collection_stats(self) -> Dict[str, Any]:
        """Return stats about the current collection. Safe on fresh/empty DB."""
        db_size_bytes = 0
        if os.path.exists(self.db_path):
            for dirpath, dirnames, filenames in os.walk(self.db_path):
                for fn in filenames:
                    fp = os.path.join(dirpath, fn)
                    try:
                        db_size_bytes += os.path.getsize(fp)
                    except OSError:
                        pass

        count = 0
        try:
            collection = self.get_collection()
            count = collection.count()
        except Exception:
            pass

        return {
            "total_vectors": count,
            "db_size_bytes": db_size_bytes,
            "db_size_mb": round(db_size_bytes / (1024 * 1024), 2),
            "collection_name": self.collection_name,
            "vector_db_path": self.db_path,
        }

    def hash_exists(self, file_hash: str) -> bool:
        """Check if any chunk with the given file_hash exists in ChromaDB."""
        collection = self.get_collection()
        results = collection.get(
            where={"file_hash": file_hash},
            limit=1,
            include=["metadatas"],
        )
        return len(results.get("ids", [])) > 0
