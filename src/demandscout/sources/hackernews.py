"""Hacker News via the Algolia HN Search API (front page, ranked stories, search, comments)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

ALGOLIA = "https://hn.algolia.com/api/v1/search"
ITEM_URL = "https://news.ycombinator.com/item?id={}"
ITEMS = "https://hn.algolia.com/api/v1/items/{}"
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
        if window == "day":
            return await self._algolia("", "front_page", limit)
        # One request: with an empty query Algolia ranks the window's stories by points.
        return await self._algolia("", "story", limit, window=window, min_points=20)

    async def search(self, query: str, limit: int) -> list[Item]:
        return await self._algolia(query, "story", limit)

    async def pain(self, topic: str, limit: int) -> list[Item]:
        # Comments from the last three years: older complaints are often solved by now.
        return await self._algolia(topic, "comment", limit, since_days=3 * 365)

    async def _algolia(
        self, query: str, tags: str, limit: int, window: Window | None = None,
        min_points: int | None = None, since_days: int | None = None,
    ) -> list[Item]:
        params: dict = {"query": query, "tags": tags, "hitsPerPage": limit}
        filters = []
        days = {"day": 1, "week": 7, "month": 30}[window] if window else since_days
        if days:
            filters.append(f"created_at_i>{int(datetime.now(UTC).timestamp()) - days * 86400}")
        if min_points:
            filters.append(f"points>{min_points}")
        if filters:
            params["numericFilters"] = ",".join(filters)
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

    async def thread(self, item_id: str, limit: int) -> tuple[Item, list[Item]]:
        """One story (or comment) and its replies, breadth first, from Algolia's items API."""
        data = (await self.http.get(ITEMS.format(item_id), timeout=15.0)).json()
        if not isinstance(data, dict) or data.get("id") is None:
            raise ValueError(f"Hacker News item {item_id} not found")
        created = data.get("created_at_i")
        body = _text(data.get("text"))
        post = self.item(
            title=data.get("title") or (body or "HN comment")[:140],
            url=ITEM_URL.format(data["id"]),
            snippet=body,
            author=data.get("author"),
            published=datetime.fromtimestamp(created, UTC) if created else None,
            engagement={"votes": data.get("points") or 0},
            extra={"full_text": body or "", "link": data.get("url")},
        )
        comments: list[Item] = []
        level, depth = list(data.get("children") or []), 0
        while level and len(comments) < limit:
            nxt = []
            for c in level:
                if not isinstance(c, dict):
                    continue
                text = _text(c.get("text"))
                if text and len(comments) < limit:
                    ts = c.get("created_at_i")
                    comments.append(self.item(
                        title=text[:140], url=ITEM_URL.format(c.get("id")), snippet=text,
                        author=c.get("author"),
                        published=datetime.fromtimestamp(ts, UTC) if ts else None,
                        extra={"depth": depth},
                    ))
                nxt.extend(c.get("children") or [])
            level, depth = nxt, depth + 1
        return post, comments
