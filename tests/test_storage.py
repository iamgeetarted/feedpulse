"""Tests for feed storage (uses a temp directory to avoid touching ~/.feedpulse)."""

import json
import pytest
from pathlib import Path

import feedpulse.storage as storage_module
from feedpulse.models import FeedConfig


@pytest.fixture(autouse=True)
def tmp_data_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(storage_module, "DATA_DIR", tmp_path)
    monkeypatch.setattr(storage_module, "_FEEDS_FILE", tmp_path / "feeds.json")
    yield tmp_path


def test_load_empty():
    feeds = storage_module.load_feeds()
    assert feeds == []


def test_add_feed():
    cfg = storage_module.add_feed("https://example.com/rss", name="example")
    assert cfg.url == "https://example.com/rss"
    assert cfg.name == "example"
    feeds = storage_module.load_feeds()
    assert len(feeds) == 1
    assert feeds[0].url == "https://example.com/rss"


def test_add_duplicate_raises():
    storage_module.add_feed("https://example.com/rss", name="ex")
    with pytest.raises(ValueError, match="already configured"):
        storage_module.add_feed("https://example.com/rss", name="ex2")


def test_remove_by_url():
    storage_module.add_feed("https://a.com/rss", name="a")
    storage_module.add_feed("https://b.com/rss", name="b")
    result = storage_module.remove_feed("https://a.com/rss")
    assert result is True
    feeds = storage_module.load_feeds()
    assert len(feeds) == 1
    assert feeds[0].name == "b"


def test_remove_by_name():
    storage_module.add_feed("https://c.com/rss", name="c")
    result = storage_module.remove_feed("c")
    assert result is True
    assert storage_module.load_feeds() == []


def test_remove_nonexistent():
    result = storage_module.remove_feed("https://missing.com/rss")
    assert result is False


def test_name_inferred_from_url():
    cfg = storage_module.add_feed("https://news.ycombinator.com/rss")
    assert cfg.name  # non-empty
