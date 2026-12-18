"""Juejin (稀土掘金, Chinese developer community): hot articles from the recommend feed
API the juejin.cn web app uses (api.juejin.cn has no robots.txt)."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://api.juejin.cn/recommend_api/v1/article/recommend_all_feed"
POST = "https://juejin.cn/post/{}"


def _int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


class Juejin(Source):
    name = "juejin"
    title = "Juejin (稀土掘金)"
    homepage = "https://juejin.cn"
    capabilities = frozenset({Capability.TRENDING})
    ttl = 1800

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = re.findall(r"\w+", (topic or "").lower()[:200])
        body = {"id_type": 2, "client_type": 2608, "sort_type": 200, "cursor": "0",
                "limit": min(max(limit, 40), 100) if words else limit + 5}
        data = (await self.http.post(API, json=body)).json()
        if not isinstance(data, dict) or data.get("err_no") not in (0, None):
            return []
        items = []
        for entry in data.get("data") or []:
            info = (entry or {}).get("item_info") or {}
            art = info.get("article_info") or {}
            aid, title = art.get("article_id"), art.get("title")
            if not aid or not title:
                continue
            brief = art.get("brief_content") or ""
            if words and not any(w in f"{title} {brief}".lower() for w in words):
                continue
            ctime = _int(art.get("ctime"))
            tags = [t.get("tag_name") for t in info.get("tags") or [] if t.get("tag_name")]
            items.append(
                self.item(
                    title=title,
                    url=POST.format(aid),
                    snippet=brief[:280] or None,
                    author=(info.get("author_user_info") or {}).get("user_name"),
                    published=datetime.fromtimestamp(ctime, UTC) if ctime else None,
                    engagement={"likes": _int(art.get("digg_count")),
                                "comments": _int(art.get("comment_count"))},
                    tags=tags,
                    extra={"views": _int(art.get("view_count")), "language": "zh"},
                )
            )
            if len(items) >= limit:
                break
        return items
