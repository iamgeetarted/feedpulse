"""RSS 2.0 and Atom 1.0 feed parser using the standard library only."""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

from .models import FeedConfig, FeedItem

# Atom namespace
_ATOM = "http://www.w3.org/2005/Atom"

_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(text: str) -> str:
    return html.unescape(_TAG_RE.sub("", text)).strip()


def _parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    # RFC-2822 (RSS)
    try:
        return parsedate_to_datetime(raw).astimezone(timezone.utc)
    except Exception:
        pass
    # ISO-8601 (Atom)
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(raw[:25], fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


def _text(el: ET.Element | None, tag: str, ns: str = "") -> str:
    if el is None:
        return ""
    child = el.find(f"{{{ns}}}{tag}" if ns else tag)
    return (child.text or "").strip() if child is not None else ""


def parse_feed(content: str, config: FeedConfig) -> list[FeedItem]:
    """Parse RSS 2.0 or Atom 1.0 XML; returns a list of FeedItems."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError:
        return []

    tag = root.tag.lower()
    if "atom" in tag or root.tag == f"{{{_ATOM}}}feed":
        return _parse_atom(root, config)
    # RSS 2.0 / RSS 0.9x / RDF
    channel = root.find("channel")
    if channel is None and root.tag == "channel":
        channel = root
    if channel is not None:
        return _parse_rss(channel, config)
    return []


def _parse_rss(channel: ET.Element, config: FeedConfig) -> list[FeedItem]:
    items: list[FeedItem] = []
    for item in channel.findall("item"):
        title = _strip_tags(_text(item, "title"))
        link = _text(item, "link")
        guid_el = item.find("guid")
        guid = (guid_el.text or link).strip() if guid_el is not None else link
        summary_raw = _text(item, "description") or _text(item, "summary")
        summary = _strip_tags(summary_raw)[:500]
        pub = _parse_date(_text(item, "pubDate") or _text(item, "dc:date"))
        items.append(FeedItem(guid=guid, title=title, link=link, summary=summary,
                              published=pub, feed_name=config.name))
    return items


def _parse_atom(root: ET.Element, config: FeedConfig) -> list[FeedItem]:
    items: list[FeedItem] = []
    for entry in root.findall(f"{{{_ATOM}}}entry"):
        title = _strip_tags(_text(entry, "title", _ATOM))
        link_el = entry.find(f"{{{_ATOM}}}link[@rel='alternate']")
        if link_el is None:
            link_el = entry.find(f"{{{_ATOM}}}link")
        link = (link_el.get("href") or "").strip() if link_el is not None else ""
        guid_el = entry.find(f"{{{_ATOM}}}id")
        guid = (guid_el.text or link).strip() if guid_el is not None else link
        content_el = entry.find(f"{{{_ATOM}}}content") or entry.find(f"{{{_ATOM}}}summary")
        summary = _strip_tags((content_el.text or "") if content_el is not None else "")[:500]
        pub_raw = _text(entry, "published", _ATOM) or _text(entry, "updated", _ATOM)
        pub = _parse_date(pub_raw)
        items.append(FeedItem(guid=guid, title=title, link=link, summary=summary,
                              published=pub, feed_name=config.name))
    return items
