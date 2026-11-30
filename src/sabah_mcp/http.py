"""HTTP layer for sabah_mcp — Chrome TLS impersonation required.

www.sabah.com.tr answers plain curl with HTTP 200 on most pages
(homepage, /son-dakika-haberleri/, section pages, article pages),
but the Google News sitemap (/sitemap/news.xml) returns HTTP 403 to
plain curl and needs curl-cffi chrome131 impersonation, so every
request goes through curl-cffi for one consistent transport. The
site is server-rendered: the breaking-news page lists timed items
(.galleryItem blocks with .time + category + date), section pages
(/gundem/, /ekonomi/, ...) list article anchors with title
attributes, article pages carry a full NewsArticle JSON-LD block
(headline, author, dates, description, articleBody, wordCount),
and the news sitemap carries 775 recent items with titles and
publication dates. No login, no API key, no cookies needed.
Requests are kept gentle (one at a time, ~0.8s apart) and read-only.
"""
from __future__ import annotations

import time
from urllib.parse import quote_plus, urlparse

from curl_cffi import requests as _r

BASE = "https://www.sabah.com.tr"
TIMEOUT = 60.0
MIN_INTERVAL = 0.8  # seconds between requests — be polite

_HEADERS = {
    "Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8",
    "Referer": "https://www.sabah.com.tr/",
}
_last_fetch = 0.0


class SabahError(RuntimeError):
    pass


_PROFILES = ("chrome131", "chrome120", "safari17_0")
_MAX_ATTEMPTS = 2  # one retry with the next profile
_RETRY_BACKOFF = 1.0  # seconds between attempts
_profile_idx = 0  # sticky: profile that last succeeded


def _request(url: str, headers: dict, timeout: float = TIMEOUT):
    """GET with fingerprint rotation.

    Starts at the sticky profile (chrome131 on a fresh process), retries
    once with the next profile on HTTP 403/429 or a transport error, then
    returns the last response (so the caller raises the specific 403/429
    error) or raises a network error if every attempt failed at the
    transport.
    """
    global _profile_idx
    last_exc: Exception | None = None
    for k in range(_MAX_ATTEMPTS):
        profile = _PROFILES[(_profile_idx + k) % len(_PROFILES)]
        try:
            resp = _r.get(url, impersonate=profile, headers=headers, timeout=timeout)
        except Exception as e:
            last_exc = e
            if k + 1 < _MAX_ATTEMPTS:
                time.sleep(_RETRY_BACKOFF)
                continue
            raise SabahError(f"network error fetching {url}: {e}") from e
        if resp.status_code in (403, 429):
            if k + 1 < _MAX_ATTEMPTS:
                time.sleep(_RETRY_BACKOFF)
                continue
            return resp
        _profile_idx = (_profile_idx + k) % len(_PROFILES)
        return resp
    raise SabahError(f"network error fetching {url}: {last_exc}") from last_exc


def _get_resp(url: str, headers: dict | None = None, timeout: float = TIMEOUT):
    """Rate-limited GET returning the raw response (no status checks)."""
    global _last_fetch
    wait = MIN_INTERVAL - (time.monotonic() - _last_fetch)
    if wait > 0:
        time.sleep(wait)
    try:
        resp = _request(url, headers or _HEADERS, timeout=timeout)
    except SabahError:
        raise
    except Exception as e:
        raise SabahError(f"network error fetching {url}: {e}") from e
    finally:
        _last_fetch = time.monotonic()
    return resp


def _get(url: str, headers: dict | None = None, timeout: float = TIMEOUT) -> str:
    resp = _get_resp(url, headers, timeout=timeout)
    if resp.status_code == 403:
        raise SabahError(
            "sabah.com.tr refused the request (HTTP 403, bot wall) — try again later"
        )
    if resp.status_code == 429:
        raise SabahError(
            "sabah.com.tr rate-limited the request (HTTP 429) — try again later"
        )
    if resp.status_code == 404:
        raise SabahError(f"page not found (HTTP 404): {url}")
    if resp.status_code != 200:
        raise SabahError(f"unexpected HTTP {resp.status_code} fetching {url}")
    return resp.text


def fetch_news_sitemap_xml() -> str:
    """The Google News sitemap (/sitemap/news.xml) — 775 recent items
    with title + publication date. Needs TLS impersonation (plain curl
    gets HTTP 403)."""
    return _get(f"{BASE}/sitemap/news.xml", timeout=90.0)


def fetch_breaking_html() -> str:
    """The breaking-news page (/son-dakika-haberleri/) — timed
    .galleryItem blocks with category + date."""
    return _get(f"{BASE}/son-dakika-haberleri/")


def fetch_section_html(section: str) -> str:
    """One section's listing page (/{section}/), e.g. /gundem/."""
    section = section.strip().strip("/")
    return _get(f"{BASE}/{section}/")


def fetch_article_html(article: str) -> str:
    """An article page.

    article: a full sabah.com.tr article URL or site path, e.g.
    "/yasam/iki-cocuk-annesi-...-7712409" or
    "/gundem/2026/11/30/fon-sorusturmasinda-yeni-gelisme-14-gozalti".
    """
    path = article.strip()
    if path.startswith("http"):
        parsed = urlparse(path)
        if "sabah.com.tr" not in parsed.netloc:
            raise SabahError("article must be a sabah.com.tr URL or path")
        path = parsed.path
    if not path.startswith("/"):
        path = "/" + path
    return _get(f"{BASE}{path}")


def fetch_home_html() -> str:
    return _get(f"{BASE}/")


def health_check() -> dict:
    """Two polite probes of the source site (news sitemap + one section).

    Returns {"status": "ok"|"blocked"|"error", "http_status": int|None,
    "url": ..., "detail": ...}. Used by the `sabah_health` tool.
    """
    url = f"{BASE}/sitemap/news.xml"
    try:
        fetch_news_sitemap_xml()
        fetch_section_html("gundem")
    except SabahError as e:
        msg = str(e)
        if "403" in msg:
            return {"status": "blocked", "http_status": 403, "url": url, "detail": msg}
        if "429" in msg:
            return {"status": "blocked", "http_status": 429, "url": url, "detail": msg}
        return {"status": "error", "http_status": None, "url": url, "detail": msg}
    return {"status": "ok", "http_status": 200, "url": url}
