#!/usr/bin/env python3
"""Debug what tags are present in the XBRL document."""

from pathlib import Path
from bs4 import BeautifulSoup
import re

def debug_tags():
    # Test with AAPL 2023 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    print(f"Testing tags in: {html_path}")

    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        print(f"HTML length: {len(html)}")

        # Try parsing with different features
        print("\n--- Trying with features='html' ---")
        soup = BeautifulSoup(html, "lxml")
        tags = set()
        for tag in soup.find_all(True):
            tags.add(tag.name)
        print(f"Unique tags found (first 20): {sorted(list(tags))[:20]}")

        print("\n--- Trying with features='xml' ---")
        soup_xml = BeautifulSoup(html, "xml")
        tags_xml = set()
        for tag in soup_xml.find_all(True):
            tags_xml.add(tag.name)
        print(f"Unique XML tags found (first 20): {sorted(list(tags_xml))[:20]}")

        # Let's look for some specific patterns that might contain the content
        print("\n--- Looking for potential content containers ---")
        # Look for divs, spans, tables which might contain the actual content
        divs = soup.find_all('div')
        print(f"Found {len(divs)} div tags")
        if len(divs) > 0:
            print(f"First div content preview: {str(divs[0])[:200]}")

        spans = soup.find_all('span')
        print(f"Found {len(spans)} span tags")
        if len(spans) > 0:
            print(f"First span content preview: {str(spans[0])[:200]}")

        tables = soup.find_all('table')
        print(f"Found {len(tables)} table tags")
        if len(tables) > 0:
            print(f"First table content preview: {str(tables[0])[:200]}")

if __name__ == "__main__":
    debug_tags()