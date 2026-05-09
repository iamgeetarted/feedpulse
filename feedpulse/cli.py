"""Command-line interface for feedpulse."""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .cache import cache_stats, clear_cache
from .fetcher import fetch_all
from .storage import add_feed, load_feeds, remove_feed


def _parse_keywords(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [k.strip() for k in raw.split(",") if k.strip()]


def _cmd_add(args: argparse.Namespace) -> None:
    try:
        cfg = add_feed(args.url, name=args.name)
        print(f"Added feed: {cfg.name!r}  ({cfg.url})")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


def _cmd_remove(args: argparse.Namespace) -> None:
    if remove_feed(args.target):
        print(f"Removed: {args.target}")
    else:
        print(f"Not found: {args.target}", file=sys.stderr)
        sys.exit(1)


def _cmd_list(_args: argparse.Namespace) -> None:
    feeds = load_feeds()
    if not feeds:
        print("No feeds configured. Run: feedpulse add <url>")
        return
    for i, f in enumerate(feeds, 1):
        print(f"  {i}. {f.name:<20} {f.url}")


def _cmd_fetch(args: argparse.Namespace) -> None:
    from .dashboard import print_results

    feeds = load_feeds()
    if not feeds:
        print("No feeds configured. Run: feedpulse add <url>")
        return
    results = fetch_all(feeds, timeout=args.timeout)
    keywords = _parse_keywords(args.keyword)
    print_results(results, max_items=args.limit, keywords=keywords)


def _cmd_watch(args: argparse.Namespace) -> None:
    from .dashboard import watch

    feeds = load_feeds()
    if not feeds:
        print("No feeds configured. Run: feedpulse add <url>")
        return
    keywords = _parse_keywords(args.keyword)
    watch(feeds, interval=args.interval, max_items=args.limit, keywords=keywords)


def _cmd_summarize(args: argparse.Namespace) -> None:
    from .dashboard import print_results
    from .summarizer import summarize

    feeds = load_feeds()
    if not feeds:
        print("No feeds configured.", file=sys.stderr)
        sys.exit(1)

    results = fetch_all(feeds, timeout=args.timeout)

    all_items = [item for r in results for item in r.items]
    if not all_items:
        print("No items fetched.")
        return

    if args.index is not None:
        idx = args.index - 1
        if idx < 0 or idx >= len(all_items):
            print(f"Index {args.index} out of range (1–{len(all_items)}).", file=sys.stderr)
            sys.exit(1)
        summarize(all_items[idx])
    else:
        print_results(results, max_items=args.limit)
        print("\nRun `feedpulse summarize <N>` to summarise item N.")


def _cmd_export(args: argparse.Namespace) -> None:
    """Export all feed items to JSON, CSV, or Markdown."""
    from .exporter import to_csv, to_json, to_markdown

    feeds = load_feeds()
    if not feeds:
        print("No feeds configured.", file=sys.stderr)
        sys.exit(1)

    results = fetch_all(feeds, timeout=args.timeout)

    fmt = args.format
    if fmt == "json":
        output = to_json(results)
    elif fmt == "csv":
        output = to_csv(results)
    else:
        output = to_markdown(results, max_items=args.limit)

    if args.output:
        from pathlib import Path
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Exported {fmt} → {args.output}")
    else:
        print(output, end="")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="feedpulse",
        description="Real-time RSS/Atom feed monitor with AI summaries.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
examples:
  feedpulse add https://news.ycombinator.com/rss --name hn
  feedpulse add https://feeds.arstechnica.com/arstechnica/index
  feedpulse list
  feedpulse fetch
  feedpulse fetch --keyword "security,python"
  feedpulse watch --interval 120
  feedpulse watch --keyword "AI,LLM" --interval 60
  feedpulse summarize 3
  feedpulse export --format json > items.json
  feedpulse export --format csv  --output items.csv
  feedpulse export --format markdown > DIGEST.md
""",
    )
    parser.add_argument("--version", action="version", version=f"feedpulse {__version__}")
    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    p_add = sub.add_parser("add", help="Add a feed URL")
    p_add.add_argument("url", help="Feed URL (RSS or Atom)")
    p_add.add_argument("--name", "-n", help="Display name (inferred from URL if omitted)")
    p_add.set_defaults(func=_cmd_add)

    p_rm = sub.add_parser("remove", help="Remove a feed by URL or name")
    p_rm.add_argument("target", help="Feed URL or display name")
    p_rm.set_defaults(func=_cmd_remove)

    p_ls = sub.add_parser("list", help="List configured feeds")
    p_ls.set_defaults(func=_cmd_list)

    p_fetch = sub.add_parser("fetch", help="Fetch all feeds and print items")
    p_fetch.add_argument("--limit", type=int, default=10, metavar="N",
                         help="Max items per feed to display (default: 10)")
    p_fetch.add_argument("--timeout", type=float, default=15.0, metavar="SECS")
    p_fetch.add_argument(
        "--keyword", "-k", default=None, metavar="WORDS",
        help="Comma-separated keywords to filter/highlight (e.g. 'python,security')",
    )
    p_fetch.set_defaults(func=_cmd_fetch)

    p_watch = sub.add_parser("watch", help="Live Rich dashboard — polls all feeds")
    p_watch.add_argument("--interval", "-i", type=int, default=60, metavar="SECS",
                         help="Refresh interval in seconds (default: 60)")
    p_watch.add_argument("--limit", type=int, default=5, metavar="N",
                         help="Max items per feed to display (default: 5)")
    p_watch.add_argument(
        "--keyword", "-k", default=None, metavar="WORDS",
        help="Comma-separated keywords to filter/highlight (e.g. 'python,security')",
    )
    p_watch.set_defaults(func=_cmd_watch)

    p_sum = sub.add_parser("summarize", help="AI summary of a feed item (requires ANTHROPIC_API_KEY)")
    p_sum.add_argument("index", nargs="?", type=int, metavar="N",
                       help="Item number from the last fetch list (omit to show the list)")
    p_sum.add_argument("--limit", type=int, default=10, metavar="N")
    p_sum.add_argument("--timeout", type=float, default=15.0, metavar="SECS")
    p_sum.set_defaults(func=_cmd_summarize)

    p_exp = sub.add_parser("export", help="Export feed items to JSON, CSV, or Markdown")
    p_exp.add_argument(
        "--format", "-f",
        choices=["json", "csv", "markdown"],
        default="json",
        help="Output format (default: json)",
    )
    p_exp.add_argument(
        "--output", "-o", default=None, metavar="FILE",
        help="Write to FILE instead of stdout",
    )
    p_exp.add_argument("--limit", type=int, default=20, metavar="N",
                       help="Max items per feed in Markdown export (default: 20)")
    p_exp.add_argument("--timeout", type=float, default=15.0, metavar="SECS")
    p_exp.set_defaults(func=_cmd_export)

    p_digest = sub.add_parser(
        "digest",
        help="AI-powered digest of all new feed items (requires ANTHROPIC_API_KEY)",
    )
    p_digest.add_argument("--limit", type=int, default=20, metavar="N",
                          help="Max new items to include in digest (default: 20)")
    p_digest.add_argument("--timeout", type=float, default=15.0, metavar="SECS")
    p_digest.add_argument("--no-cache", action="store_true", help="Bypass the feed cache")
    p_digest.set_defaults(func=_cmd_digest)

    p_opml = sub.add_parser("opml", help="Import or export feeds in OPML format")
    opml_sub = p_opml.add_subparsers(dest="opml_cmd")

    po_export = opml_sub.add_parser("export", help="Export feeds as OPML")
    po_export.add_argument("--output", "-o", metavar="FILE",
                           help="Write OPML to FILE (default: stdout)")

    po_import = opml_sub.add_parser("import", help="Import feeds from an OPML file")
    po_import.add_argument("file", help="OPML file path")

    p_opml.set_defaults(func=_cmd_opml)

    p_cache = sub.add_parser("cache", help="Manage the local feed response cache")
    cache_sub = p_cache.add_subparsers(dest="cache_cmd")
    cache_sub.add_parser("stats", help="Show cache size and entry count")
    cache_sub.add_parser("clear", help="Delete all cached feed responses")
    p_cache.set_defaults(func=_cmd_cache)

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        sys.exit(0)
    args.func(args)


def _cmd_digest(args: argparse.Namespace) -> None:
    """AI-powered daily digest of new feed items, streamed from Claude."""
    import os

    try:
        import anthropic
    except ImportError:
        print("pip install anthropic  # required for digest", file=sys.stderr)
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Set ANTHROPIC_API_KEY to use 'feedpulse digest'.", file=sys.stderr)
        sys.exit(1)

    from .dashboard import print_results
    from .storage import mark_seen

    feeds = load_feeds()
    if not feeds:
        print("No feeds configured. Run: feedpulse add <url>", file=sys.stderr)
        sys.exit(1)

    cache_ttl = 0.0 if args.no_cache else 300.0
    results = fetch_all(feeds, timeout=args.timeout, cache_ttl=cache_ttl)
    all_items = [item for r in results for item in r.items]
    mark_seen(all_items)
    new_items = [i for i in all_items if i.is_new]

    if not new_items:
        print("No new items since last fetch. Use --no-cache to force a fresh fetch.")
        return

    items = new_items[: args.limit]
    bullet_list = "\n".join(
        f"- [{i.feed_name}] {i.title}: {i.summary[:200]}"
        for i in items
    )

    prompt = (
        f"Here are {len(items)} new RSS/Atom feed items fetched just now:\n\n"
        f"{bullet_list}\n\n"
        "Write a concise daily digest (5-8 sentences) covering the most important "
        "developments. Group related topics. Highlight anything especially notable for "
        "software developers or tech practitioners. Start with a one-line headline in bold."
    )

    from rich.console import Console
    from rich.rule import Rule

    console = Console()
    console.print(
        Rule(f"[bold cyan]feedpulse digest[/bold cyan]  [dim]{len(items)} new items[/dim]")
    )

    client = anthropic.Anthropic(api_key=api_key)
    with client.messages.stream(
        model="claude-haiku-4-5-20251001",
        max_tokens=450,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    print("\n")


def _cmd_opml(args: argparse.Namespace) -> None:
    """Import or export feeds in OPML 2.0 format."""
    import xml.etree.ElementTree as ET
    from pathlib import Path

    subcmd = args.opml_cmd
    if subcmd is None:
        print("Usage: feedpulse opml [export|import]", file=sys.stderr)
        sys.exit(1)

    if subcmd == "export":
        feeds = load_feeds()
        lines = [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<opml version="2.0">',
            '  <head><title>feedpulse subscriptions</title></head>',
            '  <body>',
        ]
        for f in feeds:
            safe_name = f.name.replace('"', "&quot;")
            safe_url = f.url.replace('"', "&quot;")
            lines.append(f'    <outline type="rss" text="{safe_name}" xmlUrl="{safe_url}"/>')
        lines += ["  </body>", "</opml>"]
        content = "\n".join(lines)
        if args.output:
            Path(args.output).write_text(content, encoding="utf-8")
            print(f"Exported {len(feeds)} feeds to {args.output}")
        else:
            print(content)

    elif subcmd == "import":
        try:
            tree = ET.parse(args.file)
        except (FileNotFoundError, ET.ParseError) as exc:
            print(f"Error reading OPML: {exc}", file=sys.stderr)
            sys.exit(1)
        root = tree.getroot()
        added = skipped = 0
        for outline in root.iter("outline"):
            url = outline.get("xmlUrl") or outline.get("url")
            name = outline.get("text") or outline.get("title")
            if url:
                try:
                    add_feed(url, name=name)
                    added += 1
                except ValueError:
                    skipped += 1
        print(f"Imported {added} feed(s)  ({skipped} already existed)")


def _cmd_cache(args: argparse.Namespace) -> None:
    """Manage the local feed HTTP cache."""
    subcmd = args.cache_cmd
    if subcmd == "stats":
        stats = cache_stats()
        print(f"Cache entries : {stats['entries']}")
        print(f"Cache size    : {stats['size_kb']} KB")
        print(f"Cache dir     : {__import__('pathlib').Path.home() / '.feedpulse' / 'cache'}")
    elif subcmd == "clear":
        n = clear_cache()
        print(f"Cleared {n} cached response(s).")
    else:
        print("Usage: feedpulse cache [stats|clear]", file=sys.stderr)
        sys.exit(1)


def entry_point() -> None:
    main()
