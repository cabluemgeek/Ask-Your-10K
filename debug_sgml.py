#!/usr/bin/env python3
"""Debug how BeautifulSoup handles the SGML format."""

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

def debug_sgml():
    # Test with AAPL 2017 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-17-000070/primary-document.html")
    safe_print(f"Testing SGML handling in: {html_path}")

    if html_path.exists():
        html = html_path.read_text(encoding="utf-8", errors="ignore")
        safe_print(f"HTML length: {len(html)}")
        safe_print(f"First 200 chars: {repr(html[:200])}")

        # Parse with BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        safe_print(f"Soup title: {soup.title}")

        # Get all text
        all_text = soup.get_text()
        safe_print(f"All text length: {len(all_text)}")
        if len(all_text) > 0:
            preview = all_text[:500]
            safe_print(f"First 500 chars of all text: {repr(preview)}")

        # Try the parser's approach: remove boilerplate tags
        for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "svg"]):
            tag.decompose()

        safe_print("After removing boilerplate tags")

        # Look for h1, h2, h3, h4, p, li elements
        sections = []
        for element in soup.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
            text = element.get_text(" ", strip=True)
            text = re.sub(r"\s+", " ", text).strip()
            if not text:
                continue
            safe_print(f"Found element: {element.name} -> {repr(text[:100])}")

            # Preserve Item headings as section markers (citation anchors)
            if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", text, flags=re.I):
                sections.append(f"\n\n{text}")
            else:
                sections.append(text)

        result = "\n".join(sections)
        safe_print(f"After processing, extracted {len(result)} characters")
        if len(result) > 0:
            preview = result[:500]
            safe_print(f"First 500 chars of result: {repr(preview)}")
        else:
            safe_print("Still no text extracted!")

            # Let's see what elements we DO find
            safe_print("\n--- What elements do we find after boilerplate removal? ---")
            all_elements = soup.find_all(True)
            tag_counts = {}
            for element in all_elements:
                tag_name = element.name
                tag_counts[tag_name] = tag_counts.get(tag_name, 0) + 1

            safe_print("Top 20 tags by count:")
            for tag, count in sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)[:20]:
                safe_print(f"  {tag}: {count}")

if __name__ == "__main__":
    debug_sgml()