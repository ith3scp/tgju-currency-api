"""FastAPI application with a simple API-Key-protected /prices endpoint."""

import asyncio
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import APIKeyHeader, APIKeyQuery

from . import database
from .config import API_KEY
from .scheduler import run_scheduler

_scheduler_task: asyncio.Task | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    global _scheduler_task
    _scheduler_task = asyncio.create_task(run_scheduler())
    yield
    if _scheduler_task:
        _scheduler_task.cancel()


app = FastAPI(title="Currency API", description="Hourly-scraped currency prices from tgju.org (Rial)", lifespan=lifespan)

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
api_key_query = APIKeyQuery(name="api_key", auto_error=False)


async def require_api_key(
    header_key: str | None = Depends(api_key_header),
    query_key: str | None = Depends(api_key_query),
) -> str:
    """Accept the key either in the X-API-Key header or as an api_key query parameter."""
    provided = header_key or query_key
    if not provided or not secrets.compare_digest(provided, API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return provided


@app.get("/health")
async def health() -> dict:
    """Unauthenticated health check (used by the Docker healthcheck)."""
    return {"status": "ok"}


@app.get("/prices", dependencies=[Depends(require_api_key)])
async def prices(code: str | None = Query(default=None, description="Optional currency code to filter, e.g. USD")) -> dict:
    data = database.get_all_prices()
    if code:
        data = [item for item in data if item["code"].upper() == code.upper()]
    return {"count": len(data), "prices": data}
