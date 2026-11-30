"""Daily smoke probe (CI): latest + breaking + section + article + search
+ sections + health.

Run with:  python tests/smoke_live.py
Exit 0 = site reachable, exit 1 = blocked/error (visible in CI).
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


def main() -> int:
    try:
        latest = json.loads(sabah_latest_news(limit=3))
        assert "error" not in latest, latest.get("error")
        assert latest["count"] == 3
        assert latest["total"] > 100
        breaking = json.loads(sabah_breaking_news(limit=3))
        assert "error" not in breaking, breaking.get("error")
        assert breaking["count"] >= 1
        section = json.loads(sabah_section_news("ekonomi", limit=3))
        assert "error" not in section, section.get("error")
        assert section["count"] == 3
        art = json.loads(sabah_get_article(latest["items"][0]["url"]))
        assert "error" not in art, art.get("error")
        assert art["word_count"] > 20
        # the site's wordCount is its own count — within a couple of
        # words of a naive split (non-breaking spaces, hyphenation)
        assert abs(art["word_count"] - len(art["body"].split())) <= 5
        search = json.loads(sabah_search_news("altın", limit=3))
        assert "error" not in search, search.get("error")
        assert search["scanned"] > 100
        sections = json.loads(sabah_list_sections())
        assert "error" not in sections, sections.get("error")
        assert sections["total"] == 11
        health = json.loads(sabah_health())
        assert health["status"] == "ok", health
        print(
            f"SMOKE OK: latest={latest['total']} items | "
            f"breaking {breaking['items'][0]['time']} "
            f"{breaking['items'][0]['title'][:40]} | "
            f"article {art['word_count']} words | "
            f"search altın={search['total']} | health ok"
        )
        return 0
    except Exception as e:  # noqa: BLE001 — smoke probe reports and exits 1
        print(f"SMOKE FAIL: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
