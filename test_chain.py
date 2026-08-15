"""Quick manual smoke test for chain.py -- run with: python test_chain.py

Prereqs:
  - ollama serve running
  - AAPL FY2024 ingested (or change the ticker/year below)
  - pip install langchain-ollama (if not already in the venv)

Note: this is a manual smoke test, not part of the pytest suite. The pytest
tests live in tests/test_parsers.py and the eval lives in eval/run_eval.py.
"""
from chain import answer_with_sources


def _show(label, text):
    print(f"--- {label} ---")
    print(text)
    print()


if __name__ == "__main__":
    # In-context question
    result = answer_with_sources(
        "What was Apple's revenue in FY2024?",
        ticker="AAPL",
        fiscal_year=2024,
    )
    _show("In-context question (AAPL FY2024)", result["answer"])
    print(f"   ({len(result['sources'])} source chunks retrieved)")
    print()

    # Out-of-context question (no ingestion for this ticker) -> should refuse
    result = answer_with_sources(
        "What is the weather today?",
        ticker="AAPL",
        fiscal_year=2024,
    )
    _show("Out-of-context question (should refuse, not fabricate)", result["answer"])
