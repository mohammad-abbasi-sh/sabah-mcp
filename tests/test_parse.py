"""Offline tests for sabah_mcp parsers (recorded fixtures, no network).

Fixtures (recorded 2026-11-30 from www.sabah.com.tr, trimmed to the
fragments the parsers read; no API keys in them — verified by grep):
- news-sitemap.xml — /sitemap/news.xml, first 40 of 775 <url> items
  (title + publication_date + lastmod each).
- sondakika.html — /son-dakika-haberleri/, 3 .galleryItem blocks: 2
  real articles (12:24 Yaşam, 12:19 Dünya) + 1 /trend/galeri/
  promo that must be excluded.
- gundem.html — /gundem/ slice with 11 article anchors (dated
  /gundem/2026/11/30/... URLs, title attribute + <em> text).
- article.html — the NewsArticle JSON-LD block of the Mine Tepe
  article (headline, author Yunus Emre KAVAK, section Yaşam,
  wordCount 242, full articleBody).

Run with:  python -m pytest tests/test_parse.py -v
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from sabah_mcp import parse as P  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"


def _read(name: str) -> str:
    return (FIX / name).read_text(encoding="utf-8")


# --- news sitemap ----------------------------------------------------------

def test_news_sitemap():
    res = P.parse_news_sitemap(_read("news-sitemap.xml"))
    assert res["total"] == 40
    first = res["items"][0]
    assert first["title"].startswith("İki çocuk annesi Mine Tepe")
    assert first["section"] == "yasam"
    assert first["published_at"] == "2026-11-30T12:24:34+03:00"
    assert first["url"].endswith("-7712409")
    assert all(it["title"] and it["url"] for it in res["items"])


def test_news_sitemap_empty_raises():
    with pytest.raises(ValueError):
        P.parse_news_sitemap("<urlset></urlset>")


def test_search_news_items():
    res = P.parse_news_sitemap(_read("news-sitemap.xml"))
    assert len(P.search_news_items(res["items"], "emekli")) == 2
    assert len(P.search_news_items(res["items"], "altın")) == 2
    assert P.search_news_items(res["items"], "zzzzqqq") == []
    # Turkish folding: "İ" / "I" insensitivity
    assert len(P.search_news_items(res["items"], "EMEKLİ")) == 2


# --- breaking news ---------------------------------------------------------

def test_breaking_news():
    res = P.parse_breaking_html(_read("sondakika.html"))
    assert res["total"] == 2  # 3 blocks, 1 gallery promo excluded
    first, second = res["items"]
    assert first["time"] == "12:24"
    assert first["date"] == "30 Kasım 2026 | Pazartesi"
    assert first["category"] == "Yaşam"
    assert first["title"].startswith("İki çocuk annesi Mine Tepe")
    assert first["url"].endswith("-7712409")
    assert second["time"] == "12:19"
    assert second["category"] == "Dünya"
    assert "Hindistan" in second["title"]


def test_breaking_news_empty_raises():
    with pytest.raises(ValueError):
        P.parse_breaking_html("<html><body>no items</body></html>")


# --- section listing -------------------------------------------------------

def test_section_listing():
    res = P.parse_section_html(_read("gundem.html"), "gundem")
    assert res["section"] == "gundem"
    assert res["total"] == 11
    first = res["items"][0]
    assert first["title"] == "23 yıl önce işlenen cinayet aydınlatıldı!"
    assert first["url"].startswith("https://www.sabah.com.tr/gundem/2026/11/30/")
    assert all(it["title"] and it["url"] for it in res["items"])


def test_section_listing_empty_raises():
    with pytest.raises(ValueError):
        P.parse_section_html("<html><body>no articles</body></html>", "gundem")


def test_list_sections():
    res = P.list_sections()
    assert res["total"] == 11
    slugs = [s["slug"] for s in res["sections"]]
    assert slugs == [
        "gundem", "ekonomi", "dunya", "spor", "magazin", "yasam",
        "teknoloji", "saglik", "otomobil", "egitim", "finans",
    ]
    assert res["sections"][0]["name_tr"] == "Gündem"


def test_resolve_section():
    assert P.resolve_section("gundem") == "gundem"
    assert P.resolve_section("/ekonomi/") == "ekonomi"
    assert P.resolve_section("https://www.sabah.com.tr/dunya/") == "dunya"
    with pytest.raises(ValueError):
        P.resolve_section("turkiye")  # 404 on the site
    with pytest.raises(ValueError):
        P.resolve_section("https://www.hurriyet.com.tr/gundem/")


# --- article ---------------------------------------------------------------

def test_article():
    res = P.parse_article_html(
        _read("article.html"),
        "https://www.sabah.com.tr/yasam/iki-cocuk-annesi-...-7712409",
    )
    assert res["headline"].startswith("İki çocuk annesi Mine Tepe")
    assert res["author"] == "Yunus Emre KAVAK"
    assert res["section"] == "Yaşam"
    assert res["published_at"] == "2026-11-30T12:24:34+03:00"
    assert res["word_count"] == 242
    assert res["body"].startswith("Olay, 29 Kasım gecesi Maltepe")
    assert res["keywords"] == ["Maltepe", "İstanbul"]
    assert res["image"].startswith("https://iasbh.tmgrup.com.tr/")


def test_article_without_jsonld_raises():
    with pytest.raises(ValueError):
        P.parse_article_html("<html><body>no ld+json</body></html>", "https://x")


def test_tr_fold():
    assert P._tr_fold("İSTANBUL") == P._tr_fold("istanbul")
    assert P._tr_fold("EMEKLİ") == P._tr_fold("emekli")
