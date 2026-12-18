"""We Work Remotely jobs via its public RSS feed."""

from __future__ import annotations

import calendar
import html
import re
from datetime import UTC, datetime

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source

FEED = "https://weworkremotely.com/remote-jobs.rss"
_TAG = re.compile(r"<[^>]+>")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower()[:200])


def _when(entry) -> datetime | None:
    t = entry.get("published_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), UTC) if t else None


def _snippet(raw: str | None) -> str | None:
    if not raw:
        return None
    text = " ".join(html.unescape(_TAG.sub(" ", raw)).split())
    return text[:280] or None


class WeWorkRemotely(Source):
    name = "weworkremotely"
    title = "We Work Remotely"
    homepage = "https://weworkremotely.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    via = "feed"
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        return await self._jobs(_words(topic or ""), limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        words = _words(query)
        return await self._jobs(words, limit) if words else []

    async def _jobs(self, words: list[str], limit: int) -> list[Item]:
        resp = await self.http.get(FEED, check_robots=True, timeout=8.0)
        need = (len(words) + 1) // 2
        scored = []
        for e in feedparser.parse(resp.content).entries:
            title, link = e.get("title"), e.get("link") or ""
            if not title or not link.startswith("https://weworkremotely.com/"):
                continue
            tags = [t.get("term") for t in e.get("tags", []) if t.get("term")]
            snippet = _snippet(e.get("description") or e.get("summary"))
            hay = " ".join([title, snippet or "", e.get("skills") or "", *tags]).lower()
            score = sum(bool(re.search(rf"\b{w}", hay)) for w in words)
            if words and score < need:
                continue
            company, _, position = html.unescape(title).partition(": ")
            scored.append((score, self.item(
                title=f"{position} at {company}" if position else company,
                url=link.split("?")[0],
                snippet=snippet,
                author=company if position else None,
                published=_when(e),
                tags=tags,
                extra={"region": e.get("region") or None, "type": e.get("type") or None},
            )))
        scored.sort(key=lambda s: -s[0])
        return [it for _, it in scored[:limit]]
