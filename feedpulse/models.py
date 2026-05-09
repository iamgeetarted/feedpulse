"""Data models for feedpulse."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class FeedConfig:
    """A configured feed source."""

    url: str
    name: str


@dataclass
class FeedItem:
    """A single item/entry from a feed."""

    guid: str
    title: str
    link: str
    summary: str
    published: datetime | None
    feed_name: str
    is_new: bool = False


@dataclass
class FetchResult:
    """Result of fetching and parsing one feed."""

    feed: FeedConfig
    items: list[FeedItem] = field(default_factory=list)
    error: str | None = None
    fetch_ms: float = 0.0
    cached: bool = False
