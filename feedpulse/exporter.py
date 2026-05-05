"""Export feed items to JSON, CSV, or Markdown."""

from __future__ import annotations

import csv
import io
import json
from datetime import datetime, timezone

from .models import FetchResult


def to_json(results: list[FetchResult], indent: int = 2) -> str:
    """Serialise all items from *results* as a JSON array."""
    items = []
    for r in results:
        for item in r.items:
            items.append({
                "feed": r.feed.name,
                "title": item.title,
                "link": item.link,
                "summary": item.summary,
                "published": item.published.isoformat() if item.published else None,
                "is_new": item.is_new,
            })
    return json.dumps(items, indent=indent)


def to_csv(results: list[FetchResult]) -> str:
    """Serialise all items as CSV (UTF-8)."""
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["feed", "title", "link", "summary", "published", "is_new"])
    for r in results:
        for item in r.items:
            writer.writerow([
                r.feed.name,
                item.title,
                item.link,
                item.summary[:300],
                item.published.isoformat() if item.published else "",
                "yes" if item.is_new else "no",
            ])
    return buf.getvalue()


def to_markdown(results: list[FetchResult], max_items: int = 20) -> str:
    """Serialise feed items as a Markdown document."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    total = sum(len(r.items) for r in results)
    lines: list[str] = [
        "# feedpulse export",
        f"",
        f"_Generated {now} — {total} items across {len(results)} feed(s)_",
        "",
    ]
    for r in results:
        lines.append(f"## {r.feed.name}")
        lines.append("")
        if r.error:
            lines.append(f"> **Error:** {r.error}")
            lines.append("")
            continue
        lines += ["| Title | Published | New |", "|-------|-----------|-----|"]
        for item in r.items[:max_items]:
            pub = item.published.strftime("%Y-%m-%d") if item.published else "?"
            new_badge = "✓" if item.is_new else ""
            title_md = f"[{item.title}]({item.link})" if item.link else item.title
            lines.append(f"| {title_md} | {pub} | {new_badge} |")
        lines.append("")
    return "\n".join(lines)
