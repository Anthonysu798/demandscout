"""Reddit: the official OAuth API with the user's own approved app (client credentials)."""

from __future__ import annotations

import time
from datetime import UTC, datetime

from ..models import Capability, Item
from ..registry import Source
from .arcticshift import comment_items, post_item

TOKEN_URL = "https://www.reddit.com/api/v1/access_token"
API = "https://oauth.reddit.com"
SITE = "https://www.reddit.com"
QUERY_MAX = 200
SNIPPET_MAX = 500

# client id -> (access token, monotonic expiry); shared across Source instances
_TOKENS: dict[str, tuple[str, float]] = {}


def _children(payload: object) -> list[dict]:
    if not isinstance(payload, dict):
        return []
    data = payload.get("data")
    kids = data.get("children") if isinstance(data, dict) else None
    if not isinstance(kids, list):
        return []
    return [k["data"] for k in kids if isinstance(k, dict) and isinstance(k.get("data"), dict)]


def _ts(value: object) -> datetime | None:
    return datetime.fromtimestamp(value, UTC) if isinstance(value, int | float) else None


class Reddit(Source):
    name = "reddit"
    title = "Reddit (official API)"
    homepage = "https://www.reddit.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN, Capability.COMMUNITY})
    via = "api"
    ttl = 1800
    setup_hint = (
        "Set REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET from your own approved Reddit app. "
        "Reddit stopped accepting new API access requests on 2026-10-31 and closes its public "
        "API in March 2027, so only existing apps work. Without it, reddit_web covers Reddit "
        "search through the search route and reddit_archive covers subreddits, rules and threads."
    )

    def configured(self) -> bool:
        return bool(self.settings.reddit_client_id and self.settings.reddit_client_secret)

    async def _token(self) -> str:
        cid = str(self.settings.reddit_client_id)
        cached = _TOKENS.get(cid)
        if cached and cached[1] > time.monotonic():
            return cached[0]
        resp = await self.http.post(
            TOKEN_URL,
            data={"grant_type": "client_credentials"},
            auth=(cid, str(self.settings.reddit_client_secret)),
        )
        payload = resp.json()
        token = payload.get("access_token") if isinstance(payload, dict) else None
        if not token:
            raise ValueError("Reddit token response had no access_token")
        expires_in = payload.get("expires_in") or 3600
        _TOKENS[cid] = (token, time.monotonic() + max(60.0, float(expires_in) - 60))
        return token

    async def _get(self, path: str, params: dict) -> object:
        token = await self._token()
        resp = await self.http.get(
            f"{API}{path}", params=params, headers={"Authorization": f"bearer {token}"}
        )
        return resp.json()

    async def search(self, query: str, limit: int) -> list[Item]:
        q = " ".join(query.split())[:QUERY_MAX]
        payload = await self._get(
            "/search",
            {"q": q, "sort": "relevance", "t": "year", "limit": min(max(limit, 1), 100),
             "raw_json": 1},
        )
        items = []
        for p in _children(payload):
            title, permalink = p.get("title"), p.get("permalink")
            if not title or not permalink or p.get("over_18"):
                continue
            extra = {"subreddit": p.get("subreddit_name_prefixed")}
            link = p.get("url")
            if link and isinstance(link, str) and not link.startswith(SITE):
                extra["link"] = link
            body = " ".join(str(p.get("selftext") or "").split())
            items.append(
                self.item(
                    title=title,
                    url=f"{SITE}{permalink}",
                    snippet=body[:SNIPPET_MAX] or None,
                    author=p.get("author"),
                    published=_ts(p.get("created_utc")),
                    engagement={"points": p.get("score", 0), "comments": p.get("num_comments", 0)},
                    extra=extra,
                )
            )
        return items[:limit]

    async def communities(self, idea: str, limit: int) -> list[Item]:
        q = " ".join(idea.split())[:QUERY_MAX]
        payload = await self._get("/subreddits/search", {"q": q, "limit": min(max(limit, 1), 100)})
        items = []
        for s in _children(payload):
            name = s.get("display_name")
            if not name or s.get("over18"):
                continue
            items.append(
                self.item(
                    title=s.get("display_name_prefixed") or f"r/{name}",
                    url=f"{SITE}/r/{name}/",
                    snippet=" ".join(str(s.get("public_description") or "").split()) or None,
                    engagement={"votes": s.get("subscribers") or 0},
                )
            )
        return items[:limit]

    async def thread(self, post_id: str, limit: int) -> tuple[Item, list[Item]]:
        """One post and its comments, breadth first."""
        payload = await self._get(f"/comments/{post_id}", {"limit": max(1, min(limit * 3, 100)),
                                                            "sort": "top", "raw_json": 1})
        if not isinstance(payload, list) or len(payload) < 2:
            raise ValueError("Reddit returned no thread for this link")
        posts = _children(payload[0])
        if not posts:
            raise ValueError("Reddit returned no post for this link")
        item = post_item(posts[0], self.item)
        data = payload[1].get("data") if isinstance(payload[1], dict) else None
        nodes = data.get("children") if isinstance(data, dict) else None
        return item, comment_items(nodes or [], item.url, limit, self.item)
