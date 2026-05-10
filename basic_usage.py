"""
examples/basic_usage.py
=======================
Minimal example — scrape Google results programmatically.

Run:
    python examples/basic_usage.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_scraper import scrape_google, export_csv

# ── Single query ──────────────────────────────────────────────
print("Scraping: 'python automation tools'")
print("-" * 40)

results = scrape_google(
    query   = "python automation tools",
    num     = 10,
    verbose = True,
)

print(f"\nFound {len(results)} results")
print(f"Top domain: {results[0].domain if results else 'n/a'}")

# ── Export ────────────────────────────────────────────────────
if results:
    export_csv(results, "example_results.csv")
    print("Saved to example_results.csv")
