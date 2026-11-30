"""MCP server: unofficial read-only access to Sabah (sabah.com.tr) —
one of Turkey's biggest national newspapers (Turkuvaz Media,
founded 1985; ~18M visits/month, SEMrush Oct 2026): latest news,
breaking news, section listings, full article text, title search
and the section directory."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import http as _http
from . import parse as _P

mcp = FastMCP("sabah-mcp")

INSTRUCTIONS = """\
Unofficial read-only MCP server for Sabah (www.sabah.com.tr) — \
one of Turkey's biggest national newspapers (Turkuvaz Media, \
founded 1985; ~18M visits/month): latest news \
(sabah_latest_news, from the Google News sitemap — 775 recent \
items with titles and publication dates), breaking news \
(sabah_breaking_news, timed items from /son-dakika-haberleri/), \
one section's listing (sabah_section_news — gundem, ekonomi, \
dunya, spor, magazin, yasam, teknoloji, saglik, otomobil, egitim, \
finans), full article text (sabah_get_article — headline, author, \
dates, section, description, full body and word count from the \
NewsArticle JSON-LD), title search (sabah_search_news — a scan \
over the sitemap's recent items, since the site's own /arama/ is \
disallowed in robots.txt and returns a shell) and the section \
directory (sabah_list_sections). Article URLs come in two forms — \
/{section}/{slug}-{id} and /{section}/YYYY/MM/DD/{slug} — pass a \
full URL from a listing to sabah_get_article. Gallery promos \
(/trend/galeri/...) and hub links are excluded from listings; \
video (/video/) and columnists (/yazarlar/) are not covered. No \
login, no API key. Read-only; transport uses Chrome TLS \
impersonation (the news sitemap refuses plain requests with HTTP \
403); requests are spaced ~0.8s apart. Built by Mohammad Abbasi \
(mohammad-abbasi-sh) — https://almanibama.ir · https://mabbasi.ir \
— Turkey MCP factory.\
"""

_SOURCE = "www.sabah.com.tr"
_DISCLAIMER = (
    "Unofficial read-only Sabah data from the site's public pages; "
    "verify anything quotable on the official site before publishing."
)


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


def _limit(limit: int) -> int:
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 10
    return max(1, min(limit, 50))


@mcp.tool()
def sabah_latest_news(limit: int = 20) -> str:
    """Sabah's latest news from the Google News sitemap.

    limit: how many of the ~775 recent items to return (1-50,
    default 20). Returns each item's title, URL, section and
    publication date, newest first."""
    try:
        res = _P.parse_news_sitemap(_http.fetch_news_sitemap_xml())
        res["items"] = res["items"][: _limit(limit)]
        res["count"] = len(res["items"])
        return _ok(res)
    except (ValueError, _http.SabahError) as e:
        return _err(e)


@mcp.tool()
def sabah_breaking_news(limit: int = 20) -> str:
    """Sabah's breaking news (son dakika) with times.

    limit: how many items to return (1-50, default 20). Returns each
    item's time (HH:MM, Turkey time), date, category, title and URL.
    Gallery promos and hub links are excluded — only articles."""
    try:
        res = _P.parse_breaking_html(_http.fetch_breaking_html())
        res["items"] = res["items"][: _limit(limit)]
        res["count"] = len(res["items"])
        return _ok(res)
    except (ValueError, _http.SabahError) as e:
        return _err(e)


@mcp.tool()
def sabah_section_news(section: str, limit: int = 20) -> str:
    """One Sabah section's latest articles.

    section: a slug from sabah_list_sections, e.g. "gundem",
    "ekonomi", "dunya", "spor", "magazin", "yasam". limit: how many
    to return (1-50, default 20). Returns each article's title and
    URL."""
    try:
        slug = _P.resolve_section(section)
        res = _P.parse_section_html(_http.fetch_section_html(slug), slug)
        res["items"] = res["items"][: _limit(limit)]
        res["count"] = len(res["items"])
        return _ok(res)
    except (ValueError, _http.SabahError) as e:
        return _err(e)


@mcp.tool()
def sabah_get_article(article: str) -> str:
    """Full text of one Sabah article.

    article: a full sabah.com.tr article URL or site path, e.g.
    "https://www.sabah.com.tr/yasam/iki-cocuk-annesi-...-7712409"
    or "/gundem/2026/11/30/fon-sorusturmasinda-yeni-gelisme-14-gozalti"
    (find one with sabah_latest_news, sabah_breaking_news or
    sabah_section_news first). Returns headline, author, section,
    publication and modification dates, description, the full article
    body, word count, image URL and keywords."""
    try:
        value = (article or "").strip()
        if not value:
            raise ValueError("article must not be empty")
        page = _http.fetch_article_html(value)
        url = value if value.startswith("http") else _P.BASE + (
            value if value.startswith("/") else "/" + value
        )
        return _ok(_P.parse_article_html(page, url))
    except (ValueError, _http.SabahError) as e:
        return _err(e)


@mcp.tool()
def sabah_search_news(query: str, limit: int = 20) -> str:
    """Search Sabah's recent news by title.

    query: Turkish keywords, e.g. "emekli", "altın", "deprem".
    limit: how many matches to return (1-50, default 20). The site's
    own /arama/ is disallowed in robots.txt and returns a shell, so
    search scans the Google News sitemap's recent items (about the
    last 2 days) — older news is not searchable. Matching is a
    Turkish-aware substring match on titles."""
    try:
        query = (query or "").strip()
        if not query:
            raise ValueError("query must not be empty")
        res = _P.parse_news_sitemap(_http.fetch_news_sitemap_xml())
        hits = _P.search_news_items(res["items"], query)
        return _ok(
            {
                "query": query,
                "scanned": res["total"],
                "total": len(hits),
                "count": min(len(hits), _limit(limit)),
                "items": hits[: _limit(limit)],
            }
        )
    except (ValueError, _http.SabahError) as e:
        return _err(e)


@mcp.tool()
def sabah_list_sections() -> str:
    """Sabah's news sections.

    Returns the verified sections (each probed HTTP 200) with their
    Turkish and English names, slug and URL. Use a slug with
    sabah_section_news. No arguments."""
    return _ok(_P.list_sections())


@mcp.tool()
def sabah_health() -> str:
    """Check whether Sabah is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall or
    rate limit) or error, plus the HTTP status and the probed URL.
    Two polite requests (news sitemap + one section); it fetches no
    article detail."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    import sys

    sys.exit(main())
