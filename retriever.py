"""
Retrieval from Chroma: top-k chunks with optional metadata filtering.
Chroma 1.x requires single-operator `where` filters, so we wrap multi-key
filters in `{"$and": [...]}`.
"""

from typing import Optional

from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings

from config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, RETRIEVAL_K


def _build_where(ticker: Optional[str] = None, year: Optional[int] = None) -> Optional[dict]:
    """Build a Chroma 1.x compatible `where` filter.

    Single-key filters pass through as-is; multi-key filters are wrapped
    in `{"$and": [...]}`. Returns None if no filter requested.
    """
    keys = []
    if ticker:
        keys.append({"ticker": ticker.upper()})
    if year is not None:
        keys.append({"fiscal_year": year})

    if not keys:
        return None
    if len(keys) == 1:
        return keys[0]
    return {"$and": keys}


def _vectorstore() -> Chroma:
    """Open (or create) the persistent Chroma collection."""
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    return Chroma(
        collection_name=COLLECTION_NAME,
        embedding_function=embeddings,
        persist_directory=str(CHROMA_DIR),
    )


def get_retriever(ticker: Optional[str] = None, year: Optional[int] = None, k: int = RETRIEVAL_K):
    """
    Get a Chroma retriever, optionally filtered by ticker and/or fiscal year.

    Args:
        ticker: Filter by ticker, e.g., "AAPL" (optional)
        year: Filter by fiscal_year, e.g., 2024 (optional)
        k: Number of top chunks to retrieve (default: RETRIEVAL_K from config)

    Returns:
        LangChain retriever (use .invoke(query) to fetch chunks)
    """
    vectorstore = _vectorstore()
    where = _build_where(ticker, year)
    search_kwargs = {"k": k}
    if where is not None:
        search_kwargs["filter"] = where
    return vectorstore.as_retriever(search_kwargs=search_kwargs)


def count_for(ticker: Optional[str] = None, year: Optional[int] = None) -> int:
    """
    Count chunks in the collection matching the filter, without running
    a similarity search. Much cheaper than fetching docs just to count.
    """
    vectorstore = _vectorstore()
    where = _build_where(ticker, year)
    if where is None:
        return vectorstore._collection.count()
    # `get` returns matching ids; len(ids) == matching doc count.
    result = vectorstore._collection.get(where=where, limit=100_000)
    return len(result.get("ids", []))
