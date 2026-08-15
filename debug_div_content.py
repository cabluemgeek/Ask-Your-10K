#!/usr/bin/env python3
"""Debug what's actually in the div tags."""

from pathlib import Path
from bs4 import BeautifulSoup
import re

def debug_div_content():
    # Test with AAPL 2023 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    print(f"Testing div content in: {html_path}")

    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        soup = BeautifulSoup(html, "lxml")

        # Remove boilerplate tags first
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "svg"]):
            tag.decompose()

        # Look at some div tags to see what they contain
        divs = soup.find_all('div')
        print(f"Found {len(divs)} div tags after removing boilerplate")

        # Look at first 10 divs that have substantial text content
        count = 0
        for i, div in enumerate(divs[:50]):  # Check first 50 divs
            text = div.get_text(" ", strip=True)
            text = re.sub(r"\s+", " ", text).strip()
            if len(text) > 50:  # Only show divs with substantial text
                print(f"\nDiv {i} ({len(text)} chars): {text[:200]}...")
                count += 1
                if count >= 10:
                    break

        # Also look for Item headings in the divs
        print(f"\n--- Looking for Item headings in div tags ---")
        item_count = 0
        for i, div in enumerate(divs[:100]):
            text = div.get_text(" ", strip=True)
            text = re.sub(r"\s+", " ", text).strip()
            if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", text, flags=re.I):
                print(f"Item heading in div {i}: {text[:150]}...")
                item_count += 1
                if item_count >= 5:
                    break

if __name__ == "__main__":
    debug_div_content()