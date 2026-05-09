"""Disk-based HTTP response cache with configurable TTL for feedpulse."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

_CACHE_DIR = Path.home() / ".feedpulse" / "cache"


def _key(url: str) -> str:
    return hashlib.sha256(url.encode()).hexdigest()[:20]


def get_cached(url: str, ttl: float = 300.0) -> str | None:
    """Return cached response body if younger than *ttl* seconds, else None."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _CACHE_DIR / _key(url)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text())
        if time.time() - data["ts"] < ttl:
            return data["body"]
    except Exception:
        pass
    return None


def set_cached(url: str, body: str) -> None:
    """Store *body* in the cache for *url*."""
    _CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = _CACHE_DIR / _key(url)
    path.write_text(json.dumps({"ts": time.time(), "body": body}))


def clear_cache() -> int:
    """Delete all cached entries; returns count of files removed."""
    if not _CACHE_DIR.exists():
        return 0
    files = list(_CACHE_DIR.iterdir())
    for f in files:
        try:
            f.unlink()
        except Exception:
            pass
    return len(files)


def cache_stats() -> dict[str, int | float]:
    """Return basic stats about the cache directory."""
    if not _CACHE_DIR.exists():
        return {"entries": 0, "size_kb": 0}
    files = list(_CACHE_DIR.iterdir())
    size = sum(f.stat().st_size for f in files if f.is_file())
    return {"entries": len(files), "size_kb": round(size / 1024, 1)}
