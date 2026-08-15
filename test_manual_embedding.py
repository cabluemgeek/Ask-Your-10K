#!/usr/bin/env python3
"""Test manual embedding of chunks."""

from pathlib import Path
from sources.sec_client import download_filing
from sources.parsers import extract_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, EMBEDDING_MODEL

def test_manual_embedding(ticker: str, form: str, year: int):
    print(f"[test] Starting manual embedding test for {ticker} {form} FY{year}")

    # Step 1: Download
    print(f"[test] Downloading {form} for {ticker} FY{year}...")
    downloaded_dir = download_filing(ticker=ticker, form=form, year=year)
    print(f"[test] Downloaded to: {downloaded_dir}")

    # Step 2: Find the filing file
    print(f"[test] Looking for filing file...")
    filing_path = None

    sec_edgar_dir = downloaded_dir / "sec-edgar-filings"
    if sec_edgar_dir.exists():
        ticker_dir = sec_edgar_dir / ticker.upper()
        if ticker_dir.exists():
            form_dir = ticker_dir / form.upper()
            if form_dir.exists():
                for accession_dir in form_dir.iterdir():
                    if accession_dir.is_dir():
                        primary_doc_path = Path("data") / "sec-edgar-filings" / ticker.upper() / form.upper() / accession_dir.name / "primary-document.html"
                        if primary_doc_path.exists():
                            filing_path = primary_doc_path
                            print(f"[test] Found primary document at: {filing_path}")
                            break

    if filing_path is None:
        for candidate in sorted(downloaded_dir.rglob("*")):
            if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
                filing_path = candidate
                print(f"[test] Found fallback file: {filing_path}")
                break

    if filing_path is None:
        raise FileNotFoundError(f"No .htm/.html/.pdf filing found in {downloaded_dir} or sec-edgar-filings")

    # Step 2b: Parse
    print(f"[test] Parsing {filing_path.name}...")
    text = extract_text(filing_path)
    print(f"[test] Extracted {len(text)} characters")

    # Step 3: Chunk
    print(f"[test] Chunking with RecursiveCharacterTextSplitter...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    print(f"[test] Created {len(chunks)} chunks")

    # Step 4: Build Document objects
    print(f"[test] Building Document objects...")
    documents = [
        Document(
            page_content=chunk,
            metadata={
                "ticker": ticker.upper(),
                "form_type": form.upper(),
                "fiscal_year": year,
                "source_path": str(filing_path),
            },
        )
        for chunk in chunks
    ]
    print(f"[test] Created {len(documents)} Document objects")

    # Step 5: Manual embedding
    print(f"[test] Embedding with {EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    # Extract texts from documents
    texts = [doc.page_content for doc in documents]
    print(f"[test] Extracted {len(texts)} texts for embedding")

    # Test embedding a few samples first
    print(f"[test] Testing embedding on first 3 texts...")
    for i, text in enumerate(texts[:3]):
        print(f"[test] Embedding text {i+1} (length {len(text)})...")
        embedding_result = embeddings.embed_query(text)
        print(f"[test] Text {i+1} embedding successful, dimension: {len(embedding_result)}")

    # Now try to embed all texts
    print(f"[test] Embedding all {len(texts)} texts...")
    try:
        all_embeddings = embeddings.embed_documents(texts)
        print(f"[test] All texts embedding successful! Generated {len(all_embeddings)} embeddings")
        if len(all_embeddings) > 0:
            print(f"[test] First embedding dimension: {len(all_embeddings[0])}")
    except Exception as e:
        print(f"[test] All texts embedding failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True

if __name__ == "__main__":
    # Test with 2023 format
    test_manual_embedding("AAPL", "10-K", 2023)