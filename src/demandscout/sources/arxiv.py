"""arXiv papers via the official export API (Atom). The API is the documented way to query
arXiv programmatically; its terms ask for no more than one request every 3 seconds."""

from __future__ import annotations

import calendar
import re
from datetime import UTC, datetime

import feedparser

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://export.arxiv.org/api/query"
DEFAULT_CATS = "cat:cs.AI OR cat:cs.LG OR cat:cs.SE"


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower()[:200])[:8]


def _when(entry) -> datetime | None:
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime.fromtimestamp(calendar.timegm(t), UTC) if t else None


class Arxiv(Source):
    name = "arxiv"
    title = "arXiv"
    homepage = "https://arxiv.org"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = _words(topic or "")
        query = " AND ".join(f"all:{w}" for w in words) if words else DEFAULT_CATS
        return await self._query(query, "submittedDate", limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        words = _words(query)
        if not words:
            return []
        return await self._query(" AND ".join(f"all:{w}" for w in words), "relevance", limit)

    async def _query(self, query: str, sort: str, limit: int) -> list[Item]:
        params = {"search_query": query, "sortBy": sort, "sortOrder": "descending",
                  "max_results": limit}
        resp = await self.http.get(API, params=params, timeout=8.0)
        items = []
        for e in feedparser.parse(resp.content).entries:
            title, link = e.get("title"), e.get("link") or e.get("id") or ""
            if not title or "arxiv.org/abs/" not in link:
                continue
            authors = [a.get("name") for a in e.get("authors", []) if a.get("name")]
            author = authors[0] + (" et al." if len(authors) > 1 else "") if authors else None
            summary = " ".join((e.get("summary") or "").split())
            items.append(
                self.item(
                    title=" ".join(title.split()),
                    url=link.replace("http://", "https://"),
                    snippet=summary[:300] or None,
                    author=author,
                    published=_when(e),
                    tags=[t.get("term") for t in e.get("tags", []) if t.get("term")],
                    extra={"comment": e.get("arxiv_comment")},
                )
            )
            if len(items) >= limit:
                break
        return items
