"""
Scraper for books.toscrape.com — a public sandbox site built for practicing
web scraping, structured like a real e-commerce catalog (product grid,
pagination, categories, prices, ratings, stock status).

Walks every category listed in the sidebar, follows pagination within each
category, and upserts every product into a local SQLite database keyed by
its detail page URL. Re-running the scraper updates price/stock on existing
rows instead of duplicating them, so it can be used to track price changes
over time.
"""

import argparse
import sqlite3
import time
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/"
DB_PATH = "books.db"
REQUEST_DELAY_SECONDS = 0.5
USER_AGENT = "PriceScraperDashboard/1.0 (+https://github.com/; educational portfolio project)"

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


def fetch(url):
    response = session.get(url)
    response.raise_for_status()
    # The server doesn't send a charset in Content-Type, so requests falls
    # back to ISO-8859-1 by default even though the page is actually UTF-8.
    response.encoding = "utf-8"
    time.sleep(REQUEST_DELAY_SECONDS)
    return BeautifulSoup(response.text, "html.parser")


def get_categories():
    soup = fetch(BASE_URL)
    links = soup.select("div.side_categories ul li ul li a")
    return [
        {"name": link.get_text(strip=True), "url": urljoin(BASE_URL, link["href"])}
        for link in links
    ]


def parse_rating(product):
    star_tag = product.select_one("p.star-rating")
    classes = star_tag["class"] if star_tag else []
    for class_name in classes:
        if class_name in RATING_WORDS:
            return RATING_WORDS[class_name]
    return None


def parse_product(product, page_url, category_name):
    link_tag = product.select_one("h3 a")
    title = link_tag["title"]
    detail_url = urljoin(page_url, link_tag["href"])

    price_text = product.select_one("p.price_color").get_text(strip=True)
    price = float(price_text.replace("£", "").strip())

    availability_text = product.select_one("p.instock.availability").get_text(strip=True)
    in_stock = "In stock" in availability_text

    image_tag = product.select_one("div.image_container img")
    image_url = urljoin(page_url, image_tag["src"])

    return {
        "title": title,
        "category": category_name,
        "price": price,
        "rating": parse_rating(product),
        "in_stock": in_stock,
        "detail_url": detail_url,
        "image_url": image_url,
    }


def scrape_category(category, upsert):
    page_url = category["url"]
    count = 0
    while page_url:
        soup = fetch(page_url)
        for product in soup.select("article.product_pod"):
            book = parse_product(product, page_url, category["name"])
            upsert(book)
            count += 1

        next_link = soup.select_one("li.next a")
        page_url = urljoin(page_url, next_link["href"]) if next_link else None

    return count


def init_db(conn):
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS books (
            detail_url TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL,
            rating INTEGER,
            in_stock INTEGER NOT NULL,
            image_url TEXT,
            scraped_at TEXT NOT NULL
        )
        """
    )
    conn.commit()


def make_upsert(conn):
    def upsert(book):
        conn.execute(
            """
            INSERT INTO books (detail_url, title, category, price, rating, in_stock, image_url, scraped_at)
            VALUES (:detail_url, :title, :category, :price, :rating, :in_stock, :image_url, datetime('now'))
            ON CONFLICT(detail_url) DO UPDATE SET
                title = excluded.title,
                category = excluded.category,
                price = excluded.price,
                rating = excluded.rating,
                in_stock = excluded.in_stock,
                image_url = excluded.image_url,
                scraped_at = excluded.scraped_at
            """,
            {**book, "in_stock": int(book["in_stock"])},
        )
        conn.commit()

    return upsert


def main():
    parser = argparse.ArgumentParser(description="Scrape books.toscrape.com into a SQLite database.")
    parser.add_argument("--category", help="Only scrape categories whose name contains this text (case-insensitive).")
    parser.add_argument("--limit", type=int, help="Only scrape the first N categories (useful for quick tests).")
    args = parser.parse_args()

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    upsert = make_upsert(conn)

    categories = get_categories()

    if args.category:
        needle = args.category.lower()
        categories = [c for c in categories if needle in c["name"].lower()]

    if args.limit:
        categories = categories[: args.limit]

    print(f"Found {len(categories)} category(ies) to scrape.")

    total = 0
    for i, category in enumerate(categories, start=1):
        print(f"[{i}/{len(categories)}] Scraping '{category['name']}'...")
        count = scrape_category(category, upsert)
        print(f"  -> {count} product(s)")
        total += count

    conn.close()
    print(f"Done. {total} product(s) saved to {DB_PATH}.")


if __name__ == "__main__":
    main()
