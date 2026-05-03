"""Async feed fetcher — fetches all configured feeds concurrently with httpx."""

from __future__ import annotations

import asyncio
import time

import httpx

from .models import FeedConfig, FetchResult
from .parser import parse_feed

_UA = "feedpulse/1.0 (https://github.com/iamgeetarted/feedpulse)"
_DEFAULT_TIMEOUT = 15.0


async def _fetch_one(config: FeedConfig, client: httpx.AsyncClient) -> FetchResult:
    """Fetch and parse a single feed; never raises."""
    t0 = time.monotonic()
    try:
        resp = await client.get(config.url, follow_redirects=True)
        resp.raise_for_status()
        items = parse_feed(resp.text, config)
        return FetchResult(feed=config, items=items, fetch_ms=(time.monotonic() - t0) * 1000)
    except Exception as exc:
        return FetchResult(feed=config, error=str(exc)[:200], fetch_ms=(time.monotonic() - t0) * 1000)


async def fetch_all_async(
    configs: list[FeedConfig],
    timeout: float = _DEFAULT_TIMEOUT,
    max_concurrent: int = 10,
) -> list[FetchResult]:
    """Fetch all feeds concurrently; returns results in input order."""
    semaphore = asyncio.Semaphore(max_concurrent)

    async def _bounded(cfg: FeedConfig, client: httpx.AsyncClient) -> FetchResult:
        async with semaphore:
            return await _fetch_one(cfg, client)

    async with httpx.AsyncClient(
        headers={"User-Agent": _UA},
        timeout=httpx.Timeout(timeout, connect=10.0),
    ) as client:
        return list(await asyncio.gather(*(_bounded(cfg, client) for cfg in configs)))


def fetch_all(
    configs: list[FeedConfig],
    timeout: float = _DEFAULT_TIMEOUT,
    max_concurrent: int = 10,
) -> list[FetchResult]:
    """Synchronous entry point — runs the async fetcher via asyncio.run()."""
    if not configs:
        return []
    return asyncio.run(fetch_all_async(configs, timeout=timeout, max_concurrent=max_concurrent))
