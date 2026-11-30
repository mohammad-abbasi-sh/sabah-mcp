# sabah-mcp

Unofficial read-only MCP server for **Sabah** (sabah.com.tr) — one of Turkey's biggest national newspapers (Turkuvaz Media, founded 1985; ~18M visits/month, SEMrush Oct 2026): latest news, breaking news, section listings, full article text and title search.

mcp-name: io.github.mohammad-abbasi-sh/sabah-mcp

## Tools

| Tool | What it does |
| --- | --- |
| `sabah_latest_news` | Latest news from the Google News sitemap (~775 recent items): title, URL, section, publication date. Newest first. |
| `sabah_breaking_news` | Breaking news (son dakika) with times: time (HH:MM, Turkey time), date, category, title, URL. |
| `sabah_section_news` | One section's latest articles (e.g. `gundem`, `ekonomi`, `dunya`, `spor`, `magazin`, `yasam`): title + URL. |
| `sabah_get_article` | Full text of one article (URL or path): headline, author, section, publication/modification dates, description, full body, word count, image URL, keywords. |
| `sabah_search_news` | Search recent news by title (Turkish keywords, e.g. `emekli`, `altın`, `deprem`). Scans the sitemap's recent items. |
| `sabah_list_sections` | The verified news sections (11): Turkish + English names, slug, URL. |
| `sabah_health` | Reachability check (news sitemap + one section). |

## Install

Requires Python 3.10+. The package is published on PyPI (pending publisher setup — see below); once live:

```bash
uvx sabah-mcp
```

Claude Desktop (`claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "sabah": {
      "command": "uvx",
      "args": ["sabah-mcp"]
    }
  }
}
```

No login, no API key. Read-only: the server only fetches public pages.

## For AI agents

- Search is Turkish: use Turkish keywords (`emekli`, not `retiree`). Search scans the Google News sitemap's recent items (about the last 2 days) — older news is not searchable, because the site's own `/arama/` is disallowed in robots.txt and returns a shell.
- Article URLs come in two forms — `/{section}/{slug}-{id}` and `/{section}/YYYY/MM/DD/{slug}` — pass a full URL from a listing to `sabah_get_article`.
- The site's `wordCount` field is the article body's word count (verified within a word or two of a naive split).
- Gallery promos (`/trend/galeri/...`) and hub links are excluded from listings. Video (`/video/`) and columnists (`/yazarlar/`) are not covered.
- Every response includes `fetched_at` (UTC) and `source`.

## How it works

- Latest news and search come from the Google News sitemap (`/sitemap/news.xml`, 775 items with titles and publication dates). The sitemap refuses plain requests with HTTP 403, so all transport uses Chrome TLS impersonation (curl-cffi).
- Breaking news comes from `/son-dakika-haberleri/` (`.galleryItem` blocks with time, date, category and the figcaption title link).
- Section listings come from the server-rendered section pages (`/{section}/` — article anchors carry the full title in their `title` attribute).
- Articles come from the `NewsArticle` JSON-LD block (headline, author, dates, description, `articleBody`, `wordCount`, image, keywords).
- Requests are spaced ~0.8s apart and retried once with another fingerprint on 403/429.

## Caveats

- The news sitemap covers roughly the last 2 days — `sabah_search_news` cannot find older articles.
- `/turkiye/` and `/politika/` return 404 on the site; they are not sections.
- News moves fast: a breaking item's time is Turkey time (UTC+3) on the publication date shown.

## License

[PolyForm Noncommercial 1.0.0](https://polyformproject.org/licenses/noncommercial/1.0.0/) — free for personal and non-commercial use; commercial use needs a separate license.

Built by [Mohammad Abbasi](https://github.com/mohammad-abbasi-sh) — [Almanibama](https://almanibama.ir) · [mabbasi.ir](https://mabbasi.ir)
