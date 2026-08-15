#!/usr/bin/env python3
"""Test the ChromaDB upsert process directly."""

from pathlib import Path
from sources.parsers import extract_text
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from config import CHROMA_DIR, CHUNK_SIZE, CHUNK_OVERLAP, COLLECTION_NAME, EMBEDDING_MODEL

def test_chromadb_upsert(text_sample, description, year=2023, ticker="AAPL"):
    print(f"Testing ChromaDB upsert for {description}...")
    print(f"Text sample length: {len(text_sample)}")

    try:
        # Step 1: Chunk the text
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = splitter.split_text(text_sample)
        print(f"Created {len(chunks)} chunks")

        # Step 2: Build Document objects with metadata
        documents = [
            Document(
                page_content=chunk,
                metadata={
                    "ticker": ticker.upper(),
                    "form_type": "10-K",
                    "fiscal_year": year,
                    "source_path": f"test_path_{year}",
                },
            )
            for chunk in chunks
        ]
        print(f"Created {len(documents)} Document objects")

        # Step 3: Embed and upsert to ChromaDB
        print(f"Initializing embedding model: {EMBEDDING_MODEL}")
        embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        print("Embedding model loaded successfully")

        print(f"Setting up ChromaDB at: {CHROMA_DIR}")
        print(f"Using collection name: {COLLECTION_NAME}")

        # Use a temporary collection for testing to avoid interfering with existing data
        test_collection_name = f"test_{COLLECTION_NAME}_{year}"

        print(f"Creating ChromaDB vectorstore...")
        vectorstore = Chroma.from_documents(
            documents=documents[:10],  # Just test with first 10 documents to avoid timeout
            embedding=embeddings,
            collection_name=test_collection_name,
            persist_directory=str(CHROMA_DIR),
        )
        print(f"ChromaDB upsert successful! Created vectorstore with {test_collection_name}")

        # Test querying the vectorstore
        print(f"Testing query on vectorstore...")
        results = vectorstore.similarity_search("test query", k=2)
        print(f"Query successful, returned {len(results)} results")

        return True
    except Exception as e:
        print(f"ChromaDB upsert failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    # Test with 2017 SGML format
    html_path_2017 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html")
    if html_path_2017.exists():
        text_2017 = extract_text(html_path_2017)
        test_chromadb_upsert(text_2017, "2017 SGML format", year=2017)

    print("\n" + "="*50 + "\n")

    # Test with 2023 XBRL format
    html_path_2023 = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    if html_path_2023.exists():
        text_2023 = extract_text(html_path_2023)
        test_chromadb_upsert(text_2023, "2023 XBRL format", year=2023)