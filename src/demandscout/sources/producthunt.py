"""Product Hunt: today's launches from the public Atom feed (robots.txt checked)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime
from typing import Any

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source
from ..relevance import keywords

FEED = "https://www.producthunt.com/feed"
_TAG = re.compile(r"<[^>]+>")
_PARA = re.compile(r"<p[^>]*>(.*?)</p>", re.S | re.I)


def _summary(raw: str | None) -> str | None:
    """The tagline: the first paragraph, without the "Discussion | Link" footer."""
    if not raw:
        return None
    for para in _PARA.findall(raw):
        text = " ".join(html.unescape(_TAG.sub(" ", para)).split())
        if text and text.replace(" ", "") not in ("Discussion|Link",):
            return text
    text = " ".join(html.unescape(_TAG.sub(" ", raw)).split())
    return text.replace("Discussion | Link", "").strip() or None


def _date(entry: Any) -> datetime | None:
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime(*parsed[:6], tzinfo=UTC) if parsed else None


class ProductHunt(Source):
    name = "producthunt"
    title = "Product Hunt"
    homepage = "https://www.producthunt.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMPETITORS})
    via = "feed"
    ttl = 1800

    async def _entries(self) -> list[Item]:
        response = await self.http.get(FEED, check_robots=True)
        parsed = feedparser.parse(response.text)
        items = []
        for e in parsed.entries:
            title = (e.get("title") or "").strip()
            url = e.get("link") or ""
            if not title or not url.startswith("http"):
                continue
            raw = e.get("summary") or ""
            if not raw and e.get("content"):
                raw = e["content"][0].get("value") or ""
            post_id = (e.get("id") or "").rsplit("/", 1)[-1]
            items.append(
                self.item(
                    title=html.unescape(title),
                    url=url,
                    snippet=_summary(raw),
                    author=e.get("author"),
                    published=_date(e),
                    extra={"post_id": post_id or None},
                )
            )
        return items

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        if topic:
            return await self.search(topic, limit)
        return (await self._entries())[:limit]

    async def search(self, query: str, limit: int) -> list[Item]:
        words = [w for w in keywords(query[:200]) if len(w) >= 3]
        if not words:
            return []
        scored = []
        for item in await self._entries():
            haystack = f"{item.title} {item.snippet or ''}".lower()
            n = sum(bool(re.search(rf"\b{re.escape(w)}", haystack)) for w in words)
            if n:
                scored.append((n, item))
        # Most keywords matched first; the feed's own order breaks ties (sort is stable).
        scored.sort(key=lambda pair: -pair[0])
        return [item for _, item in scored[:limit]]

    async def competitors(self, idea: str, limit: int) -> list[Item]:
        return await self.search(idea, limit)
