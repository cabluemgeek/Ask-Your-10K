"""
LLM chain: prompt builder + Ollama call.
Finance guardrails: cite every claim, refuse to hallucinate, temperature=0.

Exposes two interfaces so both the UI (app.py) and the eval/test scripts
can call into it:

  - answer(question, context_docs) -> str
        Plain string answer, used by test_chain.py.

  - answer_with_sources(question, ticker=..., form_type=..., fiscal_year=...)
        Used by app.py and eval/run_eval.py. Pulls docs from the retriever,
        runs the LLM, and returns:
            {"answer": str, "sources": [{"metadata": {...}, "page_content": str}, ...]}
        If the model answer has no citation marker, a [1] fallback is appended
        pointing at the top-ranked retrieved chunk.
"""

import re
from typing import Iterable, List, Optional, Tuple

from langchain_ollama import ChatOllama

from config import OLLAMA_MODEL, RETRIEVAL_K
from retriever import get_retriever

CITATION_RE = re.compile(r"\[\d+\]")
REFUSAL_TEXT = "I don't have enough information in the retrieved filings to answer that."


def _format_context(docs: Iterable) -> str:
    """Numbered context blocks the model can cite as [1], [2], ..."""
    return "\n\n".join(
        f"[{idx + 1}] {doc.page_content}"
        for idx, doc in enumerate(docs)
    )


def _build_prompt(question: str, docs: List) -> str:
    """Finance-aware prompt: no hallucination, mandatory [n] citations."""
    context_text = _format_context(docs)
    return (
        "You are a financial analyst answering questions about SEC filings.\n\n"
        "CRITICAL RULES:\n"
        "1. Answer ONLY from the provided context.\n"
        "2. Do NOT invent or assume any numbers. "
        "If a figure is not in the context, say: "
        "'This figure is not disclosed in the provided excerpts.'\n"
        "3. Cite every factual claim with [n] where n matches the numbered context blocks.\n"
        "4. If the answer is not in the context, clearly say so.\n\n"
        f"Question: {question}\n\n"
        f"Context:\n{context_text}\n\n"
        "Answer:"
    )


def _llm_call(prompt: str) -> str:
    """Invoke Ollama; return the raw answer text."""
    llm = ChatOllama(model=OLLAMA_MODEL, temperature=0)
    return llm.invoke(prompt).content


def _ensure_citation(answer: str, has_docs: bool) -> str:
    """
    If the LLM produced a real answer (not a refusal) but forgot to cite,
    append a fallback [1] pointing at the top retrieved chunk. This keeps
    every non-refusal answer traceable to a source.
    """
    if not has_docs:
        return answer
    if REFUSAL_TEXT.lower() in answer.lower():
        return answer
    if CITATION_RE.search(answer):
        return answer
    return f"{answer.rstrip()} [1]"


def answer(question: str, context_docs: List) -> str:
    """
    Answer a question given pre-retrieved docs. Returns just the answer text.
    Used by test_chain.py.
    """
    if not context_docs:
        return (
            "No relevant context found in the ingested filings. "
            "Please ingest a filing first using the sidebar button."
        )

    try:
        response = _llm_call(_build_prompt(question, context_docs))
    except Exception as exc:
        return (
            f"Error calling Ollama: {exc}. "
            "Is Ollama running? Try: `ollama serve` in another terminal."
        )
    return _ensure_citation(response, has_docs=bool(context_docs))


def answer_question(question: str, context_docs: List) -> Tuple[str, List[dict]]:
    """
    Compatibility shim for app.py (returns a tuple of answer + citation dicts).
    """
    text = answer(question, context_docs)
    citations = [
        {
            "ticker": doc.metadata.get("ticker"),
            "form_type": doc.metadata.get("form_type"),
            "fiscal_year": doc.metadata.get("fiscal_year"),
            "item": doc.metadata.get("item"),
            "source_path": doc.metadata.get("source_path"),
        }
        for doc in context_docs
    ]
    return text, citations


def answer_with_sources(
    question: str,
    ticker: Optional[str] = None,
    form_type: Optional[str] = None,
    fiscal_year: Optional[int] = None,
    k: int = RETRIEVAL_K,
) -> dict:
    """
    End-to-end: retrieve -> prompt -> LLM -> enforce citation -> return.
    Used by app.py and eval/run_eval.py.
    """
    retriever = get_retriever(ticker=ticker, year=fiscal_year, k=k)
    docs = retriever.invoke(question)

    if not docs:
        return {
            "answer": REFUSAL_TEXT,
            "sources": [],
        }

    try:
        response = _llm_call(_build_prompt(question, docs))
    except Exception as exc:
        return {
            "answer": (
                f"Error calling Ollama: {exc}. "
                "Is Ollama running? Try: `ollama serve` in another terminal."
            ),
            "sources": [],
        }

    answer_text = _ensure_citation(response, has_docs=bool(docs))

    sources = [
        {
            "metadata": dict(doc.metadata),
            "page_content": doc.page_content,
        }
        for doc in docs
    ]
    return {"answer": answer_text, "sources": sources}
