"""
Central configuration for the RAG system.
All constants load from .env via python-dotenv.
Every module imports from here — no hard-coded paths or model names elsewhere.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env into os.environ
load_dotenv()

# ============================================================================
# Paths
# ============================================================================
ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
CHROMA_DIR = ROOT_DIR / "chroma"

# ============================================================================
# LLM & Embedding Configuration
# ============================================================================
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.2")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")

# ============================================================================
# Ingestion Configuration
# ============================================================================
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
RETRIEVAL_K = int(os.getenv("RETRIEVAL_K", "5"))
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "filings")

# ============================================================================
# SEC EDGAR Configuration
# ============================================================================
USER_AGENT = os.getenv("USER_AGENT", "AskYour10K research@example.com")