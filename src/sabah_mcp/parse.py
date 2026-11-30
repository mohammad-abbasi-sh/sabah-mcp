"""Parsers for sabah_mcp — Sabah news sitemap, breaking-news page,
section listings and article JSON-LD. Stdlib only.
"""
from __future__ import annotations

import html as _html
import json
import re
from urllib.parse import urlparse

BASE = "https://www.sabah.com.tr"

# --- generic helpers -------------------------------------------------------

_TR_FOLD = str.maketrans(
    {
        "İ": "i",
        "I": "ı",
        "Ş": "ş",
        "Ğ": "ğ",
        "Ü": "ü",
        "Ö": "ö",
        "Ç": "ç",
    }
)


def _tr_fold(text: str) -> str:
    """Turkish-aware case folding for substring matching."""
    return text.translate(_TR_FOLD).casefold()


def _strip_tags(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", _html.unescape(text)).strip()


def _section_of(url: str) -> str | None:
    try:
        path = urlparse(url).path.strip("/")
    except ValueError:
        return None
    if not path:
        return None
    return path.split("/")[0]


# --- news sitemap ----------------------------------------------------------

_URL_RE = re.compile(r"<url>(.*?)</url>", re.S)
_LOC_RE = re.compile(r"<loc>([^<]+)</loc>")
_TITLE_RE = re.compile(r"<news:title><!\[CDATA\[(.*?)\]\]></news:title>", re.S)
_TITLE_PLAIN_RE = re.compile(r"<news:title>([^<]+)</news:title>")
_DATE_RE = re.compile(r"<news:publication_date>([^<]+)</news:publication_date>")
_LASTMOD_RE = re.compile(r"<lastmod>([^<]+)</lastmod>")


def parse_news_sitemap(xml: str) -> dict:
    """Parse the Google News sitemap (/sitemap/news.xml).

    Returns {"total": N, "items": [{"title", "url", "section",
    "published_at", "lastmod"}]} — newest first as served. Raises
    ValueError when no items are found.
    """
    items = []
    for m in _URL_RE.finditer(xml):
        block = m.group(1)
        loc = _LOC_RE.search(block)
        if not loc:
            continue
        url = loc.group(1).strip()
        tm = _TITLE_RE.search(block) or _TITLE_PLAIN_RE.search(block)
        title = _html.unescape(tm.group(1)).strip() if tm else None
        dm = _DATE_RE.search(block)
        lm = _LASTMOD_RE.search(block)
        if not title:
            continue
        items.append(
            {
                "title": title,
                "url": url,
                "section": _section_of(url),
                "published_at": dm.group(1).strip() if dm else None,
                "lastmod": lm.group(1).strip() if lm else None,
            }
        )
    if not items:
        raise ValueError("no news items found in the sitemap")
    return {"total": len(items), "items": items}


def search_news_items(items: list[dict], query: str) -> list[dict]:
    """Turkish-folded substring search over sitemap titles.

    The site's own /arama/ is disallowed in robots.txt and returns a
    shell — search is a scan over the sitemap's recent items, so only
    the last ~2 days of news are searchable.
    """
    folded = _tr_fold(query.strip())
    if not folded:
        return []
    return [it for it in items if folded in _tr_fold(it["title"])]


# --- breaking news ---------------------------------------------------------

_GALLERY_SPLIT = re.compile(r'<div class="galleryItem[^"]*">')
_TIME_RE = re.compile(r'<span class="time">(\d{2}:\d{2})</span>')
_DATE_SPAN_RE = re.compile(r'<span class="date">\s*\|([^<]+)</span>')
_CAT_RE = re.compile(
    r'last-minute-item-info-category[^>]*>.*?<strong>([^<]+)</strong>', re.S
)
_HEADING_RE = re.compile(r'<span class="heading">(.*?)</span>', re.S)
_FIG_LINK_RE = re.compile(
    r'<a[^>]*href="(/[^"]+)"[^>]*>\s*<span class="heading">', re.S
)
_ARTICLE_HREF_RE = re.compile(
    r'<a[^>]*href="((?:/gundem|/ekonomi|/dunya|/spor|/magazin|/yasam|/teknoloji|/saglik|/otomobil|/egitim|/finans)/[^"]+)"'
)
# an article URL is dated (/{section}/2026/11/30/{slug}) or ends in
# "-{id}"; gallery promos (/trend/galeri/...) and hub links
# (/spor/futbol) are not articles and are excluded
_ARTICLE_URL_RE = re.compile(
    r"^/(?:gundem|ekonomi|dunya|spor|magazin|yasam|teknoloji|saglik|otomobil|egitim|finans)"
    r"/(?:\d{4}/\d{2}/\d{2}/[^/]+|[^/]+-\d+)$"
)


def parse_breaking_html(html: str) -> dict:
    """Parse the breaking-news page (/son-dakika-haberleri/).

    Each .galleryItem block carries a time, a date ("30 Kasım 2026 |
    Pazartesi"), a category, a figure image link and a figcaption
    title link whose text starts with a <span class="heading">.
    Gallery promos (/trend/galeri/...) and hub links (/spor/futbol)
    are not articles and are excluded. Returns {"total": N, "items":
    [{"time", "date", "category", "title", "url"}]}. Raises
    ValueError when no items are found.
    """
    parts = _GALLERY_SPLIT.split(html)
    items = []
    seen: set[str] = set()
    for body in parts[1:]:  # parts[0] is the page head/CSS
        tm = _TIME_RE.search(body)
        dm = _DATE_SPAN_RE.search(body)
        cm = _CAT_RE.search(body)
        hm = _HEADING_RE.search(body)
        lm = _FIG_LINK_RE.search(body)
        url = lm.group(1) if lm else None
        if url is None:
            am = _ARTICLE_HREF_RE.search(body)
            url = am.group(1) if am else None
        if not url or not _ARTICLE_URL_RE.match(url) or url in seen:
            continue
        seen.add(url)
        title = _strip_tags(hm.group(1)) if hm else None
        items.append(
            {
                "time": tm.group(1) if tm else None,
                "date": dm.group(1).strip() if dm else None,
                "category": _html.unescape(cm.group(1)).strip() if cm else None,
                "title": title,
                "url": f"{BASE}{url}" if url.startswith("/") else url,
            }
        )
    if not items:
        raise ValueError("no breaking-news items found on the page")
    return {"total": len(items), "items": items}


# --- section listings ------------------------------------------------------

_SECTIONS = (
    ("gundem", "Gündem", "Agenda"),
    ("ekonomi", "Ekonomi", "Economy"),
    ("dunya", "Dünya", "World"),
    ("spor", "Spor", "Sports"),
    ("magazin", "Magazin", "Magazine"),
    ("yasam", "Yaşam", "Life"),
    ("teknoloji", "Teknoloji", "Technology"),
    ("saglik", "Sağlık", "Health"),
    ("otomobil", "Otomobil", "Cars"),
    ("egitim", "Eğitim", "Education"),
    ("finans", "Finans", "Finance"),
)
SECTION_SLUGS = {slug for slug, _, _ in _SECTIONS}


def list_sections() -> dict:
    """The verified news sections (each probed HTTP 200 on 2026-11-30).

    /turkiye/ and /politika/ 404; /yazarlar/, /video/ and /galeri/
    exist but are columnists / video / galleries, not news listings,
    so they are not offered as sections.
    """
    return {
        "sections": [
            {
                "slug": slug,
                "name_tr": name_tr,
                "name_en": name_en,
                "url": f"{BASE}/{slug}/",
            }
            for slug, name_tr, name_en in _SECTIONS
        ],
        "total": len(_SECTIONS),
    }


def resolve_section(value: str) -> str:
    """Resolve a section reference to a slug.

    Accepts a bare slug ("gundem"), a site path ("/gundem/") or a
    full sabah.com.tr section URL. Raises ValueError otherwise.
    """
    v = (value or "").strip()
    if v.startswith("http"):
        parsed = urlparse(v)
        if "sabah.com.tr" not in parsed.netloc:
            raise ValueError("section must be a sabah.com.tr URL or slug")
        v = parsed.path
    slug = v.strip().strip("/")
    if slug not in SECTION_SLUGS:
        raise ValueError(
            "unknown section — find one with sabah_list_sections first "
            "(e.g. 'gundem', 'ekonomi', 'dunya')"
        )
    return slug


def parse_section_html(html: str, section: str) -> dict:
    """Parse a section listing page (/{section}/).

    Article anchors carry the full title in their title attribute
    and an <em> with the same text; URLs are either dated
    (/{section}/2026/11/30/{slug}) or plain
    (/{section}/{slug}-{id}). Returns {"section", "total", "items":
    [{"title", "url"}]}. Raises ValueError when no articles are found.
    """
    items = []
    seen: set[str] = set()
    pat = re.compile(
        r'<a[^>]*href="(/' + re.escape(section) + r'/[^"]+)"'
        r'[^>]*?(?:title="([^"]*)")?[^>]*>(.*?)</a>',
        re.S,
    )
    for m in pat.finditer(html):
        href, title_attr, inner = m.group(1), m.group(2), m.group(3)
        if href in seen:
            continue
        title = _html.unescape(title_attr).strip() if title_attr else ""
        if not title:
            title = _strip_tags(inner)
        if not title:
            continue
        seen.add(href)
        items.append({"title": title, "url": f"{BASE}{href}"})
    if not items:
        raise ValueError(f"no articles found on the /{section}/ page")
    return {"section": section, "total": len(items), "items": items}


# --- article ---------------------------------------------------------------

_LD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>', re.S
)


