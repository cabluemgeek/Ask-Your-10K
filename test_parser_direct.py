#!/usr/bin/env python3
"""Test the parser directly on both files."""

from pathlib import Path
from sources.parsers import extract_text

def test_parser_file(html_path, year):
    print(f"Testing parser on {year}: {html_path}")
    print(f"File exists: {html_path.exists()}")

    if html_path.exists():
        text = extract_text(html_path)
        print(f"Extracted {len(text)} characters")
        if len(text) > 0:
            # Show first 200 ASCII chars to avoid Unicode issues
            ascii_preview = ''.join(c if ord(c) < 128 else '?' for c in text[:200])
            print(f"First 200 chars (ASCII): {ascii_preview}")
            if len(text) > 200:
                ascii_preview2 = ''.join(c if ord(c) < 128 else '?' for c in text[200:400])
                print(f"Next 200 chars (ASCII): {ascii_preview2}")
        else:
            print("No text extracted!")
    print()

if __name__ == "__main__":
    # Test 2017 SGML format
    test_parser_file(Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html"), "2017")

    # Test 2023 XBRL format
    test_parser_file(Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html"), "2023")