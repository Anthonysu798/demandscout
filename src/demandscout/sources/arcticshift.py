"""Reddit through the Arctic Shift archive: subreddits, their rules, and threads. No key.

Reddit stopped accepting new API access on 2026-10-31 and closes its public API in March 2027.
Arctic Shift (github.com/ArthurHeitmann/arctic_shift) is a free archive of Reddit run by one
volunteer; its robots.txt allows all agents. It can't search all of Reddit (keyword search
needs a named subreddit and is often overloaded), so this source finds communities by name
and reads rules and threads; reddit_web covers keyword search through the search route.
Scores and comment counts in the archive lag behind Reddit.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import httpx

from ..http import RateLimited
from ..models import Capability, Item
from ..registry import Source
from ..relevance import keywords

API = "https://arctic-shift.photon-reddit.com/api"
SITE = "https://www.reddit.com"
TITLE_MAX = 140
FULL_MAX = 20_000
_NAME = re.compile(r"^[A-Za-z0-9_]{2,21}$")
_GONE = {"[deleted]", "[removed]", ""}


def _ts(value: object) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if isinstance(value, int | float) else None


def comment_items(nodes: list, post_url: str, limit: int,
                  make: Callable[..., Item]) -> list[Item]:
    """Reddit comment listings (kind t1, nested `replies`) as items, breadth first."""
    out: list[Item] = []
    level = [n for n in nodes if isinstance(n, dict)]
    depth = 0
    while level and len(out) < limit:
        nxt: list = []
        for node in level:
            data = node.get("data") if node.get("kind") == "t1" else None
            if not isinstance(data, dict):
                continue
            body = str(data.get("body") or "").strip()
            if body not in _GONE and len(out) < limit:
                link = data.get("permalink")
                out.append(make(
                    title=" ".join(body.split())[:TITLE_MAX],
                    url=f"{SITE}{link}" if isinstance(link, str) and link.startswith("/")
                    else post_url,
                    snippet=" ".join(body.split()),
                    author=f"u/{data['author']}" if data.get("author") else None,
                    published=_ts(data.get("created_utc")),
                    engagement={"votes": data.get("score") or 0},
                    extra={"depth": depth},
                ))
            replies = data.get("replies")
            if isinstance(replies, dict):
                kids = (replies.get("data") or {}).get("children")
                nxt.extend(k for k in kids or [] if isinstance(k, dict))
        level, depth = nxt, depth + 1
    return out


def post_item(p: dict, make: Callable[..., Item]) -> Item:
    link = p.get("permalink") or ""
    url = f"{SITE}{link}" if link.startswith("/") else str(p.get("url") or SITE)
    body = str(p.get("selftext") or "").strip()
    body = "" if body in _GONE else body
    return make(
        title=str(p.get("title") or "")[:300],
        url=url,
        snippet=" ".join(body.split()) or None,
        author=f"u/{p['author']}" if p.get("author") else None,
        published=_ts(p.get("created_utc")),
        engagement={"votes": p.get("score") or 0, "comments": p.get("num_comments") or 0},
        tags=[f"r/{p['subreddit']}"] if p.get("subreddit") else [],
        extra={"full_text": body[:FULL_MAX]},
    )


def _on_topic(sub: dict, terms: list[str]) -> bool:
    """Named exactly for one of the idea's words, or naming two of them in name and description."""
    name = str(sub.get("display_name") or "").lower()
    if any(name in (t, t.rstrip("s"), f"{t}s") for t in terms):
        return True
    text = f"{name} {sub.get('public_description') or ''} {sub.get('title') or ''}".lower()
    return sum(1 for t in terms if t.rstrip("s") in text) >= 2


class RedditArchive(Source):
    name = "reddit_archive"
    title = "Reddit archive (Arctic Shift)"
    homepage = "https://github.com/ArthurHeitmann/arctic_shift"
    capabilities = frozenset({Capability.COMMUNITY})
    via = "api"
    ttl = 6 * 3600

    async def _get(self, path: str, params: dict, timeout: float = 10.0) -> Any:
        payload = (await self.http.get(f"{API}{path}", params=params, timeout=timeout)).json()
        if not isinstance(payload, dict):
            raise ValueError("Arctic Shift returned an unexpected payload")
        if payload.get("error"):
            msg = str(payload["error"])[:160]
            if "timeout" in msg.lower() or "slow down" in msg.lower():
                raise RateLimited(f"Arctic Shift is overloaded right now: {msg}")
            raise ValueError(f"Arctic Shift: {msg}")
        return payload.get("data")

    async def communities(self, idea: str, limit: int) -> list[Item]:
        terms = [t.lower() for t in keywords(idea, 6)]
        prefixes: list[str] = []
        for word in terms:
            stem = word[:-1] if len(word) > 4 and word.endswith("s") else word
            # short prefixes match unrelated names ("tip" -> tipofmytongue)
            if len(stem) >= 4 and _NAME.match(stem) and stem not in prefixes:
                prefixes.append(stem)
            if len(prefixes) == 3:
                break
        found: dict[str, dict] = {}
        for prefix in prefixes:
            for sub in await self._get("/subreddits/search",
                                       {"subreddit_prefix": prefix, "limit": 10}) or []:
                if not isinstance(sub, dict) or not sub.get("display_name"):
                    continue
                if sub.get("over18") or sub.get("quarantine"):
                    continue
                if sub.get("subreddit_type") != "public":
                    continue
                if not _on_topic(sub, terms):
                    continue
                found.setdefault(str(sub["display_name"]).lower(), sub)
        ranked = sorted(found.values(), key=lambda s: -(s.get("subscribers") or 0))
        return [
            self.item(
                title=f"r/{s['display_name']}",
                url=f"{SITE}/r/{s['display_name']}/",
                snippet=" ".join(str(s.get("public_description") or s.get("title") or "")
                                 .split())[:300] or None,
                engagement={"members": s.get("subscribers") or 0},
                extra={"kind": "subreddit"},
            )
            for s in ranked[:limit]
        ]

    async def health(self) -> int:
        return len(await self.communities("startup", 3))

    async def rules(self, subreddit: str) -> list[tuple[str, str]]:
        """A subreddit's rules as (short name, description)."""
        name = subreddit.removeprefix("r/").strip("/")
        if not _NAME.match(name):
            return []
        data = await self._get("/subreddits/rules", {"subreddits": name})
        for entry in data or []:
            if isinstance(entry, dict) and str(entry.get("subreddit", "")).lower() == name.lower():
                return [
                    (str(r.get("short_name") or "").strip(),
                     " ".join(str(r.get("description") or "").split()))
                    for r in entry.get("rules") or []
                    if isinstance(r, dict) and r.get("short_name")
                ]
        return []

    async def thread(self, post_id: str, limit: int) -> tuple[Item, list[Item] | None]:
        posts = await self._get("/posts/ids", {"ids": post_id}, timeout=15.0)
        post = next((p for p in posts or [] if isinstance(p, dict) and p.get("title")), None)
        if post is None:
            raise ValueError(f"post {post_id} is not in the Arctic Shift archive")
        item = post_item(post, self.item)
        try:
            nodes = await self._get("/comments/tree", {
                "link_id": f"t3_{post_id}", "limit": max(10, min(limit * 3, 100)),
            }, timeout=15.0)
        except (RateLimited, ValueError, httpx.HTTPError):
            return item, None  # the caller says comments couldn't be loaded and doesn't cache
        return item, comment_items(nodes or [], item.url, limit, self.item)
