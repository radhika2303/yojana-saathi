"""Paths and settings shared by the RAG pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SCHEMES_FILE = ROOT / "data" / "schemes.json"

DOCUMENTS_FILE = PROCESSED_DIR / "documents.jsonl"
MANIFEST_FILE = PROCESSED_DIR / "manifest.json"
CHUNKS_FILE = PROCESSED_DIR / "chunks.jsonl"

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}

# A page with fewer characters than this probably has no text layer (a scanned image)
MIN_PAGE_CHARS = 50

# Chunking settings, measured in characters. Day 6 will tune these with an eval.
CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
MIN_SECTION_CHARS = 150  # sections shorter than this are merged into the next one

# Vector search settings
CHROMA_DIR = ROOT / "chroma_db"
COLLECTION_NAME = "scheme_docs"
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"
TOP_K = 5  # how many chunks to retrieve for each question

# Retrieval settings (choose these using the eval: python -m rag.eval_retrieval)
RETRIEVAL_MODE = "hybrid"   # "vector", "bm25" or "hybrid"
USE_RERANKER = False        # eval: the reranker did not help on this corpus. Re-check with real PDFs.
AUTO_FILTER = True          # search only one scheme when the question names it
CANDIDATES = 20             # how many chunks to fetch before reranking
RRF_K = 60                  # constant in reciprocal rank fusion
RERANKER_MODEL = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"  # multilingual cross-encoder