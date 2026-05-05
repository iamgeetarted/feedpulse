"""Persist feed configuration and seen-item GUIDs to ~/.feedpulse/."""

from __future__ import annotations

import json
from pathlib import Path

from .models import FeedConfig, FeedItem

DATA_DIR = Path.home() / ".feedpulse"
_FEEDS_FILE = DATA_DIR / "feeds.json"
_SEEN_FILE = DATA_DIR / "seen.json"


def _ensure() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    if not _FEEDS_FILE.exists():
        _FEEDS_FILE.write_text("[]")


# ── Feed CRUD ───────────────────────────────────────────────────────────────

def load_feeds() -> list[FeedConfig]:
    """Return all configured feeds."""
    _ensure()
    raw: list[dict] = json.loads(_FEEDS_FILE.read_text())
    return [FeedConfig(url=r["url"], name=r["name"]) for r in raw]


def save_feeds(feeds: list[FeedConfig]) -> None:
    """Persist the feed list to disk."""
    _ensure()
    _FEEDS_FILE.write_text(json.dumps([{"url": f.url, "name": f.name} for f in feeds], indent=2))


def add_feed(url: str, name: str | None = None) -> FeedConfig:
    """Add a feed; raises ValueError if URL already exists."""
    feeds = load_feeds()
    for f in feeds:
        if f.url == url:
            raise ValueError(f"Feed already configured: {url}")
    resolved_name = name or _infer_name(url)
    cfg = FeedConfig(url=url, name=resolved_name)
    feeds.append(cfg)
    save_feeds(feeds)
    return cfg


def remove_feed(url_or_name: str) -> bool:
    """Remove a feed by URL or name; returns True if found and removed."""
    feeds = load_feeds()
    before = len(feeds)
    feeds = [f for f in feeds if f.url != url_or_name and f.name != url_or_name]
    save_feeds(feeds)
    return len(feeds) < before


def _infer_name(url: str) -> str:
    """Derive a short display name from the feed URL."""
    try:
        from urllib.parse import urlparse
        host = urlparse(url).netloc or url
        return host.removeprefix("www.").split(".")[0]
    except Exception:
        return url[:30]


# ── Seen-item tracking ───────────────────────────────────────────────────────

def load_seen() -> set[str]:
    """Return the set of all previously seen item GUIDs."""
    _ensure()
    if not _SEEN_FILE.exists():
        return set()
    try:
        return set(json.loads(_SEEN_FILE.read_text()))
    except Exception:
        return set()


def save_seen(guids: set[str]) -> None:
    """Persist the full set of seen GUIDs (keeps at most 10 000 entries)."""
    _ensure()
    capped = list(guids)[-10_000:]
    _SEEN_FILE.write_text(json.dumps(capped))


def mark_seen(items: list[FeedItem]) -> None:
    """Persist GUIDs of *items* and mutate each item's ``is_new`` flag."""
    seen = load_seen()
    for item in items:
        item.is_new = item.guid not in seen
    new_guids = {item.guid for item in items}
    save_seen(seen | new_guids)
