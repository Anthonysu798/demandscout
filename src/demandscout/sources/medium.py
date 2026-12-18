"""Medium: public tag RSS feeds (`medium.com/feed/tag/<tag>`). No search API exists:
`search` reads the feed of the first query word as a tag."""

from __future__ import annotations

import calendar
import html
import re
from datetime import UTC, datetime

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source

FEED = "https://medium.com/feed/tag/{}"
DEFAULT_TAG = "startup"
_TAG = re.compile(r"<[^>]+>")


def _slug(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower()[:200])
    return words[0] if words else ""


def _text(raw: str | None) -> str | None:
    if not raw:
        return None
    m = re.search(r'class="medium-feed-snippet">(.*?)</p>', raw, re.S)
    text = " ".join(html.unescape(_TAG.sub(" ", m.group(1) if m else raw)).split())
    return text or None


def _when(entry) -> datetime | None:
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), UTC) if t else None


class Medium(Source):
    """Medium tag feeds. Search = feed of the first query word used as a tag."""

    name = "medium"
    title = "Medium"
    homepage = "https://medium.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    via = "feed"
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        return await self._feed((topic and _slug(topic)) or DEFAULT_TAG, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        tag = _slug(query)
        return await self._feed(tag, limit) if tag else []

    async def _feed(self, tag: str, limit: int) -> list[Item]:
        resp = await self.http.get(FEED.format(tag), check_robots=True)
        parsed = feedparser.parse(resp.content)
        items = []
        for e in parsed.entries:
            title, link = e.get("title"), e.get("link")
            if not title or not link:
                continue
            items.append(
                self.item(
                    title=html.unescape(title),
                    url=link.split("?")[0],
                    snippet=_text(e.get("summary")),
                    author=e.get("author"),
                    published=_when(e),
                    tags=[t.get("term") for t in e.get("tags", []) if t.get("term")],
                    extra={"tag": tag},
                )
            )
            if len(items) >= limit:
                break
        return items
