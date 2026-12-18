"""Semantic Scholar paper search via the official Graph API. Works keyless at a low,
shared rate (expect RateLimited at busy times); SEMANTIC_SCHOLAR_API_KEY raises the limit."""

from __future__ import annotations

from datetime import UTC, datetime

from ..models import Capability, Item
from ..registry import Source

API = "https://api.semanticscholar.org/graph/v1/paper/search"
FIELDS = "title,url,year,citationCount,abstract,publicationDate"


def _date(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value).replace(tzinfo=UTC) if value else None
    except ValueError:
        return None


class SemanticScholar(Source):
    name = "semanticscholar"
    title = "Semantic Scholar"
    homepage = "https://www.semanticscholar.org"
    capabilities = frozenset({Capability.SEARCH})
    ttl = 86400
    setup_hint = "Optional: set SEMANTIC_SCHOLAR_API_KEY (free) for a higher rate limit."

    async def search(self, query: str, limit: int) -> list[Item]:
        q = query.strip()[:200]
        if not q:
            return []
        headers = {}
        if self.settings.semantic_scholar_api_key:
            headers["x-api-key"] = self.settings.semantic_scholar_api_key
        params = {"query": q, "limit": max(1, min(limit, 100)), "fields": FIELDS}
        data = (await self.http.get(API, params=params, headers=headers or None)).json()
        papers = data.get("data") if isinstance(data, dict) else None
        items = []
        for p in papers or []:
            if not isinstance(p, dict) or not p.get("title") or not p.get("url"):
                continue
            abstract = " ".join((p.get("abstract") or "").split())
            items.append(
                self.item(
                    title=p["title"],
                    url=p["url"],
                    snippet=abstract[:300] or None,
                    published=_date(p.get("publicationDate")),
                    extra={"year": p.get("year"), "citations": p.get("citationCount")},
                )
            )
            if len(items) >= limit:
                break
        return items

