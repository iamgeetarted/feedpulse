"""Command-line interface for feedpulse."""

from __future__ import annotations

import argparse
import sys

from . import __version__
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

    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        sys.exit(0)
    args.func(args)


def entry_point() -> None:
    main()
