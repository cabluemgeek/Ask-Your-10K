"""
SEC EDGAR client wrapper.
Downloads 10-K / 10-Q filings and caches them locally.
"""

from pathlib import Path
from typing import Optional

from sec_edgar_downloader import Downloader

from config import DATA_DIR, USER_AGENT


def download_filing(
    ticker: str,
    form: str,
    year: int,
    data_dir: Optional[Path] = None,
) -> Path:
    """
    Download a filing from SEC EDGAR and return the directory.

    Args:
        ticker: Stock ticker, e.g., "AAPL"
        form: Form type, e.g., "10-K" or "10-Q"
        year: Fiscal year as integer, e.g., 2024
        data_dir: Override default data directory (optional)

    Returns:
        Path to the directory containing the downloaded filing(s)

    Raises:
        Exception: If the SEC request fails
    """
    base_dir = data_dir or DATA_DIR
    output_dir = base_dir / ticker.upper() / form.upper() / str(year)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Extract email from USER_AGENT string (format: "Name email")
    email = USER_AGENT.split()[-1] if USER_AGENT else "research@example.com"

    # Downloader(company_name, email_address, download_folder)
    downloader = Downloader(ticker, email, str(output_dir))

    # get(form, ticker_or_cik, limit=1) — get the most recent 1 filing
    # FIX: download_details=True is required to also save the clean,
    # parsed primary-document.html alongside full-submission.txt.
    # Without it, sec-edgar-downloader only saves the raw SGML submission
    # text file, which ingest.py's .htm/.html/.pdf search can never match.
    downloader.get(form, ticker, limit=1, download_details=True)

    return output_dir