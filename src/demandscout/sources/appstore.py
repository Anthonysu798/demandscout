"""Apple App Store: iTunes Search API, top-charts RSS and customer-reviews RSS (all official)."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

from ..models import Capability, Item, Window
from ..registry import Source

SEARCH = "https://itunes.apple.com/search"
TOP = "https://rss.marketingtools.apple.com/api/v2/{region}/apps/top-free/{n}/apps.json"
REVIEWS = "https://itunes.apple.com/{region}/rss/customerreviews/id={id}/sortby=mostrecent/json"
APP_URL = "https://apps.apple.com/{region}/app/id{id}"
_WORD = re.compile(r"[a-z0-9]+")


def _date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _label(node: Any) -> str | None:
    if isinstance(node, dict):
        value = node.get("label")
        return value if isinstance(value, str) else None
    return None


def _words(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if len(w) >= 3]


class AppStore(Source):
    name = "appstore"
    title = "Apple App Store"
    homepage = "https://apps.apple.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMPETITORS})
    ttl = 6 * 3600

    @property
    def region(self) -> str:
        return (self.settings.region or "us").lower()

    async def search(self, query: str, limit: int) -> list[Item]:
        params = {
            "term": query[:200], "entity": "software", "country": self.region, "limit": limit,
        }
        data = (await self.http.get(SEARCH, params=params)).json()
        results = data.get("results") if isinstance(data, dict) else None
        items = []
        for r in results or []:
            if not isinstance(r, dict) or not r.get("trackName") or not r.get("trackViewUrl"):
                continue
            eng = {}
            if r.get("averageUserRating") is not None:
                eng["rating"] = float(r["averageUserRating"])
            if r.get("userRatingCount") is not None:
                eng["reviews"] = float(r["userRatingCount"])
            description = " ".join((r.get("description") or "").split())
            items.append(
                self.item(
                    title=r["trackName"],
                    url=r["trackViewUrl"],
                    snippet=description[:300] or None,
                    author=r.get("sellerName") or r.get("artistName"),
                    published=_date(r.get("currentVersionReleaseDate") or r.get("releaseDate")),
                    engagement=eng,
                    extra={
                        "price": r.get("formattedPrice"),
                        "app_id": r.get("trackId"),
                        "genre": r.get("primaryGenreName"),
                    },
                )
            )
        return items[:limit]

    async def competitors(self, idea: str, limit: int) -> list[Item]:
        return await self.search(idea, limit)

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = _words(topic or "")
        n = 100 if words else max(1, min(limit, 100))
        url = TOP.format(region=self.region, n=n)
        data = (await self.http.get(url)).json()
        feed = data.get("feed") if isinstance(data, dict) else None
        results = feed.get("results") if isinstance(feed, dict) else None
        items = []
        for r in results or []:
            if not isinstance(r, dict) or not r.get("name") or not r.get("url"):
                continue
            genres = [g.get("name", "") for g in r.get("genres") or [] if isinstance(g, dict)]
            if words:
                haystack = " ".join([r["name"], *genres]).lower()
                if not any(w in haystack for w in words):
                    continue
            items.append(
                self.item(
                    title=r["name"],
                    url=r["url"],
                    author=r.get("artistName"),
                    published=_date(r.get("releaseDate")),
                    tags=[g for g in genres if g],
                    extra={"app_id": r.get("id"), "chart": "top-free", "price": "Free"},
                )
            )
            if len(items) >= limit:
                break
        return items

    async def reviews(self, app_id: int | str, limit: int) -> list[Item]:
        """Most recent customer reviews for one app (complaints are pain points)."""
        app = str(app_id).strip()
        if not app.isdigit():
            raise ValueError(f"App Store app id must be numeric, got {app_id!r}")
        data = (await self.http.get(REVIEWS.format(region=self.region, id=app))).json()
        feed = data.get("feed") if isinstance(data, dict) else None
        entries = feed.get("entry") if isinstance(feed, dict) else None
        if isinstance(entries, dict):
            entries = [entries]
        page = APP_URL.format(region=self.region, id=app)
        items = []
        for e in entries or []:
            if not isinstance(e, dict):
                continue
            title = _label(e.get("title"))
            content = _label(e.get("content"))
            rating = _label(e.get("im:rating"))
            if not title or not content or rating is None:
                continue  # the first entry of older feeds describes the app, not a review
            try:
                stars = float(rating)
            except ValueError:
                continue
            author = e.get("author")
            items.append(
                self.item(
                    title=title,
                    url=page,
                    snippet=" ".join(content.split()),
                    author=_label(author.get("name")) if isinstance(author, dict) else None,
                    published=_date(_label(e.get("updated"))),
                    engagement={"rating": stars},
                    extra={"app_id": app, "version": _label(e.get("im:version"))},
                )
            )
            if len(items) >= limit:
                break
        return items
