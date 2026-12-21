"""Embeddings: turn text into vectors that capture its meaning."""
from functools import lru_cache

from langchain_core.embeddings import Embeddings

from rag.config import EMBEDDING_MODEL


class E5Embeddings(Embeddings):
    """multilingual-e5 expects a prefix: "passage: " for documents and "query: " for questions."""

    def __init__(self, model_name=EMBEDDING_MODEL):
        from sentence_transformers import SentenceTransformer  # imported here because it is slow

        self.model = SentenceTransformer(model_name)

    def embed_documents(self, texts):
        vectors = self.model.encode(
            [f"passage: {text}" for text in texts],
            normalize_embeddings=True,  # unit length, so a dot product equals cosine similarity
            batch_size=32,
        )
        return vectors.tolist()

    def embed_query(self, text):
        return self.model.encode(f"query: {text}", normalize_embeddings=True).tolist()


@lru_cache(maxsize=1)
def get_embeddings():
    """Load the model once and reuse it."""
    return E5Embeddings()