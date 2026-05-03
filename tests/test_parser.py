"""Tests for the RSS/Atom parser."""

import pytest

from feedpulse.models import FeedConfig
from feedpulse.parser import parse_feed, _parse_date


RSS_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Test Feed</title>
    <link>https://example.com</link>
    <item>
      <title>First post</title>
      <link>https://example.com/first</link>
      <guid>https://example.com/first</guid>
      <description>A short description of the first post.</description>
      <pubDate>Mon, 01 Jan 2024 12:00:00 +0000</pubDate>
    </item>
    <item>
      <title>Second post</title>
      <link>https://example.com/second</link>
      <description><![CDATA[<p>Some <b>HTML</b> content here.</p>]]></description>
    </item>
  </channel>
</rss>"""

ATOM_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom Test</title>
  <entry>
    <id>urn:uuid:1</id>
    <title>Atom entry</title>
    <link href="https://example.com/atom-entry" rel="alternate"/>
    <summary>Summary text here.</summary>
    <published>2024-06-15T09:00:00Z</published>
  </entry>
</feed>"""

_CFG = FeedConfig(url="https://example.com/feed", name="test")


def test_rss_parse_item_count():
    items = parse_feed(RSS_SAMPLE, _CFG)
    assert len(items) == 2


def test_rss_first_item_fields():
    items = parse_feed(RSS_SAMPLE, _CFG)
    first = items[0]
    assert first.title == "First post"
    assert first.link == "https://example.com/first"
    assert first.feed_name == "test"
    assert first.published is not None


def test_rss_strips_html_in_description():
    items = parse_feed(RSS_SAMPLE, _CFG)
    second = items[1]
    assert "<p>" not in second.summary
    assert "HTML" in second.summary


def test_atom_parse():
    items = parse_feed(ATOM_SAMPLE, _CFG)
    assert len(items) == 1
    item = items[0]
    assert item.title == "Atom entry"
    assert item.link == "https://example.com/atom-entry"
    assert item.published is not None
    assert item.published.year == 2024


def test_malformed_xml_returns_empty():
    items = parse_feed("<not valid xml>><<", _CFG)
    assert items == []


def test_parse_date_rfc2822():
    dt = _parse_date("Mon, 01 Jan 2024 12:00:00 +0000")
    assert dt is not None
    assert dt.year == 2024
    assert dt.month == 1


def test_parse_date_iso8601():
    dt = _parse_date("2024-06-15T09:00:00Z")
    assert dt is not None
    assert dt.year == 2024
    assert dt.month == 6


def test_parse_date_none():
    assert _parse_date(None) is None
    assert _parse_date("") is None
