#!/usr/bin/env python3
"""Test the embedding process directly."""

from pathlib import Path
from sources.parsers import extract_text
from langchain_huggingface import HuggingFaceEmbeddings
from config import EMBEDDING_MODEL

def test_embedding(text_sample, description):
    print(f"Testing embedding for {description}...")
    print(f"Text sample length: {len(text_sample)}")

    try:
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        print("Embedding model loaded successfully")

        # Try to embed a short sample first
        short_sample = text_sample[:100] if len(text_sample) > 100 else text_sample
        print(f"Embedding short sample: '{short_sample[:50]}...'")
        result = embeddings.embed_query(short_sample)
        print(f"Short sample embedding successful, dimension: {len(result)}")

        # Try to embed a longer sample
        long_sample = text_sample[:500] if len(text_sample) > 500 else text_sample
        print(f"Embedding long sample (length {len(long_sample)})...")
        result2 = embeddings.embed_query(long_sample)
        print(f"Long sample embedding successful, dimension: {len(result2)}")

        return True
    except Exception as e:
        print(f"Embedding failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Test with 2017 SGML format
    html_path_2017 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html")
    if html_path_2017.exists():
        text_2017 = extract_text(html_path_2017)
        test_embedding(text_2017, "2017 SGML format")

    print("\n" + "="*50 + "\n")

    # Test with 2023 XBRL format
    html_path_2023 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    if html_path_2023.exists():
        text_2023 = extract_text(html_path_2023)
        test_embedding(text_2023, "2023 XBRL format")