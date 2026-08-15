#!/usr/bin/env python3
"""Test the full ingestion process step by step."""

from pathlib import Path
from sources.sec_client import download_filing
from sources.parsers import extract_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, EMBEDDING_MODEL

def test_ingest_full(ticker: str, form: str, year: int):
    print(f"[test] Starting full ingestion test for {ticker} {form} FY{year}")

    # Step 1: Download
    print(f"[test] Downloading {form} for {ticker} FY{year}...")
    downloaded_dir = download_filing(ticker=ticker, form=form, year=year)
    print(f"[test] Downloaded to: {downloaded_dir}")

    # Step 2: Find the filing file (replicating ingest.py logic)
    print(f"[test] Looking for filing file...")
    filing_path = None

    # Look for the nested sec-edgar-filings structure within the downloaded directory
    sec_edgar_dir = downloaded_dir / "sec-edgar-filings"
    if sec_edgar_dir.exists():
        # Navigate to: sec-edgar-filings/[TICKER]/[FORM]/[ACCESSION_NUMBER]/
        ticker_dir = sec_edgar_dir / ticker.upper()
        if ticker_dir.exists():
            form_dir = ticker_dir / form.upper()
            if form_dir.exists():
                # Look for accession number directories
                for accession_dir in form_dir.iterdir():
                    if accession_dir.is_dir():
                        # Construct path to primary-document.html in the MAIN sec-edgar-filings
                        primary_doc_path = Path("data") / "sec-edgar-filings" / ticker.upper() / form.upper() / accession_dir.name / "primary-document.html"
                        if primary_doc_path.exists():
                            filing_path = primary_doc_path
                            print(f"[test] Found primary document at: {filing_path}")
                            break

    # If not found in sec-edgar-filings, fall back to looking for .htm/.html/.pdf in downloaded_dir
    if filing_path is None:
        print(f"[test] Falling back to search in downloaded_dir...")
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

    # Step 4: Build Document objects with metadata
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

    # Step 5: Embed and upsert
    print(f"[test] Embedding with {EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    print(f"[test] Upserting {len(documents)} documents to Chroma...")
    vectorstore = Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        collection_name=COLLECTION_NAME,
        persist_directory=str(CHROMA_DIR),
    )

    print(f"[test] ������ Ingestion complete. {len(documents)} documents in {COLLECTION_NAME}")
    return vectorstore

if __name__ == "__main__":
    # Test with 2023 format first
    test_ingest_full("AAPL", "10-K", 2023)