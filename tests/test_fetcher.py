"""Tests for the async fetcher (uses pytest-asyncio + respx for HTTP mocking)."""

import pytest

from feedpulse.models import FeedConfig
from feedpulse.fetcher import fetch_all

RSS_BODY = """<?xml version="1.0"?>
<rss version="2.0"><channel>
  <title>Mock Feed</title>
  <item>
    <title>Mock item</title>
    <link>https://example.com/item1</link>
    <guid>https://example.com/item1</guid>
    <description>A mocked item.</description>
    <pubDate>Mon, 01 Jan 2024 10:00:00 +0000</pubDate>
  </item>
</channel></rss>"""


def test_fetch_all_empty():
    """fetch_all with no configs returns an empty list without errors."""
    results = fetch_all([])
    assert results == []


def test_fetch_all_error_does_not_raise():
    """A bad URL should produce a FetchResult with an error, not an exception."""
    cfg = FeedConfig(url="http://127.0.0.1:19999/feed", name="unreachable")
    results = fetch_all([cfg], timeout=2.0)
    assert len(results) == 1
    assert results[0].error is not None
    assert results[0].items == []


def test_fetch_result_shape():
    """Verify FetchResult fields are populated on error path."""
    cfg = FeedConfig(url="http://127.0.0.1:19999/feed", name="err-feed")
    result = fetch_all([cfg], timeout=2.0)[0]
    assert result.feed is cfg
    assert isinstance(result.fetch_ms, float)
    assert result.fetch_ms >= 0
