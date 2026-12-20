"""Scraper for tgju.org profile pages.

The price is present in the raw HTML (no JavaScript needed), so a simple
requests + BeautifulSoup approach works fine.
"""

import logging

import requests
from bs4 import BeautifulSoup

from .config import PRICE_SOURCE_BASE

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
    ),
    "Accept-Language": "fa,en;q=0.9",
}

# Primary selector taken from the real page; the others are fallbacks.
PRICE_SELECTORS = [
    "span[data-col='info.last_trade.PDrCotVal']",
    "span.price",
]
NAME_SELECTORS = ["h1.title", "h1"]


def _clean_number(text: str) -> int | None:
    """Convert a formatted number like '2,661,100' into an int."""
    digits = text.strip().replace(",", "").replace("،", "")
    digits = "".join(ch for ch in digits if ch.isdigit())
    return int(digits) if digits else None


def fetch_currency(slug: str) -> dict | None:
    """Fetch one tgju.org profile page and extract {name, price}.

    Returns None (and logs a warning) if the page can't be fetched or parsed.
    """
    url = PRICE_SOURCE_BASE + slug
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.warning("Failed to fetch %s: %s", url, exc)
        return None

    soup = BeautifulSoup(resp.text, "html.parser")

    price = None
    price_el = None
    for selector in PRICE_SELECTORS:
        price_el = soup.select_one(selector)
        if price_el:
            price = _clean_number(price_el.get_text())
            if price is not None:
                break
    if price is None:
        logger.warning("Could not find price on %s", url)
        return None

    name = None
    for selector in NAME_SELECTORS:
        name_el = soup.select_one(selector)
        if name_el:
            name = name_el.get_text(strip=True)
            break

    return {"slug": slug, "url": url, "name": name or slug, "price": price}
