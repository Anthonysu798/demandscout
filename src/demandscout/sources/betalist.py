"""BetaList (new startups) via its official Atom feed, which betalist.com links to as
`feeds.feedburner.com/BetaList`. The feed holds the latest ~25 launches; search and
competitors filter those by query words, so they often return few or no items."""

from __future__ import annotations

import calendar
import html
import re
from datetime import UTC, datetime

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source

FEED = "https://feeds.feedburner.com/BetaList"
_TAG = re.compile(r"<[^>]+>")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower()[:200])


def _when(entry) -> datetime | None:
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), UTC) if t else None


class BetaList(Source):
    """Latest BetaList startups from the official feed; search filters them by words."""

    name = "betalist"
    title = "BetaList"
    homepage = "https://betalist.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMPETITORS})
    via = "feed"
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        return await self._startups(_words(topic or ""), limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        words = _words(query)
        return await self._startups(words, limit) if words else []

    async def _startups(self, words: list[str], limit: int) -> list[Item]:
        resp = await self.http.get(FEED, check_robots=True)
        need = (len(words) + 1) // 2
        scored = []
        for e in feedparser.parse(resp.content).entries:
            raw_title, link = e.get("title"), e.get("link") or e.get("id") or ""
            if not raw_title or not link.startswith("https://betalist.com/startups/"):
                continue
            name, _, tagline = html.unescape(raw_title).partition(" – ")
            hay = f"{name} {tagline}".lower()
            score = sum(bool(re.search(rf"\b{w}", hay)) for w in words)
            if words and score < need:
                continue
            scored.append((score, self.item(
                title=name.strip(),
                url=link.split("?")[0],
                snippet=tagline.strip() or None,
                published=_when(e),
            )))
        scored.sort(key=lambda s: -s[0])
        return [it for _, it in scored[:limit]]
