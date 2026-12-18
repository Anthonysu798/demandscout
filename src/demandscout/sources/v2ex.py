"""V2EX (Chinese tech community): hot topics via the public v1 API."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://www.v2ex.com/api/topics/hot.json"


class V2EX(Source):
    name = "v2ex"
    title = "V2EX"
    homepage = "https://www.v2ex.com"
    capabilities = frozenset({Capability.TRENDING})
    ttl = 1800

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = re.findall(r"\w+", (topic or "").lower()[:200])
        data = (await self.http.get(API)).json()
        if not isinstance(data, list):
            return []
        items = []
        for t in data:
            if not isinstance(t, dict) or not t.get("title") or not t.get("id"):
                continue
            node = t.get("node") or {}
            content = " ".join((t.get("content") or "").split())
            hay = f"{t['title']} {content} {node.get('name', '')} {node.get('title', '')}"
            if words and not any(w in hay.lower() for w in words):
                continue
            created = t.get("created")
            url = t.get("url") or ""
            items.append(
                self.item(
                    title=t["title"],
                    url=url if url.startswith("https://") else f"https://www.v2ex.com/t/{t['id']}",
                    snippet=content[:280] or None,
                    author=(t.get("member") or {}).get("username"),
                    published=datetime.fromtimestamp(created, UTC) if created else None,
                    engagement={"comments": t.get("replies") or 0},
                    tags=[x for x in (node.get("title"), node.get("name")) if x][:1],
                    extra={"node": node.get("name"), "language": "zh"},
                )
            )
            if len(items) >= limit:
                break
        return items
