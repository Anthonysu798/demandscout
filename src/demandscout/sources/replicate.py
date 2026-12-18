"""Replicate: featured and official models from the public Explore page (robots.txt allows
it). Replicate's API needs a token for listing models, so we read the page instead."""

from __future__ import annotations

import re

from bs4 import BeautifulSoup

from ..models import Capability, Item, Window
from ..registry import Source

PAGE = "https://replicate.com/explore"
_MODEL_HREF = re.compile(r"^/?([\w.-]+)/([\w.-]+)/?$")
_RUNS = re.compile(r"^([\d.,]+[KMB]?)\s*runs$", re.I)
_NOT_OWNERS = {"collections", "explore", "docs", "blog", "pricing", "about", "changelog"}


class Replicate(Source):
    name = "replicate"
    title = "Replicate"
    homepage = "https://replicate.com/explore"
    capabilities = frozenset({Capability.TRENDING})
    via = "page"
    ttl = 21600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        resp = await self.http.get(PAGE, check_robots=True)
        soup = BeautifulSoup(resp.text, "html.parser")
        words = re.findall(r"[a-z0-9]+", (topic or "").lower()[:200])
        seen: set[str] = set()
        items = []
        for a in soup.find_all("a", href=True):
            m = _MODEL_HREF.match(a["href"])
            if not m or m.group(1).lower() in _NOT_OWNERS:
                continue
            texts = [" ".join(p.get_text(" ", strip=True).split()) for p in a.find_all("p")]
            runs = next((t for t in texts if _RUNS.match(t)), None)
            if runs is None:  # a model card always shows its run count
                continue
            slug = f"{m.group(1)}/{m.group(2)}"
            if slug in seen:
                continue
            desc = next((t for t in texts if t and not _RUNS.match(t)), None)
            if words and not any(re.search(rf"\b{w}", f"{slug} {desc or ''}".lower()) for w in words):
                continue
            seen.add(slug)
            section = a.find_previous("h2")
            items.append(
                self.item(
                    title=slug,
                    url=f"https://replicate.com/{slug}",
                    snippet=desc,
                    author=m.group(1),
                    extra={"runs": runs,
                           "section": section.get_text(strip=True) if section else None},
                )
            )
            if len(items) >= limit:
                break
        return items
