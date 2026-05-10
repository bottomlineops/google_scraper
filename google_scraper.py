"""
=============================================================================
PYTHON GOOGLE SCRAPER
Scrape Google search results — no API, no cost, no rate limits.
=============================================================================

As seen on @BotTomLineOps YouTube channel.

The problem:
    Google Search API costs $5 per 1000 requests.
    SerpAPI costs $50/month minimum.
    This script costs $0.

What it does:
    - Scrapes organic Google results (title, URL, snippet)
    - Rotates User-Agents and sends human headers
    - Adds random delay to avoid rate limiting
    - Exports results to CSV or JSON
    - Supports multiple queries in batch

Usage:
    python google_scraper.py "python automation"
    python google_scraper.py "python automation" --results 20
    python google_scraper.py "python automation" --export csv
    python google_scraper.py --batch queries.txt --export json

GitHub:  https://github.com/YOUR_USERNAME/python-google-scraper
Channel: https://youtube.com/@BotTomLineOps
License: MIT
=============================================================================
"""

import argparse
import csv
import json
import os
import random
import re
import time
from dataclasses import dataclass, asdict
from typing import List, Optional
from urllib.parse import quote_plus, urlparse, parse_qs

try:
    import requests
    from bs4 import BeautifulSoup
except ImportError as e:
    raise SystemExit(
        f"\n[ERROR] Missing dependency: {e}\n"
        "Run:  pip install requests beautifulsoup4\n"
    )

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

DEFAULT_RESULTS  = 10
MAX_RESULTS      = 100
REQUEST_TIMEOUT  = 15
DELAY_MIN        = 2.0   # longer than stealth_scraper — Google is stricter
DELAY_MAX        = 5.0
RETRIES          = 3

GOOGLE_URL = "https://www.google.com/search"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_5) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36 Edg/125.0.0.0",
]

# ---------------------------------------------------------------------------
# DATA MODEL
# ---------------------------------------------------------------------------

@dataclass
class SearchResult:
    """Single Google organic search result."""
    position: int
    title:    str
    url:      str
    domain:   str
    snippet:  str
    query:    str

    def display(self) -> str:
        return (
            f"  [{self.position:2d}] {self.title[:60]}\n"
            f"       {self.url[:70]}\n"
            f"       {self.snippet[:100]}\n"
        )


# ---------------------------------------------------------------------------
# HTTP LAYER
# ---------------------------------------------------------------------------

def _get_headers(referer: str = "https://www.google.com/") -> dict:
    """Human-like headers for Google requests."""
    return {
        "User-Agent":                random.choice(USER_AGENTS),
        "Accept":                    (
            "text/html,application/xhtml+xml,application/xml;"
            "q=0.9,image/avif,image/webp,*/*;q=0.8"
        ),
        "Accept-Language":           "en-US,en;q=0.9",
        "Accept-Encoding":           "gzip, deflate, br",
        "Referer":                   referer,
        "DNT":                       "1",
        "Connection":                "keep-alive",
        "Upgrade-Insecure-Requests": "1",
        "Sec-Fetch-Dest":            "document",
        "Sec-Fetch-Mode":            "navigate",
        "Sec-Fetch-Site":            "same-origin",
        "Sec-Fetch-User":            "?1",
    }


def _fetch_google(
    query:   str,
    start:   int = 0,
    num:     int = 10,
    lang:    str = "en",
    country: str = "us",
) -> Optional[str]:
    """
    Fetch a Google search results page.

    Args:
        query:   Search query string.
        start:   Result offset (0=first page, 10=second page...).
        num:     Results per page (max 10 for Google).
        lang:    Language code (en, it, de...).
        country: Country code for results (us, it, uk...).

    Returns:
        HTML string or None on failure.
    """
    params = {
        "q":    query,
        "start": start,
        "num":  min(num, 10),
        "hl":   lang,
        "gl":   country,
        "ie":   "UTF-8",
    }

    for attempt in range(1, RETRIES + 1):
        wait = random.uniform(DELAY_MIN, DELAY_MAX)
        print(f"  [wait] {wait:.1f}s before request (attempt {attempt}/{RETRIES})")
        time.sleep(wait)

        try:
            resp = requests.get(
                GOOGLE_URL,
                params=params,
                headers=_get_headers(),
                timeout=REQUEST_TIMEOUT,
            )

            if resp.status_code == 200:
                # Check if Google served a CAPTCHA
                if "captcha" in resp.url.lower() or "sorry" in resp.url.lower():
                    print("  [!] CAPTCHA detected — increase delay or use proxy")
                    return None
                return resp.text

            if resp.status_code == 429:
                wait_long = 30.0 * attempt
                print(f"  [429] Rate limited — waiting {wait_long:.0f}s")
                time.sleep(wait_long)
                continue

            print(f"  [!] Status {resp.status_code} on attempt {attempt}")

        except requests.exceptions.Timeout:
            print(f"  [timeout] Attempt {attempt}/{RETRIES}")
        except requests.exceptions.RequestException as exc:
            print(f"  [error] {exc}")
            return None

    return None


