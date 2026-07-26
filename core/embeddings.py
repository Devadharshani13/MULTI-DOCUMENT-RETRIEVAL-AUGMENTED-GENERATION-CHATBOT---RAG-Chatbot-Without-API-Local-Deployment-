"""
core/embeddings.py — OOP SentenceTransformer embeddings engine.
"""

from typing import List


class EmbeddingEngine:
    """Encapsulates the SentenceTransformers model to embed text and query strings."""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        self.model_name = model_name
        self._model = None

    def _get_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Embed a list of text strings."""
        model = self._get_model()
        embeddings = model.encode(texts, show_progress_bar=False, convert_to_numpy=True)
        return embeddings.tolist()

    def embed_query(self, query: str) -> List[float]:
        """Embed a single query string."""
        model = self._get_model()
        embedding = model.encode([query], show_progress_bar=False, convert_to_numpy=True)
        return embedding[0].tolist()
