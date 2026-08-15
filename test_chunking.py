#!/usr/bin/env python3
"""Test the chunking process directly."""

from pathlib import Path
from sources.parsers import extract_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from config import CHUNK_SIZE, CHUNK_OVERLAP

def test_chunking(text_sample, description):
    print(f"Testing chunking for {description}...")
    print(f"Text sample length: {len(text_sample)}")

    try:
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_text(text_sample)
        print(f"Created {len(chunks)} chunks")
        if len(chunks) > 0:
            print(f"First chunk length: {len(chunks[0])}")
            print(f"Last chunk length: {len(chunks[-1])}")
            # Show first 100 chars of first chunk
            preview = ''.join(c if ord(c) < 128 else '?' for c in chunks[0][:100])
            print(f"First chunk preview: {preview}")
        return True, chunks
    except Exception as e:
        print(f"Chunking failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False, []

if __name__ == "__main__":
    # Test with 2017 SGML format
    html_path_2017 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html")
    if html_path_2017.exists():
        text_2017 = extract_text(html_path_2017)
        success_2017, chunks_2017 = test_chunking(text_2017, "2017 SGML format")

    print("\n" + "="*50 + "\n")

    # Test with 2023 XBRL format
    html_path_2023 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    if html_path_2023.exists():
        text_2023 = extract_text(html_path_2023)
        success_2023, chunks_2023 = test_chunking(text_2023, "2023 XBRL format")