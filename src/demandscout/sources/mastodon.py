"""Mastodon: public trending posts and hashtag timelines (no key) on one instance."""

from __future__ import annotations

import asyncio
import html
import re
from datetime import datetime
from typing import Any

import httpx

from ..models import Capability, Item, Window
from ..registry import Source
from ..relevance import keywords

_TAG = re.compile(r"<[^>]+>")
_BREAK = re.compile(r"</p>|<br\s*/?>", re.I)
_NON_ALNUM = re.compile(r"[^a-z0-9]+")


def _text(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    return " ".join(html.unescape(_TAG.sub(" ", _BREAK.sub(" ", raw))).split())


def _date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _candidate_tags(query: str) -> list[str]:
    """The joined keywords first ("habit tracker" -> "habittracker"), then each keyword."""
    words = [_NON_ALNUM.sub("", w.lower()) for w in keywords(query[:200], 6)]
    words = [w for w in words if w]
    out = []
    joined = "".join(words[:3])
    if len(words) > 1 and len(joined) <= 30:
        out.append(joined)
    for word in words:
        if len(word) >= 4 and word not in out:
            out.append(word)
    return out


def _fetch_size(limit: int) -> int:
    # a few posts are image-only (no text) and get skipped, so ask for a little more
    return max(1, min(limit + 5, 40))


class Mastodon(Source):
    name = "mastodon"
    title = "Mastodon"
    homepage = "https://joinmastodon.org"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMMUNITY})
    ttl = 1800

    @property
    def base(self) -> str:
        return (self.settings.mastodon_instance or "https://mastodon.social").rstrip("/")

    def _statuses(self, data: Any, limit: int) -> list[Item]:
        items = []
        for s in data if isinstance(data, list) else []:
            if not isinstance(s, dict):
                continue
            text = _text(s.get("content"))
            url = s.get("url") or s.get("uri")
            if not text or not url:
                continue
            account = s.get("account") if isinstance(s.get("account"), dict) else {}
            items.append(
                self.item(
                    title=text[:120],
                    url=url,
                    snippet=text,
                    author=account.get("acct") or account.get("username"),
                    published=_date(s.get("created_at")),
                    engagement={
                        "likes": s.get("favourites_count") or 0,
                        "comments": s.get("replies_count") or 0,
                    },
                    tags=[t["name"] for t in s.get("tags") or [] if isinstance(t, dict)
                          and t.get("name")],
                    extra={"reblogs": s.get("reblogs_count") or 0},
                )
            )
            if len(items) >= limit:
                break
        return items

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        if topic:
            return await self.search(topic, limit)
        params = {"limit": _fetch_size(limit)}
        data = (await self.http.get(f"{self.base}/api/v1/trends/statuses", params=params)).json()
        return self._statuses(data, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        params = {"limit": _fetch_size(limit)}
        for tag in _candidate_tags(query):
            data = (
                await self.http.get(f"{self.base}/api/v1/timelines/tag/{tag}", params=params)
            ).json()
            items = self._statuses(data, limit)
            if items:
                return items
        return []

    async def communities(self, idea: str, limit: int) -> list[Item]:
        tags = _candidate_tags(idea)

        async def lookup(tag: str) -> Any:
            try:
                return (await self.http.get(f"{self.base}/api/v1/tags/{tag}")).json()
            except httpx.HTTPStatusError as exc:
                if exc.response.status_code == 404:
                    return None
                raise

        results = await asyncio.gather(*(lookup(t) for t in tags))
        items = []
        for data in results:
            if not isinstance(data, dict) or not data.get("name") or not data.get("url"):
                continue
            uses = 0
            for day in (data.get("history") or [])[:7]:
                try:
                    uses += int((day or {}).get("uses") or 0)
                except (TypeError, ValueError):
                    continue
            if uses <= 0:
                continue
            items.append(
                self.item(
                    title=f"#{data['name']}",
                    url=data["url"],
                    snippet=f"{uses} posts used this hashtag on {self.base} in the last 7 days",
                    engagement={"votes": uses},
                )
            )
        items.sort(key=lambda i: i.engagement["votes"], reverse=True)
        return items[:limit]
