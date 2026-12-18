"""PyPI via its official RSS feeds (pypi.org/search and the JSON API are disallowed for
bots in robots.txt). `trending` = newest packages; `search` = newest packages plus latest
releases, filtered by query words. There are no download or popularity numbers."""

from __future__ import annotations

import calendar
import re
from datetime import UTC, datetime

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source

NEW = "https://pypi.org/rss/packages.xml"
UPDATES = "https://pypi.org/rss/updates.xml"


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower()[:200])


def _when(entry) -> datetime | None:
    t = entry.get("published_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), UTC) if t else None


class PyPI(Source):
    """Newest PyPI packages and releases from the RSS feeds; search filters them by words."""

    name = "pypi"
    title = "PyPI"
    homepage = "https://pypi.org"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    via = "feed"
    ttl = 1800

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        items = await self._feed(NEW, new=True)
        return _filter(items, _words(topic or ""))[:limit]

    async def search(self, query: str, limit: int) -> list[Item]:
        words = _words(query)
        if not words:
            return []
        items = await self._feed(NEW, new=True) + await self._feed(UPDATES, new=False)
        seen, out = set(), []
        for it in _filter(items, words):
            if it.title not in seen:
                seen.add(it.title)
                out.append(it)
        return out[:limit]

    async def _feed(self, url: str, new: bool) -> list[Item]:
        resp = await self.http.get(url, check_robots=True)
        items = []
        for e in feedparser.parse(resp.content).entries:
            title, link = e.get("title") or "", e.get("link") or ""
            m = re.match(r"https://pypi\.org/project/([^/]+)/(?:([^/]+)/)?$", link)
            if not title or not m:
                continue
            items.append(
                self.item(
                    title=m.group(1),
                    url=f"https://pypi.org/project/{m.group(1)}/",
                    snippet=(e.get("summary") or "").strip() or None,
                    published=_when(e),
                    extra={"event": "new package" if new else "release",
                           "version": m.group(2) or (None if new else title.split()[-1])},
                )
            )
        return items


def _filter(items: list[Item], words: list[str]) -> list[Item]:
    """Keep items matching at least half the words (rounded up), best matches first."""
    if not words:
        return items
    need = (len(words) + 1) // 2
    scored = []
    for it in items:
        hay = f"{it.title} {it.snippet or ''}".lower()
        score = sum(bool(re.search(rf"\b{w}", hay)) for w in words)
        if score >= need:
            scored.append((score, it))
    scored.sort(key=lambda s: -s[0])
    return [it for _, it in scored]
