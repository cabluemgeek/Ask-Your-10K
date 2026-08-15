#!/usr/bin/env python3
"""Test the parser on a sample filing."""

from pathlib import Path
from sources.parsers import extract_text

def test_parser():
    # Test with AAPL 2023 primary document
    html_path = Path("data/sec-edgar-filings/AAPL/10-K/0000320193-25-000079/primary-document.html")
    print(f"Testing parser on: {html_path}")
    print(f"File exists: {html_path.exists()}")

    if html_path.exists():
        text = extract_text(html_path)
        print(f"Extracted {len(text)} characters")
        if len(text) > 0:
            print(f"First 500 chars: {text[:500]}")
        else:
            print("No text extracted!")

            # Let's debug what's happening
            print("\n--- Debugging parser ---")
            html = html_path.read_text(encoding="utf-8", errors="ignore")
            print(f"HTML length: {len(html)}")
            print(f"First 200 chars of HTML: {html[:200]}")

            from bs4 import BeautifulSoup
            import re

            soup = BeautifulSoup(html, "lxml")
            print(f"Soup title: {soup.title}")

            # Remove boilerplate tags
            for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "svg"]):
                tag.decompose()

            print("After removing boilerplate tags")

            sections = []
            for element in soup.find_all(["h1", "h2", "h3", "h4", "p", "li"]):
                text_content = element.get_text(" ", strip=True)
                text_content = re.sub(r"\s+", " ", text_content).strip()
                if not text_content:
                    continue
                print(f"Found element: {element.name} -> '{text_content[:100]}...'")

                # Preserve Item headings as section markers (citation anchors)
                if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", text_content, flags=re.I):
                    sections.append(f"\n\n{text_content}")
                else:
                    sections.append(text_content)

            result = "\n".join(sections)
            print(f"After processing, extracted {len(result)} characters")
            if len(result) > 0:
                print(f"First 500 chars of result: {result[:500]}")

if __name__ == "__main__":
    test_parser()