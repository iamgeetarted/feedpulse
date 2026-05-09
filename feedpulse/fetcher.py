"""Async feed fetcher — fetches all configured feeds concurrently with httpx."""

from __future__ import annotations

import asyncio
import time

import httpx

from .cache import get_cached, set_cached
from .models import FeedConfig, FetchResult
from .parser import parse_feed

_UA = "feedpulse/1.3 (https://github.com/iamgeetarted/feedpulse)"
_DEFAULT_TIMEOUT = 15.0
_DEFAULT_CACHE_TTL = 300.0  # 5 minutes


async def _fetch_one(
    config: FeedConfig,
    client: httpx.AsyncClient,
    cache_ttl: float = _DEFAULT_CACHE_TTL,
) -> FetchResult:
    """Fetch and parse a single feed; never raises. Respects disk cache."""
    t0 = time.monotonic()
    try:
        cached_body = get_cached(config.url, ttl=cache_ttl)
        if cached_body is not None:
            items = parse_feed(cached_body, config)
            return FetchResult(
                feed=config, items=items,
                fetch_ms=(time.monotonic() - t0) * 1000,
                cached=True,
            )
        resp = await client.get(config.url, follow_redirects=True)
        resp.raise_for_status()
        set_cached(config.url, resp.text)
        items = parse_feed(resp.text, config)
        return FetchResult(feed=config, items=items, fetch_ms=(time.monotonic() - t0) * 1000)
    except Exception as exc:
        return FetchResult(feed=config, error=str(exc)[:200], fetch_ms=(time.monotonic() - t0) * 1000)


async def fetch_all_async(
    configs: list[FeedConfig],
    timeout: float = _DEFAULT_TIMEOUT,
    max_concurrent: int = 10,
    cache_ttl: float = _DEFAULT_CACHE_TTL,
) -> list[FetchResult]:
    """Fetch all feeds concurrently; returns results in input order."""
    semaphore = asyncio.Semaphore(max_concurrent)

    async def _bounded(cfg: FeedConfig, client: httpx.AsyncClient) -> FetchResult:
        async with semaphore:
            return await _fetch_one(cfg, client, cache_ttl=cache_ttl)

    async with httpx.AsyncClient(
        headers={"User-Agent": _UA},
        timeout=httpx.Timeout(timeout, connect=10.0),
    ) as client:
        return list(await asyncio.gather(*(_bounded(cfg, client) for cfg in configs)))


def fetch_all(
    configs: list[FeedConfig],
    timeout: float = _DEFAULT_TIMEOUT,
    max_concurrent: int = 10,
    cache_ttl: float = _DEFAULT_CACHE_TTL,
) -> list[FetchResult]:
    """Synchronous entry point — runs the async fetcher via asyncio.run()."""
    if not configs:
        return []
    return asyncio.run(
        fetch_all_async(configs, timeout=timeout, max_concurrent=max_concurrent, cache_ttl=cache_ttl)
    )
