"""
Streamlit dashboard for exploring the product data collected by scraper.py.

Reads from the local books.db SQLite database and lets the user filter by
category, price range, rating, and stock status, with summary metrics and
charts on top of a filterable results table.
"""

import os
import sqlite3

import pandas as pd
import streamlit as st

DB_PATH = "books.db"

st.set_page_config(page_title="Book Price Dashboard", layout="wide")


@st.cache_data
def load_data():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM books", conn)
    conn.close()
    df["in_stock"] = df["in_stock"].astype(bool)
    return df


def main():
    st.title("📚 Book Price Dashboard")
    st.caption("Product data scraped from books.toscrape.com")

    if not os.path.exists(DB_PATH):
        st.warning(
            "No database found yet. Run the scraper first:\n\n"
            "```\npython scraper.py\n```\n\n"
            "Then refresh this page."
        )
        st.stop()

    df = load_data()

    if df.empty:
        st.warning(
            "The database exists but contains no products yet. "
            "Run `python scraper.py` to populate it, then refresh this page."
        )
        st.stop()

    st.sidebar.header("Filters")

    categories = sorted(df["category"].unique())
    selected_categories = st.sidebar.multiselect("Category", categories, default=categories)

    price_min, price_max = float(df["price"].min()), float(df["price"].max())
    selected_price_range = st.sidebar.slider(
        "Price range (£)",
        min_value=price_min,
        max_value=price_max,
        value=(price_min, price_max),
    )

    min_rating = st.sidebar.slider("Minimum rating", min_value=1, max_value=5, value=1)

    stock_options = ["In stock", "Out of stock"]
    selected_stock = st.sidebar.multiselect("Stock status", stock_options, default=stock_options)

    filtered = df[
        df["category"].isin(selected_categories)
        & df["price"].between(*selected_price_range)
        & (df["rating"].fillna(0) >= min_rating)
    ]

    stock_mask = pd.Series(False, index=filtered.index)
    if "In stock" in selected_stock:
        stock_mask |= filtered["in_stock"]
    if "Out of stock" in selected_stock:
        stock_mask |= ~filtered["in_stock"]
    filtered = filtered[stock_mask]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Products shown", len(filtered))
    if not filtered.empty:
        col2.metric("Average price", f"£{filtered['price'].mean():.2f}")
        col3.metric("Min price", f"£{filtered['price'].min():.2f}")
        col4.metric("Max price", f"£{filtered['price'].max():.2f}")
    else:
        col2.metric("Average price", "—")
        col3.metric("Min price", "—")
        col4.metric("Max price", "—")

    if filtered.empty:
        st.info("No products match the current filters.")
        st.stop()

    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("Average price by category")
        avg_by_category = (
            filtered.groupby("category")["price"].mean().sort_values(ascending=False)
        )
        st.bar_chart(avg_by_category)

    with chart_col2:
        st.subheader("Price distribution")
        price_bins = pd.cut(filtered["price"], bins=15)
        histogram = filtered.groupby(price_bins, observed=True).size()
        histogram.index = histogram.index.map(lambda interval: f"£{interval.left:.0f}-{interval.right:.0f}")
        st.bar_chart(histogram)

    st.subheader("Results")
    display_df = filtered[["title", "category", "price", "rating", "in_stock", "detail_url"]].copy()
    display_df = display_df.sort_values("title").reset_index(drop=True)

    st.dataframe(
        display_df,
        column_config={
            "title": "Title",
            "category": "Category",
            "price": st.column_config.NumberColumn("Price", format="£%.2f"),
            "rating": st.column_config.NumberColumn("Rating", format="%d ⭐"),
            "in_stock": "In stock",
            "detail_url": st.column_config.LinkColumn("Product page", display_text="View"),
        },
        hide_index=True,
        use_container_width=True,
    )


if __name__ == "__main__":
    main()