# ---------------------------------------------------------------------------
# PARSER
# ---------------------------------------------------------------------------

def _clean_url(raw_url: str) -> str:
    """
    Extract clean URL from Google's redirect wrapper.
    Google wraps URLs as /url?q=REAL_URL&... — we unwrap them.
    """
    if raw_url.startswith("/url?"):
        parsed = parse_qs(urlparse(raw_url).query)
        return parsed.get("q", [raw_url])[0]
    if raw_url.startswith("http"):
        return raw_url
    return ""


def _get_domain(url: str) -> str:
    """Extract bare domain from URL."""
    try:
        return urlparse(url).netloc.replace("www.", "").lower() or "unknown"
    except Exception:
        return "unknown"


def _is_organic(url: str) -> bool:
    """
    Filter out Google-internal and non-organic results.
    Skips maps, images, shopping, news, and Google own properties.
    """
    skip_domains = {
        "google.com", "google.co", "google.it",
        "youtube.com", "maps.google.com",
        "webcache.googleusercontent.com",
    }
    skip_paths = {"/search", "/maps", "/images", "/shopping"}

    if not url or not url.startswith("http"):
        return False

    domain = _get_domain(url)
    if any(domain.startswith(s) or domain.endswith(s) for s in skip_domains):
        return False

    parsed = urlparse(url)
    if any(parsed.path.startswith(p) for p in skip_paths):
        return False

    return True


def parse_results(
    html:     str,
    query:    str,
    start:    int = 0,
) -> List[SearchResult]:
    """
    Parse Google SERP HTML and extract organic results.

    Google's HTML structure changes frequently. This parser targets
    the most stable selectors and falls back gracefully.

    Args:
        html:  Raw HTML from Google search page.
        query: Original search query (stored in results).
        start: Offset used for position numbering.

    Returns:
        List of SearchResult objects.
    """
    soup    = BeautifulSoup(html, "html.parser")
    results = []
    pos     = start + 1

    # Primary selector: div.g contains each organic result
    for div in soup.select("div.g, div[data-sokoban-container]"):

        # Title
        title_tag = div.select_one("h3")
        if not title_tag:
            continue
        title = title_tag.get_text(strip=True)
        if not title:
            continue

        # URL — try multiple selectors
        url = ""
        for selector in ["a[href]", "cite"]:
            tag = div.select_one(selector)
            if tag:
                href = tag.get("href", "")
                url  = _clean_url(href)
                if url and _is_organic(url):
                    break

        if not _is_organic(url):
            continue

        # Snippet — try multiple selectors
        snippet = ""
        for selector in [
            "div[data-sncf]", ".VwiC3b", "span.aCOpRe",
            "div.IsZvec", ".yXK7lf", "div.s",
        ]:
            tag = div.select_one(selector)
            if tag:
                snippet = tag.get_text(separator=" ", strip=True)
                if snippet:
                    break

        # Clean snippet
        snippet = re.sub(r"\s+", " ", snippet).strip()
        snippet = snippet[:300] if len(snippet) > 300 else snippet

        results.append(SearchResult(
            position = pos,
            title    = title,
            url      = url,
            domain   = _get_domain(url),
            snippet  = snippet,
            query    = query,
        ))
        pos += 1

    return results


# ---------------------------------------------------------------------------
# MAIN API
# ---------------------------------------------------------------------------

def scrape_google(
    query:      str,
    num:        int   = DEFAULT_RESULTS,
    lang:       str   = "en",
    country:    str   = "us",
    verbose:    bool  = True,
) -> List[SearchResult]:
    """
    Scrape Google search results for a query.

    Automatically paginates if more than 10 results are requested.

    Args:
        query:   Search query string.
        num:     Number of results to retrieve (max 100).
        lang:    Language code for results.
        country: Country code for results.
        verbose: Print progress messages.

    Returns:
        List of SearchResult objects sorted by position.
    """
    num      = min(num, MAX_RESULTS)
    all_results: List[SearchResult] = []
    start    = 0
    page     = 1

    if verbose:
        print(f"\n[*] Query: \"{query}\"")
        print(f"[*] Requesting {num} results\n")

    while len(all_results) < num:
        batch = min(10, num - len(all_results))

        if verbose:
            print(f"[page {page}] Fetching results {start+1}–{start+batch}...")

        html = _fetch_google(query, start=start, num=batch,
                              lang=lang, country=country)

        if not html:
            if verbose:
                print("[!] Failed to fetch page — stopping")
            break

        page_results = parse_results(html, query=query, start=start)

        if not page_results:
            if verbose:
                print("[!] No results parsed on this page — stopping")
            break

        all_results.extend(page_results)

        if verbose:
            print(f"    Found {len(page_results)} results on this page")
            for r in page_results:
                print(r.display())

        start += 10
        page  += 1

        if len(all_results) >= num:
            break

    return all_results[:num]


