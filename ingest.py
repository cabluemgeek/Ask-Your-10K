"""
Ingestion pipeline: download → parse → chunk → embed → upsert to Chroma.
"""

import argparse
from pathlib import Path
from typing import Optional

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHROMA_DIR, CHUNK_OVERLAP, CHUNK_SIZE, COLLECTION_NAME, EMBEDDING_MODEL
from sources.parsers import extract_text
from sources.sec_client import download_filing


def ingest_filing(
    ticker: str,
    form: str,
    year: int,
    source_file: Optional[str] = None,
) -> Chroma:
    """
    Download, parse, chunk, embed, and upsert a filing to Chroma.

    Steps:
      1. Download from SEC EDGAR (skipped if source_file is provided)
      2. Find and parse the filing (strip boilerplate, keep Item headings)
      3. Chunk with RecursiveCharacterTextSplitter (preserves section boundaries)
      4. Embed with sentence-transformers (384-dim, fast, good for finance)
      5. Upsert to Chroma with metadata (ticker, form_type, fiscal_year, source_path)

    Metadata keys are kept consistent with the existing collection so the
    retriever can filter on form_type (NOT `form`) across all chunks.

    Args:
        ticker: Stock ticker, e.g., "AAPL"
        form: Form type, e.g., "10-K"
        year: Fiscal year
        source_file: Optional path to a local primary-document.html to ingest
                     without re-downloading from SEC EDGAR.

    Returns:
        Chroma vectorstore instance (for testing)
    """
    if source_file:
        # Local-only path: skip download
        filing_path = Path(source_file)
        if not filing_path.exists():
            raise FileNotFoundError(f"--source-file not found: {filing_path}")
        print(f"[ingest] Using local filing {filing_path.name}")
    else:
        # Step 1: Download
        print(f"[ingest] Downloading {form} for {ticker} FY{year}...")
        downloaded_dir = download_filing(ticker=ticker, form=form, year=year)

        # Step 2: Find the filing file (skip index.json, metadata files)
        # First look for primary-document.html in sec-edgar-filings (preferred format)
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
                            # FIX: build the path from accession_dir itself,
                            # which is already the real resolved path on disk
                            # (previously this was hardcoded to "data/sec-edgar-filings/..."
                            # which doesn't match the actual nested download location)
                            primary_doc_path = accession_dir / "primary-document.html"
                            if primary_doc_path.exists():
                                filing_path = primary_doc_path
                                break

        # If not found in sec-edgar-filings, fall back to looking for .htm/.html/.pdf in downloaded_dir
        if filing_path is None:
            for candidate in sorted(downloaded_dir.rglob("*")):
                if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
                    filing_path = candidate
                    break

        if filing_path is None:
            raise FileNotFoundError(f"No .htm/.html/.pdf filing found in {downloaded_dir} or sec-edgar-filings")

    # Step 2b: Parse
    print(f"[ingest] Parsing {filing_path.name}...")
    text = extract_text(filing_path)
    print(f"[ingest] Extracted {len(text)} characters")

    # Step 3: Chunk
    print("[ingest] Chunking with RecursiveCharacterTextSplitter...")
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    chunks = splitter.split_text(text)
    print(f"[ingest] Created {len(chunks)} chunks")

    # Step 4: Build Document objects with metadata
    # NOTE: `form_type` (not `form`) is the key stored in the existing
    # collection. Keeping the name consistent means the retriever's
    # filters work across old and new chunks.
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

    # Step 5: Embed and upsert
    print(f"[ingest] Embedding with {EMBEDDING_MODEL}...")
    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)

    # If the collection already exists, append; otherwise create. This keeps
    # multiple filings (different tickers / years) in the same collection.
    print(f"[ingest] Upserting {len(documents)} documents to Chroma...")
    if CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()):
        vectorstore = Chroma(
            collection_name=COLLECTION_NAME,
            embedding_function=embeddings,
            persist_directory=str(CHROMA_DIR),
        )
        vectorstore.add_documents(documents)
    else:
        vectorstore = Chroma.from_documents(
            documents=documents,
            embedding=embeddings,
            collection_name=COLLECTION_NAME,
            persist_directory=str(CHROMA_DIR),
        )

    print(f"[ingest] Ingestion complete. {len(documents)} documents added to {COLLECTION_NAME}")
    return vectorstore


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Ingest a filing: download → parse → chunk → embed → store"
    )
    parser.add_argument("--ticker", required=True, help="Stock ticker, e.g., AAPL")
    parser.add_argument("--form", default="10-K", help="Form type, default: 10-K")
    parser.add_argument("--year", type=int, required=True, help="Fiscal year, e.g., 2024")
    parser.add_argument(
        "--source-file",
        default=None,
        help="Path to a local primary-document.html to ingest (skip SEC download).",
    )
    args = parser.parse_args()

    ingest_filing(
        ticker=args.ticker,
        form=args.form,
        year=args.year,
        source_file=args.source_file,
    )


if __name__ == "__main__":
    main()