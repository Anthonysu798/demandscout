"""DEV Community (dev.to) articles via the public Forem API.

The API has no full-text search: `search` uses the first word of the query as a tag
(`/api/articles?tag=<word>`), so results are articles tagged with that word.
"""

from __future__ import annotations

import re
from datetime import datetime

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://dev.to/api/articles"
DAYS = {"day": 1, "week": 7, "month": 30}


def _tag(text: str) -> str:
    words = re.findall(r"[a-z0-9]+", text.lower()[:200])
    return words[0] if words else ""


def _date(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


class DevTo(Source):
    """DEV articles. No full-text search in the API: search = first query word as a tag."""

    name = "devto"
    title = "DEV Community"
    homepage = "https://dev.to"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    ttl = 1800

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        params: dict = {"top": DAYS[window], "per_page": limit}
        if topic and _tag(topic):
            params["tag"] = _tag(topic)
        return await self._articles(params, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        tag = _tag(query)
        if not tag:
            return []
        return await self._articles({"tag": tag, "top": 365, "per_page": limit}, limit)

    async def _articles(self, params: dict, limit: int) -> list[Item]:
        data = (await self.http.get(API, params=params)).json()
        if not isinstance(data, list):
            return []
        items = []
        for a in data[:limit]:
            if not isinstance(a, dict) or not a.get("title") or not a.get("url"):
                continue
            user = a.get("user") or {}
            tags = a.get("tag_list") or []
            items.append(
                self.item(
                    title=a["title"],
                    url=a["url"],
                    snippet=a.get("description") or None,
                    author=user.get("name") or user.get("username"),
                    published=_date(a.get("published_timestamp") or a.get("published_at")),
                    engagement={
                        "likes": a.get("public_reactions_count") or 0,
                        "comments": a.get("comments_count") or 0,
                    },
                    tags=tags if isinstance(tags, list) else [],
                    extra={"reading_minutes": a.get("reading_time_minutes")},
                )
            )
        return items
