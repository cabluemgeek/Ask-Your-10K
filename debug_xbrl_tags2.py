#!/usr/bin/env python3
"""Debug what standard HTML tags are in the XBRL document (no colon)."""

from pathlib import Path
from bs4 import BeautifulSoup
import re

def safe_print(text):
    """Safely print text by replacing problematic Unicode characters."""
    if isinstance(text, bytes):
        text = text.decode('utf-8', errors='replace')
    # Replace Unicode characters that can't be displayed in Windows console
    cleaned = ''.join(c if ord(c) < 65536 and not (0x2600 <= ord(c) <= 0x26FF) else '?' for c in text)
    print(cleaned)

def debug_xbrl_standard_tags():
    # Test with AAPL 2023 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    safe_print(f"Testing standard tags in XBRL: {html_path}")

    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        safe_print(f"HTML length: {len(html)}")

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html, "lxml")

        # Remove boilerplate tags
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "svg"]):
            tag.decompose()

        # Get all tags and separate those with and without colons
        all_elements = soup.find_all(True)
        standard_tags = {}
        xbrl_tags = {}

        for element in all_elements:
            tag_name = element.name
            if ':' in tag_name:
                xbrl_tags[tag_name] = xbrl_tags.get(tag_name, 0) + 1
            else:
                standard_tags[tag_name] = standard_tags.get(tag_name, 0) + 1

        safe_print("Standard HTML tags (no colon) - Top 20:")
        for tag, count in sorted(standard_tags.items(), key=lambda x: x[1], reverse=True)[:20]:
            safe_print(f"  {tag}: {count}")

        safe_print("\nXBRL tags (with colon) - Top 20:")
        for tag, count in sorted(xbrl_tags.items(), key=lambda x: x[1], reverse=True)[:20]:
            safe_print(f"  {tag}: {count}")

        # Now let's see what text we get from standard HTML tags only
        safe_print("\n--- Extracting text from standard HTML tags only ---")
        sections = []
        for element in soup.find_all(list(standard_tags.keys())):
            text = element.get_text(" ", strip=True)
            text = re.sub(r"\s+", " ", text).strip()
            if not text:
                continue

            # Preserve Item headings as section markers (citation anchors)
            if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", text, flags=re.I):
                sections.append(f"\n\n{text}")
            else:
                sections.append(text)

        result = "\n".join(sections)
        safe_print(f"Extracted {len(result)} characters from standard tags")
        if len(result) > 0:
            # Show first 500 ASCII chars
            ascii_preview = ''.join(c if ord(c) < 128 else '?' for c in result[:500])
            safe_print(f"First 500 chars (ASCII): {ascii_preview}")
        else:
            safe_print("No text extracted from standard tags")

if __name__ == "__main__":
    debug_xbrl_standard_tags()