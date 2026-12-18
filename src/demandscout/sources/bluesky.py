"""Bluesky: post search through the official AT Protocol API (needs a free app password)."""

from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from typing import Any
from urllib.parse import quote

from ..models import Capability, Item
from ..registry import Source

PDS = "https://bsky.social/xrpc"
SESSION = f"{PDS}/com.atproto.server.createSession"
SEARCH = f"{PDS}/app.bsky.feed.searchPosts"
POST_URL = "https://bsky.app/profile/{handle}/post/{rkey}"
TAG_URL = "https://bsky.app/hashtag/{tag}"
_HASHTAG = re.compile(r"(?:^|\s)#([^\s#.,!?;:()\[\]{}\"']{1,64})")


def _date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _tags(record: dict) -> list[str]:
    tags: list[str] = []
    for facet in record.get("facets") or []:
        for feature in (facet or {}).get("features") or []:
            if (
                isinstance(feature, dict)
                and feature.get("$type") == "app.bsky.richtext.facet#tag"
                and feature.get("tag")
            ):
                tags.append(str(feature["tag"]))
    if not tags:
        tags = _HASHTAG.findall(record.get("text") or "")
    seen: dict[str, str] = {}
    for t in tags:
        seen.setdefault(t.lower(), t)
    return list(seen.values())


class Bluesky(Source):
    name = "bluesky"
    title = "Bluesky"
    homepage = "https://bsky.app"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN, Capability.COMMUNITY})
    ttl = 1800
    setup_hint = (
        "Set BLUESKY_HANDLE and BLUESKY_APP_PASSWORD "
        "(create an app password in Bluesky settings)"
    )

    def __init__(self, ctx):
        super().__init__(ctx)
        self._token: str | None = None

    def configured(self) -> bool:
        return bool(self.settings.bluesky_handle and self.settings.bluesky_app_password)

    async def _auth(self) -> str:
        if self._token is None:
            body = {
                "identifier": self.settings.bluesky_handle,
                "password": self.settings.bluesky_app_password,
            }
            data = (await self.http.post(SESSION, json=body)).json()
            token = data.get("accessJwt") if isinstance(data, dict) else None
            if not token:
                raise ValueError("Bluesky createSession returned no accessJwt")
            self._token = token
        return self._token

    async def _posts(self, query: str, limit: int) -> list[dict]:
        token = await self._auth()
        params = {"q": query[:200], "limit": max(1, min(limit, 100)), "sort": "top"}
        data = (
            await self.http.get(SEARCH, params=params, headers={"Authorization": f"Bearer {token}"})
        ).json()
        posts = data.get("posts") if isinstance(data, dict) else None
        return [p for p in posts or [] if isinstance(p, dict)]

    async def search(self, query: str, limit: int) -> list[Item]:
        items = []
        for p in await self._posts(query, limit):
            record = p.get("record") if isinstance(p.get("record"), dict) else {}
            text = " ".join((record.get("text") or "").split())
            author = p.get("author") if isinstance(p.get("author"), dict) else {}
            handle = author.get("handle")
            uri = p.get("uri") or ""
            rkey = uri.rsplit("/", 1)[-1] if "/app.bsky.feed.post/" in uri else None
            if not text or not handle or not rkey:
                continue
            items.append(
                self.item(
                    title=text[:120],
                    url=POST_URL.format(handle=handle, rkey=rkey),
                    snippet=text,
                    author=handle,
                    published=_date(record.get("createdAt") or p.get("indexedAt")),
                    engagement={
                        "likes": p.get("likeCount") or 0,
                        "comments": p.get("replyCount") or 0,
                    },
                    tags=_tags(record),
                    extra={"reposts": p.get("repostCount") or 0},
                )
            )
        return items[:limit]

    async def pain(self, topic: str, limit: int) -> list[Item]:
        return await self.search(topic, limit)

    async def communities(self, idea: str, limit: int) -> list[Item]:
        counts: Counter[str] = Counter()
        for p in await self._posts(idea, 100):
            record = p.get("record") if isinstance(p.get("record"), dict) else {}
            for tag in _tags(record):
                counts[tag.lower()] += 1
        return [
            self.item(
                title=f"#{key}",
                url=TAG_URL.format(tag=quote(key)),
                snippet=f"Hashtag used in {n} top Bluesky posts about {idea[:80]!r}",
                engagement={"votes": n},
            )
            for key, n in counts.most_common(limit)
        ]
