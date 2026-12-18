"""Hugging Face: trending models, Spaces and daily papers; model/Space search (public API)."""

from __future__ import annotations

import asyncio
import re
from datetime import datetime
from typing import Any

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://huggingface.co/api"
SITE = "https://huggingface.co"
_WORD = re.compile(r"[a-z0-9]+")


def _date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _interleave(lists: list[list[Item]]) -> list[Item]:
    out: list[Item] = []
    for i in range(max((len(x) for x in lists), default=0)):
        out.extend(x[i] for x in lists if i < len(x))
    return out


class HuggingFace(Source):
    name = "huggingface"
    title = "Hugging Face"
    homepage = "https://huggingface.co"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    ttl = 3600

    async def _json(self, url: str, params: dict) -> Any:
        return (await self.http.get(url, params=params)).json()

    def _repos(self, data: Any, kind: str) -> list[Item]:
        items = []
        for r in data if isinstance(data, list) else []:
            rid = r.get("id") if isinstance(r, dict) else None
            if not rid or not isinstance(rid, str):
                continue
            path = rid if kind == "model" else f"spaces/{rid}"
            eng = {"likes": r.get("likes") or 0}
            if kind == "model":
                eng["downloads"] = r.get("downloads") or 0
            tags = [t for t in r.get("tags") or [] if isinstance(t, str)][:8]
            items.append(
                self.item(
                    title=rid,
                    url=f"{SITE}/{path}",
                    snippet=r.get("pipeline_tag") if kind == "model" else r.get("sdk"),
                    author=rid.split("/", 1)[0] if "/" in rid else None,
                    published=_date(r.get("createdAt")),
                    engagement=eng,
                    tags=tags,
                    extra={"kind": kind, "trending_score": r.get("trendingScore")},
                )
            )
        return items

    def _papers(self, data: Any) -> list[Item]:
        items = []
        for e in data if isinstance(data, list) else []:
            paper = e.get("paper") if isinstance(e, dict) else None
            if not isinstance(paper, dict) or not paper.get("id"):
                continue
            title = e.get("title") or paper.get("title")
            if not title:
                continue
            summary = paper.get("ai_summary") or e.get("summary") or paper.get("summary") or ""
            authors = [a.get("name") for a in paper.get("authors") or [] if isinstance(a, dict)]
            items.append(
                self.item(
                    title=" ".join(title.split()),
                    url=f"{SITE}/papers/{paper['id']}",
                    snippet=" ".join(summary.split())[:300] or None,
                    author=", ".join(a for a in authors[:3] if a) or None,
                    published=_date(e.get("publishedAt") or paper.get("publishedAt")),
                    engagement={
                        "votes": paper.get("upvotes") or 0,
                        "comments": e.get("numComments") or 0,
                    },
                    extra={"kind": "paper", "github": paper.get("githubRepo")},
                )
            )
        return items

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        n = 100 if topic else max(1, min(limit, 100))
        trend = {"sort": "trendingScore", "limit": n}
        models, spaces, papers = await asyncio.gather(
            self._json(f"{API}/models", trend),
            self._json(f"{API}/spaces", trend),
            self._json(f"{API}/daily_papers", {"limit": n}),
        )
        items = _interleave(
            [self._repos(models, "model"), self._repos(spaces, "space"), self._papers(papers)]
        )
        if topic:
            # every topic word must appear in the id/title ("deepseek-ai" -> deepseek AND ai)
            words = _WORD.findall(topic.lower()) or [topic.lower()]
            items = [i for i in items if all(w in i.title.lower() for w in words)]
        return items[:limit]

    async def search(self, query: str, limit: int) -> list[Item]:
        params = {"search": query[:200], "limit": max(1, min(limit, 100))}
        models, spaces = await asyncio.gather(
            self._json(f"{API}/models", params), self._json(f"{API}/spaces", params)
        )
        return _interleave([self._repos(models, "model"), self._repos(spaces, "space")])[:limit]
