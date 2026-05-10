# How It Works — Python Google Scraper

## The request flow

```
scrape_google("python automation")
        │
        ▼
_fetch_google()          # build params + stealth headers
        │
        ▼
requests.get(            # GET https://www.google.com/search
    google.com/search,   #     ?q=python+automation
    params={q, start,    #     &num=10
            num, hl, gl} #     &hl=en&gl=us
)
        │
        ▼
parse_results()          # BeautifulSoup → SearchResult objects
        │
        ├── div.g        # primary organic result selector
        ├── h3           # title
        ├── a[href]      # URL (unwrap Google redirect)
        └── .VwiC3b      # snippet (multiple fallback selectors)
        │
        ▼
export_csv() / export_json()
```

---

## URL unwrapping

Google wraps all result URLs in a redirect:
```
/url?q=https://realpython.com/python-automation&sa=U&...
```

The `_clean_url()` function extracts the real URL using `urllib.parse`:
```python
parsed = parse_qs(urlparse(raw_url).query)
real_url = parsed.get("q", [raw_url])[0]
```

---

## Organic result filtering

`_is_organic()` filters out:
- Google Maps results
- Google Images links
- Shopping results
- News carousel links
- Google's own properties (translate, drive, docs)

This ensures only true organic web results are returned.

---

## Pagination

Google returns 10 results per page. For `--results 30`, the scraper
makes 3 requests with `start=0`, `start=10`, `start=20`.

Each request has an independent random delay to avoid detection.

---

## CAPTCHA handling

If Google serves a CAPTCHA, the response URL contains `/sorry/` or
`/captcha`. The scraper detects this and stops gracefully rather than
parsing garbage HTML.

To reduce CAPTCHA frequency:
1. Increase `DELAY_MIN` and `DELAY_MAX` in config
2. Keep sessions short (max 30 results per run)
3. Run from a residential IP (not datacenter)
4. Use the `--country` flag to match your actual location

---

## Parser stability

Google changes its HTML structure frequently. The parser uses multiple
CSS selector fallbacks in priority order:

```python
# Snippet selectors — tried in order until one returns text
selectors = [
    "div[data-sncf]",   # newer Google layout
    ".VwiC3b",          # classic layout
    "span.aCOpRe",      # alternative
    "div.IsZvec",       # mobile-first layout
    ".yXK7lf",          # featured snippets
    "div.s",            # legacy layout
]
```

If Google changes its HTML, update these selectors by inspecting the
page source with browser DevTools (F12 → Elements).
