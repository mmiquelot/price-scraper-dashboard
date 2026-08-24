# E-Commerce Price Scraper + Dashboard

A small end-to-end data pipeline: a Python scraper that collects product
listings from an online catalog, stores them in SQLite, and a Streamlit
dashboard for exploring the data — filtering by category, price, and
rating, and comparing prices across categories.

This is a portfolio piece demonstrating the kind of scraping + data
pipeline work I take on for clients: extracting structured data from a
real HTML product grid, handling pagination across many categories,
upserting into a database so the data can be refreshed over time, and
turning it into an interactive, filterable dashboard.

## Stack

- **Python** — `requests` + `BeautifulSoup` for scraping
- **SQLite** — lightweight, file-based storage, no server to set up
- **pandas** — data wrangling for the dashboard
- **Streamlit** — interactive dashboard UI

## Why books.toscrape.com

The target site is [books.toscrape.com](https://books.toscrape.com/), a
public sandbox built specifically for practicing and demonstrating web
scraping. This was a deliberate choice, not a limitation:

- It's structured exactly like a real e-commerce catalog: a paginated
  product grid, category navigation, prices, star ratings, and stock
  status — so the scraping technique transfers directly to a real target.
- It's explicitly intended to be scraped, so there's no question about
  Terms of Service, rate limiting policy, or legal gray area — the full
  pipeline can be demonstrated end-to-end without those concerns.
- The HTML is plain server-rendered markup (no JavaScript rendering
  required), which keeps the example focused on the scraping and data
  logic rather than browser automation.

Pointing the same approach at a real e-commerce site would mean adjusting
a few things — see "Adapting this for a real e-commerce site" below.

## How to run it

```bash
pip install -r requirements.txt

# Scrape all categories (takes a few minutes — ~50 categories, polite delay between requests)
python scraper.py

# Or scrape just a couple of categories for a quick test
python scraper.py --limit 3

# Or scrape one category by name
python scraper.py --category mystery

# Then launch the dashboard
streamlit run dashboard.py
```

The scraper writes to `books.db` (SQLite) in the project directory.
Re-running `scraper.py` updates existing rows (matched by product detail
URL) rather than creating duplicates, so it's safe to re-run periodically
to pick up price or stock changes.

## File structure

```
scraper.py        # Scrapes books.toscrape.com into books.db
dashboard.py       # Streamlit dashboard reading from books.db
requirements.txt   # Python dependencies
.gitignore
README.md
```

## What this demonstrates

- **Real HTML parsing, not an API** — extracting title, price, rating
  (encoded as a CSS class name, not plain text), stock status, and
  resolving relative image/detail URLs with `urljoin`.
- **Handling pagination and multi-category crawling** — walking every
  category's paginated listing until the "next" link disappears, across
  ~50 categories.
- **Idempotent data storage** — SQLite upserts keyed on a natural unique
  identifier (product URL), so the scraper can be re-run on a schedule to
  track price changes over time instead of accumulating duplicates.
- **Respectful scraping practices** — a custom, identifying User-Agent
  and a delay between requests.
- **Turning raw scraped data into something usable** — a filterable,
  interactive dashboard with summary metrics and comparison charts, not
  just a dump of rows.
- **Clean CLI ergonomics** — `--category` and `--limit` flags for fast,
  targeted test runs instead of waiting on a full crawl during
  development.

## Adapting this for a real e-commerce site

This project is intentionally built so the pipeline (SQLite storage,
upsert logic, dashboard) stays the same and only the scraping layer needs
to change:

- **Selectors** — every real site has different markup; the CSS selectors
  in `scraper.py` would need to be rewritten for the target site's HTML
  structure.
- **robots.txt and Terms of Service** — a real target requires checking
  `robots.txt` and the site's terms before scraping, respecting any
  disallowed paths, and likely slower/more conservative request pacing.
- **JavaScript-rendered content** — if the target renders its product
  grid client-side (common on modern e-commerce platforms), plain
  `requests` won't see the data. That would mean switching the fetch
  layer to **Playwright** or **Selenium** to render the page first, while
  keeping the same parsing/storage/dashboard structure.
