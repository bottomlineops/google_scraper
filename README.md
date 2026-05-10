# Python Google Scraper

**Scrape Google search results — no API key, no cost, no rate limits.**  
As seen on [@BotTomLineOps](https://youtube.com/@BotTomLineOps).

---

## The problem

```python
# Google Search API
# $5 per 1,000 requests
# SerpAPI: $50/month minimum
# Bright Data SERP: $3/1,000 requests

# This script: $0
```

---

## Quick start

```bash
pip install requests beautifulsoup4
git clone https://github.com/YOUR_USERNAME/python-google-scraper
cd python-google-scraper

# Single query
python google_scraper.py "python automation"

# 20 results, export CSV
python google_scraper.py "python automation" --results 20 --export csv

# Batch mode
python google_scraper.py --batch queries.txt --export json
```

---

## Demo output

```
[*] Query: "python automation tools"
[*] Requesting 10 results

[page 1] Fetching results 1–10...
  [wait] 3.2s before request

  [ 1] Real Python — Python Automation Tutorials
       https://realpython.com/python-automation
       Learn to automate tasks with Python. From file management...

  [ 2] Towards Data Science — 10 Python Automation Scripts
       https://towardsdatascience.com/python-automation
       These scripts will save you hours every week...

  ...

==================================================
  Total results collected : 10
  Unique domains          : 9
  Cost                    : $0.00
==================================================
```

---

## Usage

```
python google_scraper.py [QUERY] [OPTIONS]

Arguments:
  query                 Search query (optional if --batch is used)

Options:
  --batch FILE          Text file with one query per line
  --results N           Results per query (default: 10, max: 100)
  --export FORMAT       csv | json | both
  --output FILENAME     Output filename without extension
  --lang CODE           Language code (default: en)
  --country CODE        Country code (default: us)
  --quiet               Suppress progress output
```

---

## Use in your own code

```python
from google_scraper import scrape_google, scrape_batch, export_csv

# Single query
results = scrape_google("python automation", num=10)
for r in results:
    print(f"[{r.position}] {r.title}")
    print(f"    {r.url}")
    print(f"    {r.snippet[:80]}")

# Batch
results = scrape_batch(["query 1", "query 2"], num=5)
export_csv(results, "results.csv")
```

---

## Real-world use cases

### 1. Competitor analysis
Find which domains rank for your competitors' keywords, then feed those
domains into [Sovereign Lead Engine](https://github.com/YOUR_USERNAME/sovereign-lead-engine)
to enrich with company info, emails and AI scoring.

```bash
python examples/competitor_analysis.py
# → competitor_domains.csv
```

### 2. Content research
Find the top-ranking pages for any topic before writing content.

```bash
python google_scraper.py "python web scraping 2024" --results 20 --export csv
```

### 3. Lead generation pipeline
Combine Google scraping with the Lead Engine for a full zero-cost pipeline:

```
Google results → domains → Lead Engine → scored leads with emails
```

---

## Project structure

```
python-google-scraper/
├── google_scraper.py           # Main module — scraper + CLI + export
├── requirements.txt            # requests + beautifulsoup4
├── queries.txt                 # Sample batch query file
├── examples/
│   ├── basic_usage.py          # Single query example
│   ├── batch_queries.py        # Multiple queries + analysis
│   └── competitor_analysis.py  # Real-world lead gen use case
└── docs/
    └── how_it_works.md         # Parser internals + tips
```

---

## Why not use the official API?

| | Google API | SerpAPI | This script |
|---|---|---|---|
| Cost | $5/1k requests | $50/month | **$0** |
| Setup | API key + billing | API key | **pip install** |
| Rate limit | 100/day free | Plan-based | **Your control** |
| Data ownership | Google's TOS | Their servers | **Your machine** |

---

## Tips for reliable scraping

- Keep `--results` under 30 per query per session
- Use `--lang` and `--country` to get localised results
- Add `queries.txt` with 3-5 queries max per batch run
- Run during off-peak hours (early morning) for fewer CAPTCHAs
- If you get blocked: increase `DELAY_MIN`/`DELAY_MAX` in the config

---

## Requirements

- Python 3.7+
- requests >= 2.31.0
- beautifulsoup4 >= 4.12.0

---

## Related projects

- [Sovereign Lead Engine](https://github.com/YOUR_USERNAME/sovereign-lead-engine) — AI-powered B2B lead generation
- [Python Stealth Scraper](https://github.com/YOUR_USERNAME/python-stealth-scraper) — bypass anti-bot protection

---

## License

MIT — free to use, modify, and distribute.

---

## Channel

Subscribe for one free Python tool every week:  
**[youtube.com/@BotTomLineOps](https://youtube.com/@BotTomLineOps)**
