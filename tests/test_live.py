"""Live tests for sabah_mcp — hit the real www.sabah.com.tr.

Run with:  python -m pytest tests/test_live.py -v
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sabah_mcp.server import (  # noqa: E402
    sabah_breaking_news,
    sabah_get_article,
    sabah_health,
    sabah_latest_news,
    sabah_list_sections,
    sabah_search_news,
    sabah_section_news,
)


def _load(raw: str) -> dict:
    res = json.loads(raw)
    assert "error" not in res, res.get("error")
    return res


def test_live_latest_news():
    res = _load(sabah_latest_news(limit=5))
    assert res["count"] == 5
    assert res["total"] > 100
    first = res["items"][0]
    assert first["title"] and first["url"].startswith("https://www.sabah.com.tr/")
    assert first["published_at"]


def test_live_breaking_news():
    res = _load(sabah_breaking_news(limit=5))
    assert res["count"] >= 1
    first = res["items"][0]
    assert first["time"] and first["title"] and first["url"]
    assert first["url"].startswith("https://www.sabah.com.tr/")
    assert "/trend/galeri/" not in first["url"]


def test_live_section_news():
    res = _load(sabah_section_news("gundem", limit=5))
    assert res["section"] == "gundem"
    assert res["count"] == 5
    assert all(i["title"] and i["url"] for i in res["items"])


def test_live_section_news_bad_section():
    res = json.loads(sabah_section_news("turkiye", limit=5))
    assert "error" in res


def test_live_get_article():
    latest = _load(sabah_latest_news(limit=1))
    art = _load(sabah_get_article(latest["items"][0]["url"]))
    assert art["headline"]
    assert art["body"]
    # the site's wordCount is its own count — within a couple of
    # words of a naive split (non-breaking spaces, hyphenation)
    assert abs(art["word_count"] - len(art["body"].split())) <= 5
    assert art["published_at"]


def test_live_search_news():
    res = _load(sabah_search_news("emekli", limit=5))
    assert res["scanned"] > 100
    assert res["count"] >= 0
    for it in res["items"]:
        assert "emekli" in it["title"].lower() or "Emekli" in it["title"]


def test_live_search_nomatch():
    res = _load(sabah_search_news("zzzzqqq", limit=5))
    assert res["total"] == 0
    assert res["items"] == []


def test_live_list_sections():
    res = _load(sabah_list_sections())
    assert res["total"] == 11
    assert res["sections"][0]["slug"] == "gundem"


def test_live_health():
    res = _load(sabah_health())
    assert res["status"] == "ok", res
