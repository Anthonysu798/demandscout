"""npm registry search (`registry.npmjs.org/-/v1/search`). The API needs search text,
so `trending` without a topic searches for "mcp"."""

from __future__ import annotations

from datetime import datetime

from ..models import Capability, Item, Window
from ..registry import Source
from ..relevance import keywords

API = "https://registry.npmjs.org/-/v1/search"
TEXT_MAX = 64  # the registry answers 400 Bad Request to longer search text
DEFAULT_TOPIC = "mcp"


def _date(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")) if value else None
    except ValueError:
        return None


def _text(query: str) -> str:
    """Up to 4 keywords as whole words within 64 characters; the raw query when the keywords
    come to under 2 characters ("C#" is the keyword "c"); empty when neither fits."""
    words = keywords(query[:200], 4)
    while len(words) > 1 and len(" ".join(words)) > TEXT_MAX:
        words.pop()
    text = " ".join(words)[:TEXT_MAX]
    if len(text) < 2:
        text = query.strip()[:TEXT_MAX]
    return text if len(text) >= 2 else ""


class Npm(Source):
    name = "npm"
    title = "npm"
    homepage = "https://www.npmjs.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH, Capability.COMPETITORS})
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        return await self.search(topic or DEFAULT_TOPIC, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        text = _text(query)
        if not text:
            return []
        params = {"text": text, "size": max(1, min(limit, 250))}
        data = (await self.http.get(API, params=params)).json()
        objects = data.get("objects") if isinstance(data, dict) else None
        items = []
        for obj in objects or []:
            pkg = (obj or {}).get("package") or {}
            name = pkg.get("name")
            if not name:
                continue
            links = pkg.get("links") or {}
            downloads = (obj.get("downloads") or {}).get("weekly")
            score = obj.get("searchScore") or (obj.get("score") or {}).get("final")
            items.append(
                self.item(
                    title=name,
                    url=links.get("npm") or f"https://www.npmjs.com/package/{name}",
                    snippet=pkg.get("description") or None,
                    author=(pkg.get("publisher") or {}).get("username"),
                    published=_date(pkg.get("date")),
                    engagement={"downloads": downloads} if downloads is not None else {},
                    tags=[k for k in pkg.get("keywords") or [] if isinstance(k, str)],
                    extra={
                        "version": pkg.get("version"),
                        "score": score,
                        "repository": links.get("repository"),
                        "homepage": links.get("homepage"),
                    },
                )
            )
            if len(items) >= limit:
                break
        return items
