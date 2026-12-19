"""X (Twitter): the official API v2 recent search, with the user's own pay-per-use key.

Every post read costs money (about $0.005 in 2026), so each call checks the day's spend
against X_DAILY_BUDGET_USD first and records what it actually read afterwards.
"""

from __future__ import annotations

from datetime import datetime

import httpx

from ..http import RateLimited
from ..models import Capability, Item
from ..registry import NeedsSetup, Source

RECENT = "https://api.x.com/2/tweets/search/recent"
STATUS_URL = "https://x.com/i/web/status/{}"
USD_PER_POST = 0.005
QUERY_MAX = 200
TITLE_MAX = 120


def _date(raw: object) -> datetime | None:
    if not isinstance(raw, str):
        return None
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None


def _title(text: str) -> str:
    line = " ".join(text.split())
    return line if len(line) <= TITLE_MAX else line[: TITLE_MAX - 1].rstrip() + "…"


class X(Source):
    name = "x"
    title = "X (official API)"
    homepage = "https://x.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN})
    via = "api"
    ttl = 3600
    paid_per_item = True
    setup_hint = (
        "Set X_BEARER_TOKEN from your own X developer app (pay-per-use, about $0.005 per post "
        "read). Spend is capped per day by X_DAILY_BUDGET_USD (default $1). Without a key, "
        "x_web covers X through the search route."
    )

    def configured(self) -> bool:
        return bool(self.settings.x_bearer_token)

    async def search(self, query: str, limit: int) -> list[Item]:
        max_results = min(max(limit, 10), 100)
        cap = self.settings.x_daily_budget_usd
        reserved = max_results * USD_PER_POST
        # Check and reserve with no await in between, so parallel calls can't all pass the check.
        if round(self.ctx.store.spent_today("x") + reserved, 6) > cap:
            raise NeedsSetup(
                f"X daily budget of ${cap:.2f} reached; raise X_DAILY_BUDGET_USD to continue"
            )
        self.ctx.store.add_spend("x", reserved)
        q = " ".join(query.split())[:QUERY_MAX]
        try:
            resp = await self.http.get(
                RECENT,
                params={
                    "query": f"{q} -is:retweet lang:en",
                    "max_results": max_results,
                    "tweet.fields": "created_at,public_metrics,author_id",
                },
                headers={"Authorization": f"Bearer {self.settings.x_bearer_token}"},
            )
        except (httpx.TransportError, RateLimited):  # nothing was read, nothing billed
            self.ctx.store.add_spend("x", -reserved)
            raise
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code in (401, 402, 403, 429):  # not billed
                self.ctx.store.add_spend("x", -reserved)
            if exc.response.status_code in (401, 403):
                raise NeedsSetup(
                    f"X API refused the request ({exc.response.status_code}); check "
                    "X_BEARER_TOKEN and that your app has pay-per-use access"
                ) from exc
            raise
        payload = resp.json()
        data = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(data, list):
            data = []
        self.ctx.store.add_spend("x", len(data) * USD_PER_POST - reserved)  # settle to actual
        if not data:
            return []
        items = []
        for post in data:
            if not isinstance(post, dict):
                continue
            pid, text = post.get("id"), post.get("text")
            if not pid or not isinstance(text, str) or not text.strip():
                continue
            metrics = post.get("public_metrics") or {}
            items.append(
                self.item(
                    title=_title(text),
                    url=STATUS_URL.format(pid),
                    snippet=" ".join(text.split()),
                    published=_date(post.get("created_at")),
                    engagement={
                        "likes": metrics.get("like_count", 0),
                        "comments": metrics.get("reply_count", 0),
                    },
                    extra={"author_id": post.get("author_id")} if post.get("author_id") else {},
                )
            )
        return items[:limit]
