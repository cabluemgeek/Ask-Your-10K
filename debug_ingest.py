#!/usr/bin/env python3
"""Debug script to test the ingest logic."""

from pathlib import Path
from sources.sec_client import download_filing

def debug_ingest(ticker: str, form: str, year: int):
    print(f"[debug] Downloading {form} for {ticker} FY{year}...")
    downloaded_dir = download_filing(ticker=ticker, form=form, year=year)
    print(f"[debug] Downloaded to: {downloaded_dir}")
    print(f"[debug] Contents of downloaded_dir:")
    for item in downloaded_dir.iterdir():
        print(f"  {item.name} ({'dir' if item.is_dir() else 'file'})")

    # Look for accession number directory in the downloaded ticker/form/year/sec-edgar-filings structure
    sec_edgar_dir = downloaded_dir / "sec-edgar-filings"
    if not sec_edgar_dir.exists():
        print(f"[debug] sec-edgar-filings directory not found in {downloaded_dir}")
        # Fall back to looking for .htm/.html/.pdf in downloaded_dir
        print(f"[debug] Falling back to search in downloaded_dir...")
        for candidate in sorted(downloaded_dir.rglob("*")):
            if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
                print(f"[debug] Found fallback file: {candidate}")
                return candidate
        print(f"[debug] No filing found")
        return None

    print(f"[debug] Contents of sec-edgar-filings dir:")
    for item in sec_edgar_dir.iterdir():
        print(f"  {item.name} ({'dir' if item.is_dir() else 'file'})")

    # Look for ticker directory inside sec-edgar-filings
    ticker_dir = sec_edgar_dir / ticker.upper()
    if not ticker_dir.exists():
        print(f"[debug] Ticker directory {ticker_dir} not found")
        # Fall back to looking for .htm/.html/.pdf in downloaded_dir
        print(f"[debug] Falling back to search in downloaded_dir...")
        for candidate in sorted(downloaded_dir.rglob("*")):
            if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
                print(f"[debug] Found fallback file: {candidate}")
                return candidate
        print(f"[debug] No filing found")
        return None

    print(f"[debug] Contents of ticker dir:")
    for item in ticker_dir.iterdir():
        print(f"  {item.name} ({'dir' if item.is_dir() else 'file'})")

    # Look for form directory inside ticker directory
    form_dir = ticker_dir / form.upper()
    if not form_dir.exists():
        print(f"[debug] Form directory {form_dir} not found")
        # Fall back to looking for .htm/.html/.pdf in downloaded_dir
        print(f"[debug] Falling back to search in downloaded_dir...")
        for candidate in sorted(downloaded_dir.rglob("*")):
            if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
                print(f"[debug] Found fallback file: {candidate}")
                return candidate
        print(f"[debug] No filing found")
        return None

    print(f"[debug] Contents of form dir:")
    for item in form_dir.iterdir():
        print(f"  {item.name} ({'dir' if item.is_dir() else 'file'})")

    # Look for accession number directories inside form directory
    accession_dirs = [item for item in form_dir.iterdir() if item.is_dir()]
    print(f"[debug] Found accession directories: {[d.name for d in accession_dirs]}")

    for accession_dir in accession_dirs:
        print(f"[debug] Checking accession dir: {accession_dir.name}")
        # Construct path to primary-document.html in the MAIN sec-edgar-filings directory
        primary_doc_path = Path("data") / "sec-edgar-filings" / ticker.upper() / form.upper() / accession_dir.name / "primary-document.html"
        print(f"[debug] Checking path: {primary_doc_path}")
        print(f"[debug] Path exists: {primary_doc_path.exists()}")
        if primary_doc_path.exists():
            print(f"[debug] Found primary document at: {primary_doc_path}")
            return primary_doc_path

    # If not found in sec-edgar-filings, fall back to looking for .htm/.html/.pdf in downloaded_dir
    print(f"[debug] Falling back to search in downloaded_dir...")
    for candidate in sorted(downloaded_dir.rglob("*")):
        if candidate.is_file() and candidate.suffix.lower() in {".htm", ".html", ".pdf"}:
            print(f"[debug] Found fallback file: {candidate}")
            return candidate

    print(f"[debug] No filing found")
    return None

if __name__ == "__main__":
    import sys
    ticker = sys.argv[1] if len(sys.argv) > 1 else "AAPL"
    year = int(sys.argv[2]) if len(sys.argv) > 2 else 2023
    form = sys.argv[3] if len(sys.argv) > 3 else "10-K"

    result = debug_ingest(ticker, form, year)
    if result:
        print(f"[result] Success: {result}")
    else:
        print(f"[result] Failed to find filing")