"""Currency list loader and the hourly scheduler.

The list of currencies is configurable via currencies.yml:

currencies:
  - code: USD            # whatever code your own API should expose
    slug: price_dollar_rl  # the slug from the tgju.org profile URL
    name: دلار
"""

import asyncio
import logging
from functools import lru_cache

import yaml

from . import database
from .config import CURRENCIES_FILE, FETCH_INTERVAL_SECONDS
from .scraper import fetch_currency

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def load_currencies() -> list[dict]:
    with open(CURRENCIES_FILE, encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}
    currencies = data.get("currencies") or []
    logger.info("Loaded %d currencies from %s", len(currencies), CURRENCIES_FILE)
    return currencies


def refresh_all() -> list[dict]:
    """Scrape every configured currency and update the database.

    Returns the list of currencies that were successfully updated.
    """
    updated: list[dict] = []
    for item in load_currencies():
        code = str(item["code"]).upper()
        slug = str(item["slug"])
        fallback_name = str(item.get("name") or code)

        database.ensure_currency(code, fallback_name)
        result = fetch_currency(slug)
        if result is None:
            continue
        updated_at = database.upsert_price(code, result["name"], result["price"])
        updated.append({"code": code, "name": result["name"], "price": result["price"], "updated_at": updated_at})
        logger.info("Updated %s (%s): %s", code, slug, result["price"])
    return updated


async def run_scheduler(interval_seconds: int = FETCH_INTERVAL_SECONDS) -> None:
    """Background loop: scrape immediately at startup, then every interval."""
    while True:
        try:
            # requests is blocking, so run the actual scraping in a worker thread
            updated = await asyncio.to_thread(refresh_all)
            logger.info("Cycle finished: %d/%d currencies updated", len(updated), len(load_currencies()))
        except Exception:
            logger.exception("Error during refresh cycle")
        await asyncio.sleep(interval_seconds)
