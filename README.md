# feedpulse

**Real-time RSS/Atom feed monitor — async engine, live Rich dashboard, AI summaries.**

## What's New in v1.3.0

### Feed response cache — `feedpulse cache`

feedpulse now caches raw HTTP responses to `~/.feedpulse/cache/` with a 5-minute TTL. Repeated `fetch` or `watch` calls within the window skip the network entirely, making the dashboard snappy and reducing server load. The `--no-cache` flag on `fetch`, `watch`, and `digest` forces a live pull.

```bash
feedpulse cache stats   # show entry count + disk usage
feedpulse cache clear   # wipe all cached responses
feedpulse fetch --no-cache         # bypass cache for this run
feedpulse watch --no-cache         # always fetch live
```

### AI daily digest — `feedpulse digest`

Fetches all new items since the last run, then streams a concise daily digest through Claude Haiku — grouped by topic, with a bold one-line headline. Perfect as a morning briefing. Requires `ANTHROPIC_API_KEY`.

```bash
export ANTHROPIC_API_KEY=sk-ant-...
feedpulse digest
feedpulse digest --limit 30   # include up to 30 new items
feedpulse digest --no-cache   # force fresh fetch before digesting
```

```
──────────────── feedpulse digest  14 new items ────────────────
**AI and Security Dominate This Morning's Tech News**

The most notable development is OpenAI's new API pricing announcement
(Hacker News), which cuts costs by 40% for GPT-4o — developers are
already recalculating their budgets. On the security front, The Register
reports a critical zero-day in a popular VPN client affecting millions.
Ars Technica covers the new chip benchmarks showing a 35% rasterization
uplift. Several HN threads discuss the implications of Claude 3.5 Sonnet
for code generation workflows. Overall a heavy AI/infra news cycle.
```

### OPML import/export — `feedpulse opml`

Import feed subscriptions from any RSS reader that exports OPML (Feedly, NetNewsWire, NewsBlur, etc.), or export your feedpulse feeds to share with others.

```bash
# Export your feeds as OPML
feedpulse opml export                        # stdout
feedpulse opml export --output feeds.opml   # to file

# Import from another reader's OPML export
feedpulse opml import feedly-export.opml
# → Imported 12 feed(s)  (2 already existed)
```

The exported OPML is valid OPML 2.0 and imports cleanly into Feedly, NetNewsWire, and similar readers.

---

`feedpulse` fetches all your configured feeds concurrently with an async httpx engine, renders results in a live Rich terminal dashboard that auto-refreshes, and lets you stream a Claude AI summary of any article with one command.

---

## What's New in v1.2.0

### New-item detection — `[NEW]` badges
feedpulse now tracks every GUID it has seen (in `~/.feedpulse/seen.json`). Items that have never been shown before get a green **[NEW]** badge in both `fetch` and `watch` mode. The status bar shows the total count of new items at a glance.

```bash
feedpulse fetch
# ╭─ feedpulse ─────────────────────────────────╮
# │ hn   [NEW] Ask HN: How do you do X?   2m ago │
# │ hn          Show HN: My side project   1h ago │
# │ ars  [NEW] New chip benchmark leaks   5m ago  │
# ╰─────────────────────────────────────────────╯
#   3 feeds  25 items  2 new
```

### Keyword filtering — `--keyword`
Pass a comma-separated list of keywords to `fetch` or `watch`. Only matching items are shown, and matching titles are highlighted in amber. Perfect for tracking specific topics across many feeds.

```bash
feedpulse fetch --keyword "python,security"
feedpulse watch --keyword "AI,LLM,GPT" --interval 60
```

### Export command — `feedpulse export`
Dump all current feed items to JSON, CSV, or Markdown with one command. Pipe to files, spreadsheets, or CI reports.

```bash
# JSON (default)
feedpulse export > items.json

# CSV for pandas / spreadsheets
feedpulse export --format csv --output items.csv

# Markdown digest
feedpulse export --format markdown > DIGEST.md
feedpulse export --format markdown --output digest.md
```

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
feedpulse fetch --limit 5              # 5 items per feed
feedpulse fetch --keyword "python"     # only python-related items
```

```
╭─ feedpulse ──────────────────────────────────────────────────────────────────╮
│ Feed          Title                                              Age      ms  │
│ hn   [NEW]    Ask HN: What's your current side project?        2m ago   312  │
│ hn            Show HN: I built a tool that…                    3h ago        │
│ ars  [NEW]    Mars sample return mission gets a new timeline   1h ago   289  │
│ register      UK fintech startup raises £40M Series B          4h ago   401  │
╰──────────────────────────────────────────────────────────────────────────────╯
  3 feeds  25 items fetched  2 new
```

### Live dashboard (auto-refreshing)

```bash
feedpulse watch                          # refresh every 60s (default)
feedpulse watch --interval 120           # refresh every 2 minutes
feedpulse watch --limit 8                # show 8 items per feed
feedpulse watch --keyword "AI,security"  # highlight matching items only
```

The dashboard is a full-screen Rich `Live` layout that updates the table in place every second and re-fetches feeds on the configured interval. New items since the last run are badged **[NEW]** in green. Press `Ctrl-C` to exit.

```
╭─ feedpulse  live feed monitor ───────────────────────────────────────────────╮
│ Feed          Title                                              Age      ms  │
│ ars  [NEW]    New GPU benchmark results leak ahead of launch   12m ago  301  │
│ hn            Ask HN: Best resources for learning compilers?   34m ago  289  │
│ hn            OpenAI announces new API pricing                 55m ago       │
│ register      Chip shortage easing say analysts                1h ago   412  │
╰──────────────────────────────────────────────────────────────────────────────╯
  3 feeds OK  25 items  1 new  refreshed 8s ago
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

### Export items

```bash
# JSON array of all items
feedpulse export --format json > items.json

# CSV (feed, title, link, summary, published, is_new)
feedpulse export --format csv --output items.csv

# Markdown digest with hyperlinked titles
feedpulse export --format markdown > DIGEST.md
```

### Remove a feed

```bash
feedpulse remove hn
feedpulse remove https://news.ycombinator.com/rss
```

---

## Configuration

Feeds are stored in `~/.feedpulse/feeds.json`. Seen item GUIDs are tracked in `~/.feedpulse/seen.json`. No cloud, no accounts.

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
  models.py      — FeedConfig, FeedItem (+ is_new flag), FetchResult dataclasses
  parser.py      — zero-dependency RSS 2.0 + Atom 1.0 XML parser
  fetcher.py     — asyncio + httpx.AsyncClient, Semaphore concurrency, cache integration
  cache.py       — disk-based HTTP response cache with TTL (NEW in v1.3)
  storage.py     — feeds.json + seen.json persistence, mark_seen()
  dashboard.py   — Rich Live layout, [NEW] badges, keyword highlight
  exporter.py    — JSON / CSV / Markdown serialisers
  summarizer.py  — Claude Haiku streaming summarisation
  cli.py         — argparse CLI (add/remove/list/fetch/watch/summarize/export/digest/opml/cache)
```

---

## License

MIT
