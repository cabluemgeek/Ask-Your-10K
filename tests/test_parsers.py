"""Tests for HTML and PDF parsers."""

from pathlib import Path

import pytest

from sources.parsers import parse_html


def test_parse_html_preserves_item_headings(tmp_path):
    """Verify Item headings are preserved in parsed text."""
    html = """
    <html>
      <body>
        <h2>Item 1. Business</h2>
        <p>Apple designs and sells innovative products.</p>
        <h2>Item 1A. Risk Factors</h2>
        <p>The company faces supply-chain risks.</p>
        <h2>Item 7. Management's Discussion and Analysis</h2>
        <p>Revenue grew year-over-year.</p>
      </body>
    </html>
    """
    path = tmp_path / "filing.htm"
    path.write_text(html, encoding="utf-8")

    text = parse_html(path)

    # Assertions: Item headings must be present
    assert "Item 1. Business" in text
    assert "Item 1A. Risk Factors" in text
    assert "Item 7." in text
    assert "Apple designs" in text
    assert "Revenue grew" in text


def test_parse_html_removes_boilerplate(tmp_path):
    """Verify boilerplate tags (<nav>, <footer>, <script>) are stripped."""
    html = """
    <html>
      <head><script>alert('hi');</script></head>
      <body>
        <nav>Navigation Links</nav>
        <h1>Item 1. Business</h1>
        <p>Main content here.</p>
        <footer>© 2024 Company</footer>
      </body>
    </html>
    """
    path = tmp_path / "filing.htm"
    path.write_text(html, encoding="utf-8")

    text = parse_html(path)

    # Assertions: boilerplate absent, content present
    assert "alert" not in text
    assert "Navigation" not in text
    assert "© 2024" not in text
    assert "Main content" in text
    assert "Item 1" in text