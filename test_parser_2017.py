#!/usr/bin/env python3
"""Test the parser on the 2017 filing that worked."""

from pathlib import Path
from sources.parsers import extract_text

def test_parser_2017():
    # Test with AAPL 2017 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html")
    print(f"Testing parser on 2017: {html_path}")
    print(f"File exists: {html_path.exists()}")

    if html_path.exists():
        text = extract_text(html_path)
        print(f"Extracted {len(text)} characters")
        if len(text) > 0:
            print(f"First 500 chars: {text[:500]}")
        else:
            print("No text extracted!")

if __name__ == "__main__":
    test_parser_2017()