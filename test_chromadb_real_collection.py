#!/usr/bin/env python3
"""Test Chroma.from_documents with real collection name but small sample."""

from pathlib import Path
from sources.sec_client import download_filing
from sources.parsers import extract_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, EMBEDDING_MODEL

def test_chromadb_real_collection(ticker: str, form: str, year: int, limit_docs: int = 10):
    print(f"[test] Testing Chroma.from_documents with real collection for {ticker} {form} FY{year} (limit: {limit_docs} docs)")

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

    # Step 4: Build Document objects (limit to first few for testing)
    print(f"[test] Building Document objects (limited to {limit_docs})...")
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
        for chunk in chunks[:limit_docs]
    ]
    print(f"[test] Created {len(documents)} Document objects")

    # Step 5: Test Chroma.from_documents with REAL collection name
    print(f"[test] Testing Chroma.from_documents with real collection name: {COLLECTION_NAME}...")
    try:
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL),
            collection_name=COLLECTION_NAME,
            persist_directory=str(CHROMA_DIR),
        )
        print(f"[test] Chroma.from_documents successful!")
        print(f"[test] Vectorstore collection count: {vectorstore._collection.count()}")
        return True
    except Exception as e:
        print(f"[test] Chroma.from_documents failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Test with 2023 format, limiting to 10 docs
    test_chromadb_real_collection("AAPL", "10-K", 2023, limit_docs=10)