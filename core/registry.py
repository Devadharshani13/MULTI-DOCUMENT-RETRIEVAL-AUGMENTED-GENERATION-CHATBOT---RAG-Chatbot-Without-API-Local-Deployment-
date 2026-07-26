"""
core/registry.py — OOP Document registry manager.
"""

import os
import json
import hashlib
from datetime import datetime
from typing import List, Dict, Any, Optional


class DocumentRegistry:
    """Manages the document registry JSON file and physical file backups."""

    def __init__(self, registry_path: str, documents_dir: str):
        self.registry_path = registry_path
        self.documents_dir = documents_dir
        os.makedirs(self.documents_dir, exist_ok=True)

    def _load_registry(self) -> Dict[str, Any]:
        os.makedirs(self.documents_dir, exist_ok=True)
        if not os.path.exists(self.registry_path):
            return {}
        with open(self.registry_path, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}

    def _save_registry(self, registry: Dict[str, Any]) -> None:
        os.makedirs(self.documents_dir, exist_ok=True)
        with open(self.registry_path, "w", encoding="utf-8") as f:
            json.dump(registry, f, indent=2, ensure_ascii=False)

    @staticmethod
    def compute_file_hash(filepath: str) -> str:
        """Compute SHA256 hash of a file."""
        sha256 = hashlib.sha256()
        with open(filepath, "rb") as f:
            for chunk in iter(lambda: f.read(65536), b""):
                sha256.update(chunk)
        return sha256.hexdigest()

    def is_document_registered(self, file_hash: str) -> bool:
        """Check if a document with this hash is already registered."""
        registry = self._load_registry()
        return file_hash in registry

    def register_document(
        self,
        filename: str,
        filepath: str,
        file_hash: str,
        doc_type: str,
        total_chunks: int,
        total_pages: int,
    ) -> None:
        """Add a document entry to the registry sidecar file."""
        registry = self._load_registry()
        registry[file_hash] = {
            "filename": filename,
            "filepath": filepath,
            "file_hash": file_hash,
            "document_type": doc_type,
            "total_chunks": total_chunks,
            "total_pages": total_pages,
            "upload_timestamp": datetime.now().isoformat(),
        }
        self._save_registry(registry)

    def unregister_document(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """Remove a document from the registry by hash."""
        registry = self._load_registry()
        entry = registry.pop(file_hash, None)
        if entry is not None:
            self._save_registry(registry)
        return entry

    def get_all_documents(self) -> List[Dict[str, Any]]:
        """Return list of all registered documents."""
        registry = self._load_registry()
        return list(registry.values())

    def get_document_by_hash(self, file_hash: str) -> Optional[Dict[str, Any]]:
        """Return document metadata by hash."""
        registry = self._load_registry()
        return registry.get(file_hash)

    def get_document_by_filename(self, filename: str) -> Optional[Dict[str, Any]]:
        """Return the first document metadata matching filename."""
        registry = self._load_registry()
        for entry in registry.values():
            if entry["filename"] == filename:
                return entry
        return None

    def update_document_chunks(self, file_hash: str, total_chunks: int) -> None:
        """Update the chunk count for an existing document."""
        registry = self._load_registry()
        if file_hash in registry:
            registry[file_hash]["total_chunks"] = total_chunks
            self._save_registry(registry)

    def get_registry_stats(self) -> Dict[str, Any]:
        """Return statistics about all registered documents."""
        registry = self._load_registry()
        docs = list(registry.values())

        total_chunks = sum(d.get("total_chunks", 0) for d in docs)
        total_pages = sum(d.get("total_pages", 0) for d in docs)

        doc_types: Dict[str, int] = {}
        last_upload = None
        for d in docs:
            dt = d.get("document_type", "unknown")
            doc_types[dt] = doc_types.get(dt, 0) + 1
            ts = d.get("upload_timestamp")
            if ts:
                if last_upload is None or ts > last_upload:
                    last_upload = ts

        # Documents folder size
        docs_size_bytes = 0
        if os.path.exists(self.documents_dir):
            for dirpath, dirnames, filenames in os.walk(self.documents_dir):
                for fn in filenames:
                    fp = os.path.join(dirpath, fn)
                    try:
                        docs_size_bytes += os.path.getsize(fp)
                    except OSError:
                        pass

        return {
            "total_documents": len(docs),
            "total_chunks": total_chunks,
            "total_pages": total_pages,
            "document_types": doc_types,
            "last_upload_timestamp": last_upload,
            "docs_size_bytes": docs_size_bytes,
            "docs_size_mb": round(docs_size_bytes / (1024 * 1024), 2),
        }
