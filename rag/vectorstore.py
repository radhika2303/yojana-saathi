"""The vector database (ChromaDB), opened through LangChain."""
import os

os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")  # must be set before chromadb is imported

from langchain_chroma import Chroma  # noqa: E402

from rag.config import CHROMA_DIR, COLLECTION_NAME  # noqa: E402
from rag.embeddings import get_embeddings  # noqa: E402


def get_store():
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(CHROMA_DIR),
    )