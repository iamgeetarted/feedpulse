"""Rich Live dashboard for feedpulse — renders feed results in real time."""

from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

from rich import box
from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .fetcher import fetch_all_async
from .models import FeedConfig, FetchResult
from .storage import mark_seen


def _age(dt: datetime | None) -> str:
    if dt is None:
        return "?"
    now = datetime.now(tz=timezone.utc)
    delta = now - dt.astimezone(timezone.utc)
    s = int(delta.total_seconds())
    if s < 60:
        return f"{s}s ago"
    if s < 3600:
        return f"{s // 60}m ago"
    if s < 86400:
        return f"{s // 3600}h ago"
    return f"{s // 86400}d ago"


def _matches_keywords(text: str, keywords: list[str]) -> bool:
    lower = text.lower()
    return any(kw.lower() in lower for kw in keywords)


def _build_results_table(
    results: list[FetchResult],
    max_items: int = 5,
    keywords: list[str] | None = None,
) -> Table:
    kws = keywords or []
    table = Table(
        box=box.ROUNDED,
        show_header=True,
        header_style="bold cyan",
        border_style="cyan",
        expand=True,
        show_lines=False,
    )
    table.add_column("Feed", style="bold yellow", no_wrap=True, width=14)
    table.add_column("Title", no_wrap=False)
    table.add_column("Age", style="dim", no_wrap=True, width=10)
    table.add_column("ms", style="dim", justify="right", no_wrap=True, width=6)

    for result in sorted(results, key=lambda r: r.feed.name):
        if result.error:
            table.add_row(
                result.feed.name,
                Text(f"[error] {result.error}", style="red"),
                "—",
                f"{result.fetch_ms:.0f}",
            )
            continue
        for item in result.items[:max_items]:
            if kws and not _matches_keywords(item.title + " " + item.summary, kws):
                continue

            # Build title cell
            title_text = Text()
            if item.is_new:
                title_text.append("[NEW] ", style="bold green")
            if kws and _matches_keywords(item.title, kws):
                title_text.append(item.title, style="bold white on dark_orange")
            else:
                title_text.append(item.title)

            table.add_row(
                result.feed.name,
                title_text,
                _age(item.published),
                f"{result.fetch_ms:.0f}" if item is result.items[0] else "",
            )

    return table


def _build_status_panel(
    results: list[FetchResult],
    last_refresh: float,
    keywords: list[str] | None = None,
) -> Panel:
    ok = sum(1 for r in results if r.error is None)
    err = len(results) - ok
    total_items = sum(len(r.items) for r in results)
    new_items = sum(1 for r in results for i in r.items if i.is_new)
    age = int(time.monotonic() - last_refresh)
    text = (
        f"[green]{ok} feeds OK[/green]"
        + (f"  [red]{err} errors[/red]" if err else "")
        + f"  [dim]{total_items} items[/dim]"
        + (f"  [bold green]{new_items} new[/bold green]" if new_items else "")
        + (f"  [yellow]filter: {', '.join(keywords)}[/yellow]" if keywords else "")
        + f"  [dim]refreshed {age}s ago[/dim]"
    )
    return Panel(text, border_style="dim", box=box.HORIZONTALS)


async def _watch_loop(
    configs: list[FeedConfig],
    interval: int,
    max_items: int,
    keywords: list[str],
    console: Console,
) -> None:
    results: list[FetchResult] = []
    last_refresh = 0.0
    layout = Layout()
    layout.split_column(
        Layout(name="table", ratio=9),
        Layout(name="status", ratio=1),
    )

    with Live(layout, console=console, refresh_per_second=1, screen=True):
        while True:
            now = time.monotonic()
            if now - last_refresh >= interval:
                results = await fetch_all_async(configs)
                # Mark new items across all results
                all_items = [item for r in results for item in r.items]
                mark_seen(all_items)
                last_refresh = time.monotonic()

            layout["table"].update(
                Panel(
                    _build_results_table(results, max_items=max_items, keywords=keywords),
                    title="[bold cyan]feedpulse[/bold cyan]  live feed monitor",
                    border_style="cyan",
                    box=box.ROUNDED,
                )
            )
            layout["status"].update(_build_status_panel(results, last_refresh, keywords=keywords))
            await asyncio.sleep(1)


def watch(
    configs: list[FeedConfig],
    interval: int = 60,
    max_items: int = 5,
    keywords: list[str] | None = None,
) -> None:
    """Block and render a live updating Rich dashboard, refreshing every *interval* seconds."""
    console = Console()
    try:
        asyncio.run(
            _watch_loop(
                configs,
                interval=interval,
                max_items=max_items,
                keywords=keywords or [],
                console=console,
            )
        )
    except KeyboardInterrupt:
        pass


def print_results(
    results: list[FetchResult],
    max_items: int = 10,
    keywords: list[str] | None = None,
) -> None:
    """One-shot Rich table print of all fetch results."""
    console = Console()
    # Mark new items
    all_items = [item for r in results for item in r.items]
    mark_seen(all_items)

    table = _build_results_table(results, max_items=max_items, keywords=keywords)
    ok = sum(1 for r in results if r.error is None)
    err = len(results) - ok
    total = sum(len(r.items) for r in results)
    new_count = sum(1 for i in all_items if i.is_new)
    console.print(Panel(table, title="[bold cyan]feedpulse[/bold cyan]", border_style="cyan"))
    console.print(
        f"  [green]{ok} feeds[/green]  "
        + (f"[red]{err} errors[/red]  " if err else "")
        + f"[dim]{total} items fetched[/dim]"
        + (f"  [bold green]{new_count} new[/bold green]" if new_count else "")
        + (f"  [yellow]filter: {', '.join(keywords)}[/yellow]" if keywords else "")
    )
