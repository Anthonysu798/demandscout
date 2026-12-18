"""WordPress.org plugin directory via the official plugins API (`api.wordpress.org`)."""

from __future__ import annotations

import html
import re
from datetime import UTC, datetime

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://api.wordpress.org/plugins/info/1.2/"
PLUGIN = "https://wordpress.org/plugins/{}/"
_TAG = re.compile(r"<[^>]+>")
# Leave out the heavy fields we never show.
SLIM = {f"request[fields][{f}]": 0 for f in
        ("sections", "description", "screenshots", "versions", "banners", "icons",
         "contributors", "donate_link")}


def _clean(raw: str | None) -> str | None:
    if not raw:
        return None
    text = " ".join(html.unescape(_TAG.sub(" ", raw)).split())
    return text or None


def _updated(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value.replace(" GMT", ""), "%Y-%m-%d %I:%M%p").replace(tzinfo=UTC)
    except ValueError:
        return None


class WordPress(Source):
    name = "wordpress"
    title = "WordPress Plugins"
    homepage = "https://wordpress.org/plugins/"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMPETITORS})
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        if topic and topic.strip():
            return await self.search(topic, limit)
        return await self._query({"request[browse]": "popular"}, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        q = query.strip()[:200]
        return await self._query({"request[search]": q}, limit) if q else []

    async def _query(self, extra: dict, limit: int) -> list[Item]:
        params = {"action": "query_plugins", "request[per_page]": limit, **SLIM, **extra}
        data = (await self.http.get(API, params=params)).json()
        plugins = data.get("plugins") if isinstance(data, dict) else None
        items = []
        for p in plugins or []:
            if not isinstance(p, dict) or not p.get("slug") or not p.get("name"):
                continue
            eng: dict = {}
            if p.get("active_installs") is not None:
                eng["installs"] = p["active_installs"]
            if p.get("num_ratings"):
                eng["rating"] = round((p.get("rating") or 0) / 20, 2)
                eng["reviews"] = p["num_ratings"]
            if p.get("downloaded") is not None:
                eng["downloads"] = p["downloaded"]
            tags = p.get("tags")
            items.append(
                self.item(
                    title=html.unescape(p["name"]),
                    url=PLUGIN.format(p["slug"]),
                    snippet=_clean(p.get("short_description")),
                    author=_clean(p.get("author")),
                    published=_updated(p.get("last_updated")),
                    engagement=eng,
                    tags=list(tags.values()) if isinstance(tags, dict) else [],
                    extra={"price": "Free", "version": p.get("version"),
                           "homepage": p.get("homepage"), "added": p.get("added")},
                )
            )
            if len(items) >= limit:
                break
        return items
