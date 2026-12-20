# Currency API 🇮🇷💰

> Persian version: [README.md](README.md)

A small Python + Docker service that scrapes currency prices from [tgju.org](https://www.tgju.org) every hour, stores them in SQLite, and exposes them through an API-key-protected endpoint.

## Architecture

```
tgju.org  ──hourly──►  Scheduler  ──►  Scraper  ──►  SQLite (/data/prices.db)
                                          │
FastAPI (/prices with API Key) ◄──────────┘
```

- **Scheduler**: an asyncio background task that runs once at startup and then every `FETCH_INTERVAL_SECONDS` (default: 3600 seconds = 1 hour).
- **Scraper**: fetches each currency page with `requests` + `BeautifulSoup` (the price is in the raw HTML, no browser needed) and reads it from the `span[data-col="info.last_trade.PDrCotVal"]` element.
- **Database**: SQLite with one row per currency, storing only the latest price, updated on every cycle.
- **API**: FastAPI protected by an API key (header `X-API-Key` or query parameter `api_key`).

## Files

| File | Description |
|---|---|
| `app/main.py` | FastAPI web server and endpoints |
| `app/scheduler.py` | Hourly loop and currency list loaded from `currencies.yml` |
| `app/scraper.py` | tgju.org page scraper |
| `app/database.py` | SQLite layer (table `prices`) |
| `app/config.py` | Settings from environment variables |
| `currencies.yml` | **Currency list — add/remove currencies here** |
| `Dockerfile` / `docker-compose.yml` | Docker setup |
| `.env.example` | Example configuration (copy to `.env`) |
| `LICENSE` | MIT license |

## Run with Docker

```bash
# 1) Configure the API key
cp .env.example .env
#   Open .env and change API_KEY to your own secret

# 2) Start
docker compose up -d --build
```

The server listens on port `8000` and the database is stored at `./data/prices.db` (the `./data` directory is mounted to `/data` inside the container), so data survives restarts.

If port 8000 is already in use on your machine, change the port mapping in `docker-compose.yml` (host port first, container port second):

```yaml
ports:
  - "8100:8000"
```

## Using the API

```bash
# All prices
curl -H "X-API-Key: change-me-please" http://localhost:8000/prices

# Filter a single currency
curl -H "X-API-Key: change-me-please" "http://localhost:8000/prices?code=USD"

# The key can also be passed as a query parameter
curl "http://localhost:8000/prices?api_key=change-me-please&code=USD"
```

Missing or wrong key → `401 Unauthorized`.

Example response:

```json
{
  "count": 3,
  "prices": [
    { "code": "AED", "name": "درهم امارات", "price": 724500, "updated_at": "2026-11-08T14:00:05+03:30" },
    { "code": "EUR", "name": "یورو", "price": 3102000, "updated_at": "2026-11-08T14:00:06+03:30" },
    { "code": "USD", "name": "دلار", "price": 2661100, "updated_at": "2026-11-08T14:00:04+03:30" }
  ]
}
```

Swagger UI is available at `http://localhost:8000/docs`. The `/health` endpoint requires no key (used by the Docker healthcheck).

## Adding a currency

Open `currencies.yml`, copy the slug from the end of the currency's tgju.org profile URL, and add an entry:

```yaml
  - code: GBP
    slug: price_gbp
    name: British Pound
```

Then restart (`docker compose restart` or `docker compose up -d --build`). Currencies are created in the database at startup and get their first price on the next cycle.

## Local run (without Docker)

```bash
pip install -r requirements.txt
set API_KEY=change-me-please   # PowerShell (use `export` on Linux/macOS)
uvicorn app.main:app --port 8000
```

## Configuration

| Variable | Default | Description |
|---|---|---|
| `API_KEY` | `change-me-please` | Key required by the API endpoints (**change it**) |
| `FETCH_INTERVAL_SECONDS` | `3600` | Seconds between scrape cycles |
| `DATABASE_PATH` | `data/prices.db` | SQLite file path |
| `CURRENCIES_FILE` | `currencies.yml` | Path to the currency list |

## Optional build mirrors

The Docker build uses official sources (Docker Hub and PyPI) by default. If they are slow or blocked in your region, pass a mirror at build time:

```bash
docker build \
  --build-arg BASE_IMAGE=docker.abrha.net/python:3.12-slim \
  --build-arg PIP_INDEX_URL=https://mirror.abrha.net/repository/pypi/simple \
  -t currency-api .
```

## License

This project is released under the [MIT License](LICENSE).

> Note: data is scraped from tgju.org; this project is not affiliated with or endorsed by tgju.org. Users are responsible for how they use the data and for complying with the source site's terms.
