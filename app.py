"""
Streamlit UI: sidebar controls, main chat, retrieved sources expander.
"""

import streamlit as st
from pathlib import Path

from chain import answer_with_sources
from ingest import ingest_filing
from retriever import count_for, get_retriever

st.set_page_config(page_title="Ask Your 10-K", page_icon="📈", layout="wide")

# ============================================================================
# SIDEBAR
# ============================================================================
st.sidebar.title("Ask Your 10-K")
st.sidebar.caption("Query SEC filings with grounded, cited answers.")

# Ticker input
ticker = st.sidebar.text_input(
    "Ticker",
    value="AAPL",
    placeholder="e.g., AAPL, MSFT, NVDA",
    help="Enter stock ticker",
)

# Form type selector
form_type = st.sidebar.selectbox(
    "Form type",
    ["10-K", "10-Q"],
    help="Annual (10-K) or quarterly (10-Q) filing",
)

# Download filings since (year range)
st.sidebar.markdown("##### Download filings since")
download_year = st.sidebar.number_input(
    "Year",
    min_value=2015,
    max_value=2025,
    value=2024,
    step=1,
    help="SEC EDGAR will download the most recent filing for this year",
)

# Query fiscal year (All years or specific)
st.sidebar.markdown("##### Query fiscal year")
query_year_option = st.sidebar.selectbox(
    "Filter results by year",
    ["All years", "Specific year"],
    help="Retrieve chunks from all ingested filings, or filter by year",
)
query_year = None
if query_year_option == "Specific year":
    query_year = st.sidebar.number_input(
        "Fiscal year",
        min_value=2015,
        max_value=2025,
        value=2024,
        step=1,
    )

# Ingest button (single filing)
if st.sidebar.button("Ingest / re-ingest this filing", use_container_width=True):
    with st.spinner(f"Downloading and ingesting {ticker} {form_type} FY{download_year}..."):
        try:
            ingest_filing(ticker=ticker, form=form_type, year=download_year)
            st.sidebar.success(f"✓ Ingested {ticker} {form_type} FY{download_year}")
        except Exception as e:
            st.sidebar.error(f"Failed to ingest: {str(e)[:200]}")

# Batch ingest (local files only, no SEC calls)
BATCH_TICKERS = ["AAPL", "MSFT", "NVDA", "META", "TSLA"]
BATCH_YEARS = list(range(2020, 2026))
if st.sidebar.button(
    f"Batch ingest 5 tickers × FY{BATCH_YEARS[0]}–{BATCH_YEARS[-1]}",
    use_container_width=True,
):
    import re
    progress = st.sidebar.progress(0.0, text="Starting batch ingest…")
    status = st.sidebar.empty()
    n_jobs = len(BATCH_TICKERS) * len(BATCH_YEARS)
    done = 0
    failed = []
    for t in BATCH_TICKERS:
        for y in BATCH_YEARS:
            base = Path(f"data/sec-edgar-filings/{t}/10-K")
            src = None
            if base.exists():
                cands = []
                for acc in base.iterdir():
                    if not acc.is_dir():
                        continue
                    m = re.match(r"\d{10}-(\d{2})-", acc.name)
                    if m and 2000 + int(m.group(1)) == y and (acc / "primary-document.html").exists():
                        cands.append((acc.name, acc / "primary-document.html"))
                if cands:
                    cands.sort(key=lambda x: x[0])
                    src = str(cands[-1][1])
            if not src:
                status.warning(f"No local file for {t} FY{y}, skipping")
                done += 1
                progress.progress(done / n_jobs, text=f"Skipped {t} FY{y}")
                continue
            try:
                status.info(f"Ingesting {t} FY{y}…")
                ingest_filing(ticker=t, form="10-K", year=y, source_file=src)
            except Exception as exc:
                failed.append((t, y, str(exc)[:120]))
            done += 1
            progress.progress(done / n_jobs, text=f"{done}/{n_jobs}: {t} FY{y}")
    progress.empty()
    if failed:
        status.error(f"Done with {len(failed)} failures: {failed}")
    else:
        status.success(f"✓ Batch ingest complete: {n_jobs} filings")

# Show chunk count for this filter (uses a real count, not a similarity search)
try:
    chunk_count = count_for(ticker=ticker, year=query_year)
except Exception:
    chunk_count = 0

st.sidebar.markdown(f"**Chunks for this filter:** {chunk_count}")

# ============================================================================
# MAIN CONTENT
# ============================================================================
st.title("Ask Your 10-K")
st.markdown(
    "Answers are grounded in the retrieved excerpts only. "
    "Every factual claim is followed by a citation like **[1]** that maps to a source chunk below."
)

# Empty state: no filings ingested yet
if chunk_count == 0:
    st.info(
    "📂 **No chunks found for this filter yet.** \n\n"
    "Click **Ingest / re-ingest this filing** in the sidebar to download and index a 10-K. "
    "First ingest takes 2–3 minutes."
    )
else:
    # Chat interface
    question = st.chat_input("Ask about the filing")

    if question:
        with st.spinner("Retrieving and generating answer..."):
            result = answer_with_sources(
                question,
                ticker=ticker,
                form_type=form_type,
                fiscal_year=query_year,
            )
        answer_text = result["answer"]
        docs = result["sources"]

        # Display answer
        st.markdown(answer_text)

        # Retrieved sources expander
        with st.expander(f"📄 Retrieved sources ({len(docs)} chunks)", expanded=True):
            for idx, src in enumerate(docs, start=1):
                meta = src.get("metadata", {}) if isinstance(src, dict) else getattr(src, "metadata", {})
                ticker_meta = meta.get("ticker", "N/A")
                form_meta = meta.get("form_type", "N/A")
                year_meta = meta.get("fiscal_year", "N/A")
                item_meta = meta.get("item", "")

                caption = f"**[{idx}]** {ticker_meta} · {form_meta} · FY{year_meta}"
                if item_meta:
                    caption += f" · {item_meta}"
                st.markdown(caption)

                page_content = (
                    src.get("page_content", "")
                    if isinstance(src, dict)
                    else getattr(src, "page_content", "")
                )
                with st.expander(f"View excerpt", expanded=False):
                    excerpt = page_content[:800]
                    if len(page_content) > 800:
                        excerpt += "..."
                    st.text(excerpt)
