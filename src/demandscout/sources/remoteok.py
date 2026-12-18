"""Remote OK jobs via its public JSON API (`remoteok.com/api`).

Remote OK's API terms ask users to link back and name Remote OK as the source: every item
links to the job page on remoteok.com and carries extra["attribution"] = "Remote OK".
"""

from __future__ import annotations

import html
import re
from datetime import datetime
from urllib.parse import urlsplit

from ..models import Capability, Item, Window
from ..registry import Source

API = "https://remoteok.com/api"
_TAG = re.compile(r"<[^>]+>")


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower()[:200])


def _date(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(value) if value else None
    except ValueError:
        return None


class RemoteOK(Source):
    name = "remoteok"
    title = "Remote OK"
    homepage = "https://remoteok.com"
    capabilities = frozenset({Capability.TRENDING, Capability.SEARCH})
    ttl = 3600

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        words = _words(topic or "")
        return await self._jobs(words, limit)

    async def search(self, query: str, limit: int) -> list[Item]:
        words = _words(query)
        return await self._jobs(words, limit) if words else []

    async def _jobs(self, words: list[str], limit: int) -> list[Item]:
        params = {"tag": words[0]} if words else None
        data = (await self.http.get(API, params=params)).json()
        if not isinstance(data, list):
            return []
        need = (len(words) + 1) // 2
        scored = []
        for job in data:
            # the first element is the API's legal notice, not a job
            if not isinstance(job, dict) or not job.get("id") or not job.get("position"):
                continue
            parts = urlsplit(job.get("url") or "")
            if parts.netloc.lower() != "remoteok.com":
                continue
            url = parts._replace(scheme="https", netloc="remoteok.com").geturl()
            tags = [t for t in job.get("tags") or [] if isinstance(t, str)]
            hay = " ".join([job["position"], job.get("company") or "", *tags]).lower()
            score = sum(bool(re.search(rf"\b{w}", hay)) for w in words)
            if words and score < need:
                continue
            company = html.unescape(job.get("company") or "")
            position = html.unescape(job["position"])
            lo, hi = job.get("salary_min") or 0, job.get("salary_max") or 0
            scored.append((score, self.item(
                title=f"{position} at {company}" if company else position,
                url=url,
                snippet=_snippet(job.get("description")),
                author=company or None,
                published=_date(job.get("date")),
                tags=tags,
                extra={"attribution": "Remote OK", "company": company or None,
                       "location": job.get("location") or None,
                       "salary": f"${lo:,}–${hi:,}" if lo and hi else None},
            )))
        scored.sort(key=lambda s: -s[0])
        return [it for _, it in scored[:limit]]


def _snippet(raw: str | None) -> str | None:
    if not raw:
        return None
    text = " ".join(html.unescape(_TAG.sub(" ", raw)).split())
    return text[:280] or None