def _author_name(author) -> str | None:
    if isinstance(author, dict):
        return author.get("name")
    if isinstance(author, list):
        names = [a.get("name") for a in author if isinstance(a, dict) and a.get("name")]
        return ", ".join(names) if names else None
    if isinstance(author, str):
        return author
    return None


def _image_url(image) -> str | None:
    if isinstance(image, dict):
        return image.get("contentUrl") or image.get("url")
    if isinstance(image, list) and image:
        return _image_url(image[0])
    if isinstance(image, str):
        return image
    return None


def parse_article_html(html: str, url: str) -> dict:
    """Parse an article page from its NewsArticle JSON-LD block.

    Returns headline, author, dates, section, description, the full
    article body, word count (the site's own wordCount field —
    verified within a word or two of a naive split of the body —
    falling back to a computed count), image URL and keywords. Raises
    ValueError when the JSON-LD block is missing.
    """
    data = None
    for m in _LD_RE.finditer(html):
        try:
            obj = json.loads(m.group(1))
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict) and obj.get("@type") == "NewsArticle":
            data = obj
            break
    if data is None:
        raise ValueError("no NewsArticle JSON-LD found on the article page")
    body = (data.get("articleBody") or "").strip()
    word_count = data.get("wordCount")
    try:
        word_count = int(word_count)
    except (TypeError, ValueError):
        word_count = len(body.split()) if body else None
    keywords = data.get("keywords")
    if isinstance(keywords, str):
        keywords = [k.strip() for k in keywords.split(",") if k.strip()]
    return {
        "headline": data.get("headline"),
        "url": url,
        "author": _author_name(data.get("author")),
        "section": data.get("articleSection"),
        "published_at": data.get("datePublished") or data.get("dateCreated"),
        "modified_at": data.get("dateModified"),
        "description": data.get("description"),
        "body": body,
        "word_count": word_count,
        "image": _image_url(data.get("image")),
        "keywords": keywords or None,
    }
