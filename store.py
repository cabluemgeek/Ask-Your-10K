"""Shared access to the persistent Chroma vector store used across the project."""

from __future__ import annotations

from functools import lru_cache

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

import config


@lru_cache(maxsize=1)
def get_embeddings() -> HuggingFaceEmbeddings:
    """Singleton embedding model — avoids re-downloading weights on every call."""
    return HuggingFaceEmbeddings(model_name=config.EMBEDDING_MODEL)


def get_vectorstore() -> Chroma:
    """Open (or create) the persistent Chroma collection used across the project."""
    return Chroma(
        collection_name=config.COLLECTION_NAME,
        embedding_function=get_embeddings(),
        persist_directory=str(config.CHROMA_DIR),
    )