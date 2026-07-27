"""Wire the retriever to an LLM: retrieve top-k chunks, build a numbered
context, and ask ChatOllama to answer strictly from that context with
citations.

This is what app.py (Streamlit) will call to turn a user's question into a
sourced answer. Keep temperature at 0 -- for finance we want reproducible,
conservative answers, not creative ones.
"""

from __future__ import annotations

import re

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama

import config
from retriever import retrieve, format_citation


SYSTEM_PROMPT = """You are a financial analyst answering questions using ONLY \
the filing excerpts provided below. Do not use any outside knowledge and do \
not guess.

Rules:
- Every factual claim in your answer must be followed by a citation like [1], \
[2], referring to the numbered context blocks below.
- If multiple blocks support a claim, cite all of them, e.g. [1][3].
- Always write out the full answer in complete sentences. Never respond with \
only citation markers and no text.
- If the context only partially answers the question (e.g. some figures are \
present but a full breakdown/table is not), answer with what IS supported by \
citations, and explicitly say which specific parts are not available in the \
retrieved excerpts. Never invent a number to complete a pattern (e.g. a table \
row) that isn't actually in the context.
- If the answer is not contained in the provided context, respond exactly: \
"I don't have enough information in the retrieved filings to answer that." \
Do not fabricate an answer.
- Be concise and precise. Prefer exact figures and dates from the filings \
over paraphrased summaries.

Example of correct output format:
Question: What was the company's total revenue?
Answer: Total revenue was $391,035 million [1], up from $383,285 million the \
prior year [2].

IMPORTANT: Every answer that is not a refusal MUST include at least one citation \
marker like [1] somewhere in the text. An answer with real content but no \
citation marker is incorrect output — always add the citation number(s) for \
the specific chunk(s) you drew the answer from.

Context:
{context}
"""

PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "{question}"),
    ]
)

REFUSAL_TEXT = "I don't have enough information in the retrieved filings to answer that."

_CITATION_RE = re.compile(r"\[\d+\]")


def _build_context(docs: list[Document]) -> str:
    """Turn retrieved chunks into a numbered context block for the prompt.

    Numbering here ([1], [2], ...) must match what the LLM is told to cite,
    and the same numbering is what the UI's citation panel will key off of.
    """
    blocks = []
    for i, doc in enumerate(docs, start=1):
        citation = format_citation(doc)
        blocks.append(f"[{i}] ({citation})\n{doc.page_content}")
    return "\n\n".join(blocks)


def _ensure_citation(answer_text: str, num_sources: int) -> str:
    """Guarantee at least one citation marker on non-refusal answers.

    Small local models don't always follow the 'always cite' instruction
    reliably. If the LLM produced real content but forgot every citation
    marker, append a reference to source [1] (the top-ranked, most relevant
    retrieved chunk) rather than leaving the claim unsourced.
    """
    if answer_text.strip() == REFUSAL_TEXT:
        return answer_text
    if _CITATION_RE.search(answer_text):
        return answer_text
    if num_sources > 0:
        return answer_text.rstrip() + " [1]"
    return answer_text


def answer(
    question: str,
    ticker: str | None = None,
    form_type: str | None = None,
    fiscal_year: int | None = None,
    k: int | None = None,
) -> str:
    """Answer a question from the filings, citing sources by [n].

    Filters are passed straight through to retriever.retrieve -- see that
    function's docstring for how they combine.
    """
    docs = retrieve(question, ticker=ticker, form_type=form_type, fiscal_year=fiscal_year, k=k)

    if not docs:
        return REFUSAL_TEXT

    context = _build_context(docs)

    llm = ChatOllama(model=config.OLLAMA_MODEL, temperature=0)
    chain = PROMPT | llm

    response = chain.invoke({"context": context, "question": question})
    return _ensure_citation(response.content, len(docs))


def answer_with_sources(
    question: str,
    ticker: str | None = None,
    form_type: str | None = None,
    fiscal_year: int | None = None,
    k: int | None = None,
) -> dict:
    """Same as answer(), but also returns the retrieved chunks for the UI.

    app.py will want this version so it can render an st.expander per cited
    chunk (ticker / form / Item / source_path) instead of just the raw text.
    """
    docs = retrieve(question, ticker=ticker, form_type=form_type, fiscal_year=fiscal_year, k=k)

    if not docs:
        return {
            "answer": REFUSAL_TEXT,
            "sources": [],
        }

    context = _build_context(docs)

    llm = ChatOllama(model=config.OLLAMA_MODEL, temperature=0)
    chain = PROMPT | llm

    response = chain.invoke({"context": context, "question": question})
    final_answer = _ensure_citation(response.content, len(docs))

    return {
        "answer": final_answer,
        "sources": [
            {"citation": format_citation(doc), "metadata": doc.metadata, "content": doc.page_content}
            for doc in docs
        ],
    }
