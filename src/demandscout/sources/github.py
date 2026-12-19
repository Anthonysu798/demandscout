"""GitHub: the public trending page (robots allows it), repo search and feature-request issues."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any
from urllib.parse import quote

from bs4 import BeautifulSoup

from ..models import Capability, Item, Window
from ..registry import Source
from ..relevance import keywords

_QUALIFIED = re.compile(r'"|\b[a-z]+:\S')  # a quoted phrase or a qualifier like language:go

SITE = "https://github.com"
API = "https://api.github.com"
SINCE = {"day": "daily", "week": "weekly", "month": "monthly"}
_WORD = re.compile(r"[a-z0-9+#]+")
_NUMBER = re.compile(r"[\d,]+")

# Topics that name a language get GitHub's own per-language trending page.
LANGUAGES = {
    "python": "python", "javascript": "javascript", "typescript": "typescript", "go": "go",
    "golang": "go", "rust": "rust", "java": "java", "kotlin": "kotlin", "swift": "swift",
    "ruby": "ruby", "php": "php", "c": "c", "c++": "c++", "cpp": "c++", "c#": "c#",
    "csharp": "c#", "dart": "dart", "elixir": "elixir", "scala": "scala", "zig": "zig",
    "lua": "lua", "shell": "shell", "bash": "shell", "html": "html", "css": "css", "vue": "vue",
    "svelte": "svelte", "haskell": "haskell", "r": "r", "julia": "julia", "nim": "nim",
    "ocaml": "ocaml", "clojure": "clojure", "erlang": "erlang", "jupyter notebook":
    "jupyter-notebook", "objective-c": "objective-c", "perl": "perl", "solidity": "solidity",
    "mojo": "mojo", "gdscript": "gdscript",
}


def _int(text: str | None) -> int:
    match = _NUMBER.search(text or "")
    return int(match.group().replace(",", "")) if match else 0


def _date(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


class GitHub(Source):
    name = "github"
    title = "GitHub"
    homepage = "https://github.com"
    capabilities = frozenset(
        {Capability.TRENDING, Capability.SEARCH, Capability.PAIN, Capability.COMPETITORS}
    )
    via = "api"
    ttl = 3600

    @property
    def phrase_queries(self) -> bool:  # type: ignore[override]
        # Keyless search allows 10 requests a minute: phrase variants only with a token.
        return bool(self.settings.github_token)

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
        if self.settings.github_token:
            headers["Authorization"] = f"Bearer {self.settings.github_token}"
        return headers

    async def trending(self, topic: str | None, window: Window, limit: int) -> list[Item]:
        since = SINCE.get(window, "weekly")
        topic_key = (topic or "").strip().lower()
        language = LANGUAGES.get(topic_key)
        url = f"{SITE}/trending/{quote(language, safe='')}" if language else f"{SITE}/trending"
        page = await self.http.get(url, params={"since": since}, check_robots=True)
        items = self._parse_trending(page.text, window)
        if topic_key and not language:
            words = [w for w in _WORD.findall(topic_key) if len(w) >= 3] or [topic_key]
            items = [
                i for i in items
                if any(w in f"{i.title} {i.snippet or ''}".lower() for w in words)
            ]
        return items[:limit]

    def _parse_trending(self, text: str, window: Window) -> list[Item]:
        soup = BeautifulSoup(text, "html.parser")
        items = []
        for row in soup.select("article.Box-row"):
            link = row.select_one("h2 a[href]")
            href = (link.get("href") or "").strip("/") if link else ""
            if href.count("/") != 1:
                continue
            desc = row.select_one("p")
            lang = row.select_one('[itemprop="programmingLanguage"]')
            stars = row.select_one('a[href$="/stargazers"]')
            forks = row.select_one('a[href$="/forks"]')
            period = row.select_one("span.float-sm-right")
            items.append(
                self.item(
                    title=href,
                    url=f"{SITE}/{href}",
                    via="page",
                    snippet=" ".join(desc.get_text(" ").split()) if desc else None,
                    author=href.split("/")[0],
                    engagement={"stars": _int(stars.get_text() if stars else None)},
                    tags=[lang.get_text(strip=True)] if lang else [],
                    extra={
                        "stars_period": _int(period.get_text() if period else None),
                        "period": window,
                        "language": lang.get_text(strip=True) if lang else None,
                        "forks": _int(forks.get_text() if forks else None),
                    },
                )
            )
        return items

    async def search(self, query: str, limit: int) -> list[Item]:
        # Repository search needs every word to match, so send keywords, not the sentence:
        # four first, then two if four find nothing.
        if _QUALIFIED.search(query):  # already a GitHub query: send it as written
            return await self._repos(query.strip()[:200], limit)
        terms = keywords(query[:200], 4)
        if not terms:
            return []
        items = await self._repos(" ".join(terms), limit)
        if not items and len(terms) > 2:
            items = await self._repos(" ".join(terms[:2]), limit)
        return items

    async def _repos(self, q: str, limit: int) -> list[Item]:
        params = {"q": q, "sort": "stars", "order": "desc", "per_page": max(1, min(limit, 100))}
        data = (
            await self.http.get(
                f"{API}/search/repositories", params=params, headers=self._headers()
            )
        ).json()
        items = []
        for r in (data.get("items") if isinstance(data, dict) else None) or []:
            if not isinstance(r, dict) or not r.get("full_name") or not r.get("html_url"):
                continue
            items.append(
                self.item(
                    title=r["full_name"],
                    url=r["html_url"],
                    snippet=r.get("description"),
                    author=(r.get("owner") or {}).get("login"),
                    published=_date(r.get("pushed_at") or r.get("updated_at")),
                    engagement={"stars": r.get("stargazers_count") or 0},
                    tags=[t for t in r.get("topics") or [] if isinstance(t, str)][:8],
                    extra={
                        "language": r.get("language"),
                        "forks": r.get("forks_count") or 0,
                        "open_issues": r.get("open_issues_count") or 0,
                    },
                )
            )
        return items[:limit]

    async def competitors(self, idea: str, limit: int) -> list[Item]:
        return await self.search(idea, limit)

    async def pain(self, topic: str, limit: int) -> list[Item]:
        # Quoted phrase queries ("I wish there was" …) go as written; plain topics as keywords.
        terms = topic[:200] if '"' in topic else " ".join(keywords(topic[:200], 4))
        params = {
            "q": f'{terms} "feature request" is:issue in:title,body',
            "sort": "reactions", "order": "desc", "per_page": max(1, min(limit, 100)),
        }
        data = (
            await self.http.get(f"{API}/search/issues", params=params, headers=self._headers())
        ).json()
        items = []
        for r in (data.get("items") if isinstance(data, dict) else None) or []:
            if not isinstance(r, dict) or not r.get("title") or not r.get("html_url"):
                continue
            body = " ".join((r.get("body") or "").split())
            repo = (r.get("repository_url") or "").removeprefix(f"{API}/repos/") or None
            items.append(
                self.item(
                    title=r["title"],
                    url=r["html_url"],
                    snippet=body[:300] or None,
                    author=(r.get("user") or {}).get("login"),
                    published=_date(r.get("created_at")),
                    engagement={
                        "comments": r.get("comments") or 0,
                        "votes": (r.get("reactions") or {}).get("total_count") or 0,
                    },
                    extra={"repo": repo, "state": r.get("state")},
                )
            )
        return items[:limit]