def scrape_batch(
    queries:    List[str],
    num:        int  = DEFAULT_RESULTS,
    lang:       str  = "en",
    country:    str  = "us",
    verbose:    bool = True,
) -> List[SearchResult]:
    """
    Scrape multiple queries and return combined results.

    Args:
        queries: List of search query strings.
        num:     Results per query.
        lang:    Language code.
        country: Country code.
        verbose: Print progress.

    Returns:
        Combined list of SearchResult objects.
    """
    all_results = []
    for i, query in enumerate(queries, 1):
        if verbose:
            print(f"\n{'='*50}")
            print(f"Query {i}/{len(queries)}: {query}")
            print(f"{'='*50}")
        results = scrape_google(query, num=num, lang=lang,
                                country=country, verbose=verbose)
        all_results.extend(results)
        # Extra delay between queries
        if i < len(queries):
            wait = random.uniform(5.0, 10.0)
            if verbose:
                print(f"\n[*] Waiting {wait:.1f}s before next query...")
            time.sleep(wait)
    return all_results


# ---------------------------------------------------------------------------
# EXPORT
# ---------------------------------------------------------------------------

def export_csv(results: List[SearchResult], path: str) -> int:
    """Export results to CSV file."""
    if not results:
        return 0
    fields = ["position", "title", "url", "domain", "snippet", "query"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows([asdict(r) for r in results])
    print(f"\n[+] Exported {len(results)} results -> {path}")
    return len(results)


def export_json(results: List[SearchResult], path: str) -> int:
    """Export results to JSON file."""
    if not results:
        return 0
    with open(path, "w", encoding="utf-8") as fh:
        json.dump([asdict(r) for r in results], fh,
                  indent=2, ensure_ascii=False)
    print(f"\n[+] Exported {len(results)} results -> {path}")
    return len(results)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Python Google Scraper — no API, no cost",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  # Single query, 10 results
  python google_scraper.py "python automation"

  # 20 results exported to CSV
  python google_scraper.py "python automation" --results 20 --export csv

  # Batch mode from file
  python google_scraper.py --batch queries.txt --export json

  # Italian results
  python google_scraper.py "python tutorial" --lang it --country it

  # Quiet mode
  python google_scraper.py "python" --results 5 --quiet
        """,
    )
    parser.add_argument(
        "query", nargs="?", default=None,
        help="Search query"
    )
    parser.add_argument(
        "--batch",
        help="Text file with one query per line"
    )
    parser.add_argument(
        "--results", type=int, default=DEFAULT_RESULTS,
        help=f"Number of results per query (default: {DEFAULT_RESULTS}, max: {MAX_RESULTS})"
    )
    parser.add_argument(
        "--export", choices=["csv", "json", "both"], default=None,
        help="Export format"
    )
    parser.add_argument(
        "--output", default="google_results",
        help="Output filename without extension (default: google_results)"
    )
    parser.add_argument(
        "--lang", default="en",
        help="Language code for results (default: en)"
    )
    parser.add_argument(
        "--country", default="us",
        help="Country code for results (default: us)"
    )
    parser.add_argument(
        "--quiet", action="store_true",
        help="Suppress progress output"
    )
    return parser


def main() -> None:
    parser = _build_parser()
    args   = parser.parse_args()

    verbose = not args.quiet

    # Determine queries
    if args.batch:
        try:
            with open(args.batch, encoding="utf-8") as fh:
                queries = [
                    line.strip() for line in fh
                    if line.strip() and not line.startswith("#")
                ]
        except FileNotFoundError:
            raise SystemExit(f"[ERROR] Batch file not found: {args.batch}")
        if not queries:
            raise SystemExit("[ERROR] No queries found in batch file")
        results = scrape_batch(
            queries, num=args.results,
            lang=args.lang, country=args.country, verbose=verbose,
        )
    elif args.query:
        results = scrape_google(
            args.query, num=args.results,
            lang=args.lang, country=args.country, verbose=verbose,
        )
    else:
        parser.print_help()
        return

    # Summary
    if results:
        print(f"\n{'='*52}")
        print(f"  Total results collected : {len(results)}")
        print(f"  Unique domains          : {len(set(r.domain for r in results))}")
        print(f"  Cost                    : $0.00")
        print(f"{'='*52}\n")

    # Export
    if args.export in ("csv", "both"):
        export_csv(results, f"{args.output}.csv")
    if args.export in ("json", "both"):
        export_json(results, f"{args.output}.json")

    if not args.export and results:
        print(f"[*] Tip: add --export csv to save results to file\n")


if __name__ == "__main__":
    main()
