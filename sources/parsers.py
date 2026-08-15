"""
HTML and PDF parsers for SEC filings.
Strips boilerplate, preserves Item headings (critical for citations).
"""
import re
from pathlib import Path
from typing import Union
from bs4 import BeautifulSoup
from pypdfium2 import PdfDocument


def _normalize_whitespace(text: str) -> str:
    """Collapse multiple spaces and newlines into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def parse_html(path: Union[str, Path]) -> str:
    """
    Parse HTML filing, strip boilerplate, preserve Item headings.
    Handles both regular HTML files and SGML/XBRL primary document formats.
    Removes: <script>, <style>, <noscript>, <nav>, <header>, <footer>, <form>, <svg>,
    inline XBRL metadata blocks (ix:header/ix:hidden), and any element hidden via
    display:none or the `hidden` attribute — these contain raw XBRL tag data, not
    human-readable filing text, and modern filings (2019+) embed them inline.
    Also deduplicates consecutive repeated text, since modern filings often wrap
    the same visible text in nested tags (e.g. a <span> inside a <div>, both
    tagged for inline XBRL), causing the same text to be extracted twice.
    Preserves: Item 1, Item 1A, Item 7, etc. (used later as citation anchors)
    Args:
        path: Path to .htm, .html, or SGML/XBRL primary document file
    Returns:
        Cleaned text with Item headings intact
    """
    html = Path(path).read_text(encoding="utf-8", errors="ignore")
    soup = BeautifulSoup(html, "lxml")

    # Remove boilerplate tags
    for tag in soup(["script", "style", "noscript", "nav", "header", "footer", "form", "svg"]):
        tag.decompose()

    # Remove inline XBRL metadata blocks (raw tagged financial facts, not
    # human-readable text — these live in ix:header/ix:hidden in modern filings)
    for tag in soup.find_all(["ix:header", "ix:hidden", "ix:references", "ix:resources"]):
        tag.decompose()

    # Remove any element explicitly hidden via inline style or the `hidden` attribute
    for tag in soup.find_all(style=re.compile(r"display\s*:\s*none", re.I)):
        tag.decompose()
    for tag in soup.find_all(attrs={"hidden": True}):
        tag.decompose()

    sections = []
    # Look for elements that are likely to contain content
    # Based on analysis of SEC filings, these tags commonly contain the main content
    content_tags = ["div", "td", "span", "p", "h1", "h2", "h3", "h4", "li", "th"]
    for element in soup.find_all(content_tags):
        # Only extract from leaf-level content tags — i.e. tags that don't
        # themselves contain another content tag. Modern filings nest tags
        # heavily (e.g. a <span> inside a <div>) for inline XBRL tagging,
        # so walking every matching tag captures the same visible text
        # multiple times: once from an outer wrapper, again from each
        # nested child. Skipping non-leaf tags means each piece of text
        # is captured exactly once, at its innermost level.
        if element.find(content_tags) is not None:
            continue
        text = _normalize_whitespace(element.get_text(" ", strip=True))
        if not text:
            continue
        # Preserve Item headings as section markers (citation anchors)
        if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", text, flags=re.I):
            sections.append(f"\n\n{text}")
        else:
            sections.append(text)

    # If we still haven't extracted meaningful text, fall back to getting all text
    # and manually inserting section markers for Item headings
    if not sections or len("\n".join(sections)) < 100:
        all_text = _normalize_whitespace(soup.get_text())
        if all_text:
            # Insert double newlines before Item headings for section markers
            sections = [f"\n\n{match.group()}" if re.search(r"\bItem\s+\d+[A-Z]?(\.\d+)?", match.group(), flags=re.I)
                       else match.group()
                       for match in re.finditer(r".*?(?=\bItem\s+\d+[A-Z]?(\.\d+)?|\Z)", all_text)]
            # Clean up empty sections and normalize
            sections = [sec.strip() for sec in sections if sec.strip()]
            if sections:
                return "\n\n".join(sections)

    # Deduplicate consecutive repeated sections. Nested tags around the same
    # visible text (common in inline-XBRL-tagged filings) cause find_all() to
    # extract identical text twice in a row — once from the outer tag, once
    # from the inner one. Only immediate duplicates are removed, so
    # legitimately repeated phrases elsewhere in the document are untouched.
    deduped = []
    for sec in sections:
        if not deduped or sec.strip() != deduped[-1].strip():
            deduped.append(sec)
    sections = deduped

    return "\n".join(sections)


def parse_pdf(path: Union[str, Path]) -> str:
    """
    Parse PDF filing, extract text page-by-page.
    Args:
        path: Path to .pdf file
    Returns:
        Extracted text
    """
    doc = PdfDocument(str(path))
    try:
        pages = [page.get_textpage().extract_text() or "" for page in doc]
    finally:
        doc.close()
    return "\n".join(pages)


def extract_text(path: Union[str, Path]) -> str:
    """
    Extract text from a filing (.htm, .html, or .pdf).
    Args:
        path: Path to filing file
    Returns:
        Cleaned text content
    Raises:
        ValueError: If file format is not supported
    """
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in {".htm", ".html"}:
        return parse_html(path)
    if suffix == ".pdf":
        return parse_pdf(path)
    raise ValueError(f"Unsupported filing format: {path.suffix}")