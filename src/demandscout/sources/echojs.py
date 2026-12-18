"""Echo JS (JavaScript news) via its public JSON API."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://www.echojs.com/api/getnews/{}/0/{}"
NEWS = "https://www.echojs.com/news/{}"


def _int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


class EchoJS(Source):
    name = "echojs"
    title = "Echo JS"
    homepage = "https://www.echojs.com"
    capabilities = frozenset({Capability.TRENDING})
    ttl = 1800

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = re.findall(r"[a-z0-9]+", (topic or "").lower()[:200])
        kind = "latest" if window == "day" else "top"
        count = 30 if words else min(limit, 30)  # the API rejects counts above 30
        data = (await self.http.get(API.format(kind, count))).json()
        news = data.get("news") if isinstance(data, dict) else None
        items = []
        for n in news or []:
            if not isinstance(n, dict) or not n.get("title") or not n.get("id"):
                continue
            title = html.unescape(n["title"])
            if words and not any(re.search(rf"\b{w}", title.lower()) for w in words):
                continue
            discussion = NEWS.format(n["id"])
            url = n.get("url") or ""
            ctime = _int(n.get("ctime"))
            items.append(
                self.item(
                    title=title,
                    url=url if url.startswith("http") else discussion,
                    author=n.get("username"),
                    published=datetime.fromtimestamp(ctime, UTC) if ctime else None,
                    engagement={"points": _int(n.get("up")) - _int(n.get("down")),
                                "comments": _int(n.get("comments"))},
                    extra={"discussion": discussion},
                )
            )
            if len(items) >= limit:
                break
        return items
