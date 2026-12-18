"""Stack Exchange: top-voted Stack Overflow questions through the public API (key optional)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime

import httpx

from ..http import RateLimited
from ..models import Capability, Item
from ..registry import Source

URL = "https://api.stackexchange.com/2.3/search/advanced"
_TAG = re.compile(r"<[^>]+>")


def _text(raw: str | None) -> str | None:
    if not raw:
        return None
    return " ".join(html.unescape(_TAG.sub(" ", raw)).split()) or None


class StackExchange(Source):
    name = "stackexchange"
    title = "Stack Overflow"
    homepage = "https://stackoverflow.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN})
    ttl = 6 * 3600
    phrase_queries = False  # 300 requests a day without a key: one query per pain search
    setup_hint = "Optional STACKEXCHANGE_KEY (free at stackapps.com) raises 300 to 10,000 requests a day"

    async def search(self, query: str, limit: int) -> list[Item]:
        params = {
            "order": "desc", "sort": "votes", "q": query[:200], "site": "stackoverflow",
            "pagesize": max(1, min(limit, 100)), "filter": "withbody",
        }
        if self.settings.stackexchange_key:
            params["key"] = self.settings.stackexchange_key
        try:
            data = (await self.http.get(URL, params=params)).json()
        except httpx.HTTPStatusError as exc:
            body = exc.response.text
            if exc.response.status_code == 400 and "throttle_violation" in body:
                raise RateLimited(
                    "Stack Exchange daily quota used up for this IP; a free STACKEXCHANGE_KEY "
                    "raises it from 300 to 10,000 requests a day"
                ) from exc
            raise
        items = []
        for q in (data.get("items") if isinstance(data, dict) else None) or []:
            if not isinstance(q, dict) or not q.get("title") or not q.get("link"):
                continue
            body = _text(q.get("body"))
            created = q.get("creation_date")
            items.append(
                self.item(
                    title=html.unescape(q["title"]),
                    url=q["link"],
                    snippet=body[:300] if body else None,
                    author=html.unescape((q.get("owner") or {}).get("display_name") or "")
                    or None,
                    published=datetime.fromtimestamp(created, UTC) if created else None,
                    engagement={
                        "votes": q.get("score") or 0,
                        "comments": q.get("answer_count") or 0,
                    },
                    tags=[t for t in q.get("tags") or [] if isinstance(t, str)],
                    extra={
                        "answered": bool(q.get("is_answered")),
                        "views": q.get("view_count") or 0,
                    },
                )
            )
        return items[:limit]

    async def pain(self, topic: str, limit: int) -> list[Item]:
        return await self.search(topic, limit)
