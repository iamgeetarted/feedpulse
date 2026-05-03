"""AI-powered article summarisation using Claude Haiku (streaming)."""

from __future__ import annotations

import os
import sys

from .models import FeedItem


def summarize(item: FeedItem) -> None:
    """Stream a Claude Haiku summary of *item* to stdout."""
    try:
        import anthropic
    except ImportError:
        print("pip install anthropic  # required for summarize", file=sys.stderr)
        sys.exit(1)

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Set ANTHROPIC_API_KEY to use 'feedpulse summarize'.", file=sys.stderr)
        sys.exit(1)

    content = f"Title: {item.title}\n\n{item.summary or '(no excerpt available)'}"
    prompt = (
        "Summarise the following article in 3-4 clear sentences. "
        "Focus on the key facts and why it matters to a software developer.\n\n"
        f"{content[:2500]}"
    )

    try:
        from rich.console import Console
        from rich.rule import Rule
        Console().print(Rule(f"[bold cyan]{item.title[:70]}[/bold cyan]"))
    except ImportError:
        print(f"\n--- {item.title} ---")

    client = anthropic.Anthropic(api_key=api_key)
    with client.messages.stream(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    ) as stream:
        for text in stream.text_stream:
            print(text, end="", flush=True)
    print()

    if item.link:
        try:
            from rich.console import Console
            Console().print(f"\n[dim]→ {item.link}[/dim]")
        except ImportError:
            print(f"\n→ {item.link}")
