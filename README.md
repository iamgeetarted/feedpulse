# feedpulse

**Real-time RSS/Atom feed monitor — async engine, live Rich dashboard, AI summaries.**

`feedpulse` fetches all your configured feeds concurrently with an async httpx engine, renders results in a live Rich terminal dashboard that auto-refreshes, and lets you stream a Claude AI summary of any article with one command.

---

## Breakthrough techniques

| Technique | Where |
|---|---|
| **Full async architecture** | `fetcher.py` — `asyncio` + `httpx.AsyncClient`, `asyncio.Semaphore` for back-pressure, `asyncio.gather` for structured concurrency |
| **Live Rich UI** | `dashboard.py` — `Rich.Live` context with `Layout` + `Table` updating in real time as data arrives |
| **LLM integration** | `summarizer.py` — Claude Haiku streaming (`client.messages.stream`) to summarise any article token-by-token |

---

## Install

```bash
git clone https://github.com/iamgeetarted/feedpulse.git
cd feedpulse
pip install -e .
```

Set your Anthropic key for AI summaries:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

---

## Usage

### Add feeds

```bash
feedpulse add https://news.ycombinator.com/rss --name hn
feedpulse add https://feeds.arstechnica.com/arstechnica/index --name ars
feedpulse add https://www.theregister.com/headlines.atom --name register
```

### List configured feeds

```bash
feedpulse list
```

```
  1. hn                   https://news.ycombinator.com/rss
  2. ars                  https://feeds.arstechnica.com/arstechnica/index
  3. register             https://www.theregister.com/headlines.atom
```

### Fetch and display latest items

```bash
feedpulse fetch
feedpulse fetch --limit 5    # 5 items per feed
```

```
╭─ feedpulse ──────────────────────────────────────────────────────────────────╮
│ Feed          Title                                              Age      ms  │
│ hn            Ask HN: What's your current side project?        2h ago   312  │
│ hn            Show HN: I built a tool that…                    3h ago        │
│ ars           Mars sample return mission gets a new timeline   1h ago   289  │
│ register      UK fintech startup raises £40M Series B          4h ago   401  │
╰──────────────────────────────────────────────────────────────────────────────╯
  3 feeds  25 items fetched
```

### Live dashboard (auto-refreshing)

```bash
feedpulse watch                  # refresh every 60s (default)
feedpulse watch --interval 120   # refresh every 2 minutes
feedpulse watch --limit 8        # show 8 items per feed
```

The dashboard is a full-screen Rich `Live` layout that updates the table in place every second and re-fetches feeds on the configured interval. Press `Ctrl-C` to exit.

```
╭─ feedpulse  live feed monitor ───────────────────────────────────────────────╮
│ Feed          Title                                              Age      ms  │
│ ars           New GPU benchmark results leak ahead of launch   12m ago  301  │
│ hn            Ask HN: Best resources for learning compilers?   34m ago  289  │
│ hn            OpenAI announces new API pricing                 55m ago       │
│ register      Chip shortage easing say analysts                1h ago   412  │
╰──────────────────────────────────────────────────────────────────────────────╯
  3 feeds OK  25 items  refreshed 8s ago
```

### AI summary of an article

First run `feedpulse fetch` or `feedpulse summarize` (no index) to see the numbered item list. Then:

```bash
feedpulse summarize 3
```

```
────── New GPU benchmark results leak ahead of launch ──────────────────────────
Leaked benchmark data for the upcoming GPU generation shows a substantial
performance uplift over current flagship cards, particularly in ray-tracing
workloads. The results, posted to a hardware forum before being taken down,
suggest a 35–40 % improvement in rasterization and up to 2× improvement in
memory bandwidth. Analysts caution that pre-release numbers often reflect
unoptimised drivers and may not represent final retail performance.

→ https://arstechnica.com/gadgets/2024/...
```

The summary is streamed token-by-token using `client.messages.stream()`.

### Remove a feed

```bash
feedpulse remove hn
feedpulse remove https://news.ycombinator.com/rss
```

---

## Configuration

Feeds are stored in `~/.feedpulse/feeds.json`. No cloud, no accounts.

---

## Running tests

```bash
pip install pytest
pytest tests/
```

---

## Architecture

```
feedpulse/
  models.py      — FeedConfig, FeedItem, FetchResult dataclasses
  parser.py      — zero-dependency RSS 2.0 + Atom 1.0 XML parser
  fetcher.py     — asyncio + httpx.AsyncClient, Semaphore concurrency
  storage.py     — ~/.feedpulse/feeds.json persistence
  dashboard.py   — Rich Live layout + async watch loop
  summarizer.py  — Claude Haiku streaming summarisation
  cli.py         — argparse CLI entry point
```

---

## License

MIT
