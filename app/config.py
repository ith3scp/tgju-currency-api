import os

from dotenv import load_dotenv

load_dotenv()

# API Key for protecting the endpoints
API_KEY = os.getenv("API_KEY", "change-me-please")

# How often to fetch prices (in seconds) - default: every hour
FETCH_INTERVAL_SECONDS = int(os.getenv("FETCH_INTERVAL_SECONDS", "3600"))

# SQLite database file path
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/prices.db")

# Config file that defines which currencies to scrape
CURRENCIES_FILE = os.getenv("CURRENCIES_FILE", "currencies.yml")

# tgju.org profile base URL (each currency slug is appended to this)
PRICE_SOURCE_BASE = "https://www.tgju.org/profile/"
