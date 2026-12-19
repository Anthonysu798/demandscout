"""X / Twitter through x.md (mdfromx.com): a free public API for public posts, no key or login.

x.md reads public X data from its own upstream providers (it names FxTwitter); DemandScout
never touches x.com. Its robots.txt allows /api for all agents. It allows 5 uncached searches
a minute per IP and asks callers not to bulk-collect, so this source makes one search per
request and sends no phrase variants. Set X_MD_URL to use a self-hosted copy, and X_MD_API_KEY
if its maintainer issued you a key.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from ..http import RateLimited
from ..models import Capability, Item
from ..registry import Source

TITLE_MAX = 140
FULL_MAX = 20_000
LONG_POST = 600  # longer posts also get a separate full-text block


def _problem(exc: httpx.HTTPStatusError) -> str:
    try:
        body = exc.response.json()
    except ValueError:
        return f"HTTP {exc.response.status_code}"
    if isinstance(body, dict):
        return str(body.get("detail") or body.get("error") or body.get("title") or "")[:200]
    return f"HTTP {exc.response.status_code}"


def _article_text(article: dict) -> str:
    blocks = (article.get("content") or {}).get("blocks") if isinstance(article.get("content"), dict) else None
    paras = [b.get("text", "") for b in blocks or [] if isinstance(b, dict) and b.get("text")]
    return "\n\n".join(paras) or str(article.get("preview_text") or "")


class XMd(Source):
    name = "x_md"
    title = "X / Twitter (via x.md)"
    homepage = "https://mdfromx.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN})
    via = "api"
    ttl = 1800
    phrase_queries = False  # 5 uncached searches a minute per IP

    @property
    def base(self) -> str:
        return self.settings.x_md_url.rstrip("/")

    async def _get(self, path: str, params: dict, timeout: float = 6.0) -> Any:
        headers = {"Accept": "application/json"}
        if self.settings.x_md_api_key:
            headers["Authorization"] = f"Bearer {self.settings.x_md_api_key}"
        try:
            resp = await self.http.get(f"{self.base}{path}", params=params, headers=headers,
                                       timeout=timeout)
        except RateLimited as exc:
            raise RateLimited(
                f"x.md can't answer right now ({exc}): its X search is sometimes down upstream, "
                "and it allows 5 searches a minute. x_web covers X through the search route "
                "meanwhile"
            ) from exc
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (429, 502, 503, 504):
                raise RateLimited(
                    f"x.md: {_problem(exc) or 'unavailable'}; x_web covers X through the "
                    "search route meanwhile"
                ) from exc
            raise
        return resp.json()

    def _post(self, p: Any, allow_empty: bool = False) -> Item | None:
        if not isinstance(p, dict) or not isinstance(p.get("author"), dict):
            return None
        handle = p["author"].get("screen_name")
        pid = p.get("id")
        if not handle or not pid:
            return None
        article = p.get("article") if isinstance(p.get("article"), dict) else None
        text = " ".join(str(p.get("text") or "").split())
        if article and article.get("title"):
            title = str(article["title"])
            snippet = " ".join(str(article.get("preview_text") or "").split()) or None
            full = _article_text(article)
        else:
            if not text and not allow_empty:
                return None
            title = text[:TITLE_MAX] or "(post with media only)"
            snippet = text or None
            raw = str(p.get("text") or "")
            full = raw if len(raw) > LONG_POST else ""  # short posts print whole on one line
        ts = p.get("created_timestamp")
        engagement = {
            "likes": p.get("likes") or 0,
            "comments": p.get("replies") or 0,
            "reposts": p.get("reposts") or p.get("retweets") or 0,
        }
        if isinstance(p.get("views"), int):
            engagement["views"] = p["views"]
        return self.item(
            title=title,
            url=p.get("url") or f"https://x.com/{handle}/status/{pid}",
            snippet=snippet,
            author=f"@{handle}",
            published=datetime.fromtimestamp(ts, UTC) if isinstance(ts, int | float) else None,
            engagement=engagement,
            extra={"full_text": full[:FULL_MAX]} if full else {},
        )

    def _posts(self, data: Any) -> list[Item]:
        posts = data.get("posts") if isinstance(data, dict) else None
        return [i for i in (self._post(p) for p in posts or []) if i]

    async def search(self, query: str, limit: int) -> list[Item]:
        data = await self._get("/api/v1/search", {
            "q": " ".join(query.split())[:200], "feed": "top", "format": "json", "full": "true",
            "limit": max(1, min(limit, 100)),
        })
        items = self._posts(data)
        for i in items:
            i.extra.pop("full_text", None)
        return items[:limit]

    async def read(self, handle: str, post_id: str, replies: int
                   ) -> tuple[Item, list[Item] | None]:
        """One post (full text) and a sample of its direct replies."""
        data = await self._get("/api/v1/posts", {
            "url": f"https://x.com/{handle}/status/{post_id}", "format": "json",
            "thread": "off", "replies": "off",
        }, timeout=15.0)
        raw = data.get("posts") if isinstance(data, dict) else None
        raw = [p for p in raw or [] if isinstance(p, dict)]
        wanted = [p for p in raw if str(p.get("id")) == str(post_id)] or raw[:1]
        post = self._post(wanted[0], allow_empty=True) if wanted else None
        if post is None:
            raise ValueError("x.md returned no post for this link")
        comments: list[Item] | None
        try:
            more = await self._get(f"/api/v1/posts/{post_id}/replies",
                                   {"limit": max(1, min(replies, 100)), "format": "json"},
                                   timeout=15.0)
            comments = self._posts(more)[:replies]
        except (RateLimited, httpx.HTTPError, ValueError):
            comments = None  # the caller says replies couldn't be loaded and doesn't cache
        return post, comments
