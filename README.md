# Ask Your 10-K

A local, citation-grounded RAG (Retrieval-Augmented Generation) assistant for SEC 10-K filings. Ask a question in plain English about a company's financials, risks, or disclosures, and get an answer sourced to the exact filing and section it came from — not a hallucinated summary.

Built as a finance × GenAI portfolio project: it demonstrates the full RAG stack (embeddings, vector search, retrieval, prompt engineering, grounded generation) applied to real financial documents where **verifiability matters more than fluency**.

## Why this exists ?

Generic chatbots will confidently answer financial questions with numbers they made up. This project takes the opposite approach: every factual claim in an answer must be tied to a citation `[n]` that maps to a real, retrieved excerpt from an actual SEC filing. If the answer isn't in the filings that were ingested, the assistant says so instead of guessing.

## What it does

- Downloads real 10-K filings directly from SEC EDGAR for any ticker
- Parses the filing's structure (Item 1. Business, Item 1A. Risk Factors, Item 7. MD&A, etc.) so citations point to a specific section, not just "somewhere in a 900-page document"
- Chunks and embeds the text locally (Hugging Face sentence-transformers — no API key required)
- Stores everything in a persistent local vector database (ChromaDB)
- Answers questions using a local LLM (Ollama, `llama3.2`) — no data leaves your machine, no API costs
- Lets you filter by ticker, form type, and fiscal year, and ingest multiple years of history for the same company
- Currently ingested and eval-tested across 7 tickers spanning different filer profiles and sizes: AAPL, MSFT, NVDA, META, TSLA, AAL, ABVC
- Shows the exact source excerpt behind every citation in the UI, so you can verify the answer yourself

## Tech stack

| Layer | Tool |
|---|---|
| UI | Streamlit |
| LLM | Ollama (`llama3.2`), via LangChain |
| Embeddings | `sentence-transformers/all-MiniLM-L6-v2`, local (Hugging Face) |
| Vector store | ChromaDB (persistent, local) |
| Filing source | SEC EDGAR (`sec-edgar-downloader`) |
| Parsing | BeautifulSoup + lxml, custom section-detection logic |
| Orchestration | LangChain (retriever, prompt templates, chunking) |

## Screenshot

*(add a screenshot of the chat UI here once you have one — e.g. `![screenshot](docs/screenshot.png)`)*

## How to run it locally

```bash
# 1. Clone and set up the environment
git clone <https://github.com/cabluemgeek/Ask-Your-10K>
cd ask-your-10-k
python -m venv venv
source venv/Scripts/activate   # Windows Git Bash; use venv/bin/activate on macOS/Linux
pip install -r requirements.txt

# 2. Set up Ollama (local LLM, free)
ollama pull llama3.2

# 3. Configure your .env
# Copy .env.example to .env and set SEC_USER_AGENT to your own name + email
# (SEC EDGAR requires this — see https://www.sec.gov/os/webmaster-faq#developers)

# 4. Ingest a filing (first run downloads + embeds, takes a few minutes)
python ingest.py --ticker AAPL --form 10-K --year 2015

# 5. Launch the app
streamlit run app.py
```

Then open the local URL Streamlit prints, pick a ticker/year in the sidebar, and start asking questions.

## Evaluation

A hand-written eval set (`eval/eval_questions.py`, 18 cases) checks the pipeline systematically rather than anecdotally — verifying that answers are properly cited, that fiscal-year filtering actually returns chunks from the right year, that cross-ticker isolation genuinely works (a query filtered to one company never returns another company's data), and that out-of-scope questions (weather, other companies, live stock prices) are correctly refused rather than fabricated.

```bash
python -m eval.run_eval
```

This writes a scored report to `eval/results.md`. Current score: **18/18 (100%)**.

### A real bug found and fixed along the way

Early in multi-company testing, the parser's HTML walk visited every `div`, `span`, and `td` element independently — but these tags nest inside each other constantly in real filing HTML (e.g. `<td><div><span>245,122</span></div></td>`). Since an outer tag's extracted text already includes its children's text, this caused every number in financial-statement tables to be captured 2-3x (`"Total revenue Total revenue Total revenue 245,122 245,122 245,122..."`). It didn't just bloat storage — it measurably hurt retrieval ranking on numeric questions, since the noisy, repetitive text diluted embedding quality for the chunks that mattered most.

The fix: skip any element that itself contains a nested text-bearing tag, so only the innermost (leaf) element's text gets captured. After fixing it and re-ingesting, chunk sizes dropped by roughly 3x as expected (pure duplication removed, no real content lost — verified by re-checking section counts and total character counts stayed proportionate), and the eval score — which had been unstable in the high-70s to low-80s depending on retrieval depth — became a stable 100%, alongside a moderate `RETRIEVAL_K` increase (6 → 12) to compensate for the now-smaller, denser chunks.

## Limitations (read before trusting an answer)

- **Model size:** running on `llama3.2` locally (not GPT-4-class) for cost/privacy reasons, not a frontier model. The eval suite currently scores 100% (18/18), but on a small, hand-written case set — it's a systematic sanity check, not a guarantee of correctness on arbitrary questions. Always check the "Sources" panel yourself rather than trusting the prose alone; this is a UX safeguard, not a formality.
- **Citation reliability:** `llama3.2` doesn't always follow the "always cite" instruction on its own, even with an explicit system-prompt rule. `chain.py` includes a fallback (`_ensure_citation`) that appends a reference to the top-ranked retrieved chunk if the model's answer has real content but no citation marker — this keeps every non-refusal answer traceable to a source, but it means an occasional `[1]` reflects an automatic fallback rather than the model's own explicit citation choice.
- **Numerical reasoning:** local models are weaker than frontier models at multi-step arithmetic (e.g., computing a ratio across two cited figures). Treat computed/derived numbers with extra scrutiny; verbatim figures from the filing are more reliable.
- **Coverage:** only 10-K filings for the years you've explicitly ingested are searchable. A question about a year you haven't ingested will (correctly) be refused, not guessed. Some older filings (pre-XBRL or with unusual cover-page formatting) fail fiscal-year detection and are skipped during ingestion rather than silently mis-tagged.
- **Cross-company comparison:** the retriever filters by ticker, so comparing two companies in one question isn't currently supported — ask about each separately.
- **Not investment advice:** this is a document Q&A tool, not a financial advisor. Always verify figures against the primary source (the citation panel links to the exact filing).

## Project structure

```
.
├── app.py              # Streamlit UI
├── ingest.py            # CLI: download → parse → chunk → embed → store
├── retriever.py          # Vector search with metadata filtering
├── chain.py              # Prompt + LLM call, builds cited answers
├── store.py               # Shared Chroma vector store access
├── config.py               # Central config (paths, model names, chunk size)
├── sources/
│   ├── sec_client.py        # SEC EDGAR download wrapper
│   └── parsers.py            # HTML → structured, section-aware text
├── eval/
│   ├── eval_questions.py      # Hand-written test cases
│   └── run_eval.py             # Automated scoring + report
└── requirements.txt
```
