#!/usr/bin/env python3
"""Test the updated parser on both formats."""

from pathlib import Path
from sources.parsers import extract_text

def test_parser(format_name, html_path):
    print(f"Testing parser on {format_name}: {html_path}")
    print(f"File exists: {html_path.exists()}")

    if html_path.exists():
        text = extract_text(html_path)
        print(f"Extracted {len(text)} characters")
        if len(text) > 0:
            # Show first 500 ASCII chars to avoid Unicode issues
            ascii_preview = ''.join(c if ord(c) < 128 else '?' for c in text[:500])
            print(f"First 500 chars (ASCII): {ascii_preview}")
            if len(text) > 500:
                print("...")
        else:
            print("No text extracted!")
    print()

if __name__ == "__main__":
    # Test 2017 SGML format
    test_parser("2017 SGML", Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html"))

    # Test 2023 XBRL format
    test_parser("2023 XBRL", Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html"))