"""
examples/batch_queries.py
=========================
Scrape multiple queries and combine results.

Run:
    python examples/batch_queries.py
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from google_scraper import scrape_batch, export_csv, export_json

# ── Batch queries ─────────────────────────────────────────────
queries = [
    "python web scraping tutorial",
    "python automation examples",
    "python lead generation",
]

print(f"Batch scraping {len(queries)} queries...")

results = scrape_batch(
    queries = queries,
    num     = 5,       # 5 results per query = 15 total
    verbose = True,
)

# ── Summary ───────────────────────────────────────────────────
print(f"\nTotal results : {len(results)}")
print(f"Unique domains: {len(set(r.domain for r in results))}")

# Top domains by frequency
from collections import Counter
top = Counter(r.domain for r in results).most_common(5)
print("\nTop domains:")
for domain, count in top:
    print(f"  {domain:<35} {count} results")

# ── Export both formats ───────────────────────────────────────
export_csv(results,  "batch_results.csv")
export_json(results, "batch_results.json")
