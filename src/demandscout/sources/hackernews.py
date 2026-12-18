"""Hacker News: front page via the official Firebase API, search via the Algolia HN API."""

from __future__ import annotations

import asyncio
import html
import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

FIREBASE = "https://hacker-news.firebaseio.com/v0"
ALGOLIA = "https://hn.algolia.com/api/v1/search"
ITEM_URL = "https://news.ycombinator.com/item?id={}"
_TAG = re.compile(r"<[^>]+>")


def _text(raw: str | None) -> str | None:
    if not raw:
        return None
    return " ".join(html.unescape(_TAG.sub(" ", raw)).split())


def _ts(value: int | None) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if value else None


class HackerNews(Source):
    name = "hackernews"
    title = "Hacker News"
    homepage = "https://news.ycombinator.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.PAIN})
    ttl = 900

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        if topic:
            return await self._algolia(topic, "story", limit, window=window)
        feed = "topstories" if window == "day" else "beststories"
        ids = (await self.http.get(f"{FIREBASE}/{feed}.json")).json()[:limit]
        stories = await asyncio.gather(
            *(self.http.get(f"{FIREBASE}/item/{i}.json") for i in ids), return_exceptions=True
        )
        items = []
        for resp in stories:
            if isinstance(resp, BaseException):
                continue
            s = resp.json() or {}
            if not s.get("title"):
                continue
            items.append(
                self.item(
                    title=s["title"],
                    url=s.get("url") or ITEM_URL.format(s["id"]),
                    author=s.get("by"),
                    published=_ts(s.get("time")),
                    snippet=_text(s.get("text")),
                    engagement={"points": s.get("score", 0), "comments": s.get("descendants", 0)},
                    extra={"discussion": ITEM_URL.format(s["id"])},
                )
            )
        return items

    async def search(self, query: str, limit: int) -> list[Item]:
        return await self._algolia(query, "story", limit)

    async def pain(self, topic: str, limit: int) -> list[Item]:
        return await self._algolia(topic, "comment", limit)

    async def _algolia(
        self, query: str, tags: str, limit: int, window: Window | None = None
    ) -> list[Item]:
        params: dict = {"query": query, "tags": tags, "hitsPerPage": limit}
        if window:
            days = {"day": 1, "week": 7, "month": 30}[window]
            since = int(datetime.now(UTC).timestamp()) - days * 86400
            params["numericFilters"] = f"created_at_i>{since}"
        data = (await self.http.get(ALGOLIA, params=params)).json()
        items = []
        for h in data.get("hits", [])[:limit]:
            oid = h.get("objectID")
            if tags == "comment":
                title = h.get("story_title") or "HN comment"
                url = ITEM_URL.format(oid)
                snippet = _text(h.get("comment_text"))
                eng = {}
            else:
                title = h.get("title")
                url = h.get("url") or ITEM_URL.format(oid)
                snippet = _text(h.get("story_text"))
                eng = {"points": h.get("points") or 0, "comments": h.get("num_comments") or 0}
            if not title or not oid:
                continue
            items.append(
                self.item(
                    title=title, url=url, snippet=snippet, author=h.get("author"),
                    published=_ts(h.get("created_at_i")), engagement=eng,
                    extra={"discussion": ITEM_URL.format(oid)},
                )
            )
        return items
