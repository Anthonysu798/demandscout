"""The search route: reach sites that block direct access through a web search provider.

`web_search` asks the user's configured provider (SearXNG, Brave, Tavily or Exa) for pages
the search engine has already indexed and returns their title, snippet, date and link. The
search-route sources below never fetch the target site itself.
"""

from __future__ import annotations

import asyncio
import html
import json
import re
import weakref
from collections.abc import Sequence
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from itertools import zip_longest
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlsplit

import httpx

from ..config import Settings
from ..http import RateLimited
from ..models import Capability, Item
from ..registry import Context, NeedsSetup, Source

QUERY_MAX = 200
BRAVE = "https://api.search.brave.com/res/v1/web/search"
TAVILY = "https://api.tavily.com/search"
EXA = "https://api.exa.ai/search"

NO_PROVIDER = "Configure a search provider: SEARXNG_URL, BRAVE_API_KEY, TAVILY_API_KEY or EXA_API_KEY"
SETUP_HINT = (
    "Needs a web search provider. Free and keyless: run a local SearXNG with "
    "`docker compose -f docker-compose.searxng.yml up -d` and set SEARXNG_URL=http://localhost:8888. "
    "Or set BRAVE_API_KEY, TAVILY_API_KEY or EXA_API_KEY (optionally SEARCH_PROVIDER to pick one)."
)

# provider -> settings field holding its URL or key; order decides when SEARCH_PROVIDER is unset
PROVIDER_KEYS = {
    "searxng": "searxng_url",
    "brave": "brave_api_key",
    "tavily": "tavily_api_key",
    "exa": "exa_api_key",
}

_TAG = re.compile(r"<[^>]+>")


def provider(settings: Settings) -> str | None:
    """The provider to use, or None when none is configured (or the chosen one lacks its key)."""
    chosen = (settings.search_provider or "").strip().lower()
    if chosen:
        field = PROVIDER_KEYS.get(chosen)
        return chosen if field and getattr(settings, field) else None
    for name, field in PROVIDER_KEYS.items():
        if getattr(settings, field):
            return name
    return None


def _clean(raw: Any) -> str | None:
    if not raw or not isinstance(raw, str):
        return None
    text = " ".join(html.unescape(_TAG.sub("", raw)).split())
    return text or None


def _date(raw: Any) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    dt: datetime | None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            dt = parsedate_to_datetime(raw)  # RFC 2822, e.g. Tavily news dates
        except (TypeError, ValueError):
            return None
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _json(resp: httpx.Response) -> dict:
    try:
        data = resp.json()
    except ValueError as exc:
        raise ValueError(f"search provider returned non-JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise ValueError("search provider returned an unexpected payload")
    return data


def _with_sites(query: str, domains: list[str]) -> str:
    if not domains:
        return query
    if len(domains) == 1:
        return f"{query} site:{domains[0]}"
    return f"{query} ({' OR '.join(f'site:{d}' for d in domains)})"


def _hosts(domains: list[str]) -> list[str]:
    """Bare hosts for providers whose domain filter takes hosts, not paths."""
    return list(dict.fromkeys(d.split("/", 1)[0] for d in domains))


MAX_CONCURRENT = 3  # search engines throttle bursts; queue instead of flooding
ROWS_TTL = 600  # identical searches within 10 minutes reuse the rows
FETCH_ROWS = 20

_LOOP_STATE: weakref.WeakKeyDictionary = weakref.WeakKeyDictionary()


def _state() -> tuple[asyncio.Semaphore, dict[str, asyncio.Future]]:
    loop = asyncio.get_running_loop()
    if loop not in _LOOP_STATE:
        _LOOP_STATE[loop] = (asyncio.Semaphore(MAX_CONCURRENT), {})
    return _LOOP_STATE[loop]


async def _rows(ctx: Context, name: str, query: str, limit: int, domains: list[str]) -> list[dict]:
    """Provider rows, shared: one request per identical search (in flight or recent)."""
    want = max(limit, FETCH_ROWS)
    key = f"web:{name}:{want}:{json.dumps([query, sorted(domains)])}"
    hit = ctx.store.get(key)
    if hit is not None and hit[1]:
        return hit[0]
    sem, inflight = _state()
    pending = inflight.get(key)
    if pending is None:

        async def fetch() -> list[dict]:
            async with sem:
                rows = await _PROVIDERS[name](ctx, query, want, domains)
            if rows:  # empty often means a throttled engine: ask again next time
                ctx.store.set(key, rows, ROWS_TTL)
            return rows

        pending = asyncio.ensure_future(fetch())
        inflight[key] = pending
        pending.add_done_callback(lambda _: inflight.pop(key, None))
    return await asyncio.shield(pending)


async def web_search(
    ctx: Context,
    query: str,
    limit: int,
    include_domain: str | Sequence[str] | None = None,
    *,
    source: str = "websearch",
) -> list[Item]:
    """Search the web through the configured provider; `include_domain` restricts to site(s)."""
    name = provider(ctx.settings)
    if name is None:
        raise NeedsSetup(NO_PROVIDER)
    query = " ".join(query.split())[:QUERY_MAX]
    if include_domain is None:
        domains: list[str] = []
    elif isinstance(include_domain, str):
        domains = [include_domain]
    else:
        domains = list(include_domain)
    rows = await _rows(ctx, name, query, max(1, limit), domains)
    items: list[Item] = []
    for row in rows:
        title, url = _clean(row.get("title")), row.get("url")
        if not title or not isinstance(url, str) or not url.startswith("http"):
            continue
        items.append(
            Item(
                title=title, url=url, source=source, via="search",
                snippet=_clean(row.get("snippet")), published=_date(row.get("published")),
            )
        )
        if len(items) >= limit:
            break
    return items


async def _searxng(ctx: Context, query: str, limit: int, domains: list[str]) -> list[dict]:
    base = str(ctx.settings.searxng_url).rstrip("/")
    try:
        resp = await ctx.http.get(
            f"{base}/search",
            params={"q": _with_sites(query, domains), "format": "json", "pageno": 1},
            headers={"Accept": "application/json"},
        )
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            raise NeedsSetup(
                f"SearXNG at {base} refused format=json: add json to search.formats in its "
                "settings.yml (see searxng/settings.yml in this repo)"
            ) from exc
        raise
    data = _json(resp)
    rows = [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content"),
         "published": r.get("publishedDate")}
        for r in data.get("results") or []
        if isinstance(r, dict)
    ]
    down = [e for e in data.get("unresponsive_engines") or [] if isinstance(e, list) and e]
    if not rows and down:
        # every engine SearXNG asked is paused or refusing: say so instead of "no results"
        why = ", ".join(f"{e[0]} ({e[1]})" if len(e) > 1 else str(e[0]) for e in down)
        raise RateLimited(f"SearXNG engines unavailable: {why}")
    return rows


async def _brave(ctx: Context, query: str, limit: int, domains: list[str]) -> list[dict]:
    resp = await ctx.http.get(
        BRAVE,
        params={"q": _with_sites(query, domains), "count": min(max(limit, 10), 20)},
        headers={
            "Accept": "application/json",
            "X-Subscription-Token": str(ctx.settings.brave_api_key),
        },
    )
    web = _json(resp).get("web") or {}
    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("description"),
         "published": r.get("page_age")}
        for r in (web.get("results") or [] if isinstance(web, dict) else [])
        if isinstance(r, dict)
    ]


async def _tavily(ctx: Context, query: str, limit: int, domains: list[str]) -> list[dict]:
    body: dict[str, Any] = {
        "query": query, "max_results": min(max(limit, 5), 20), "search_depth": "basic",
    }
    if domains:
        body["include_domains"] = _hosts(domains)
    resp = await ctx.http.post(
        TAVILY, json=body, headers={"Authorization": f"Bearer {ctx.settings.tavily_api_key}"}
    )
    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content"),
         "published": r.get("published_date")}
        for r in _json(resp).get("results") or []
        if isinstance(r, dict)
    ]


async def _exa(ctx: Context, query: str, limit: int, domains: list[str]) -> list[dict]:
    body: dict[str, Any] = {
        "query": query,
        "numResults": min(max(limit, 5), 25),
        "contents": {"text": {"maxCharacters": 400}},
    }
    if domains:
        body["includeDomains"] = _hosts(domains)
    resp = await ctx.http.post(EXA, json=body, headers={"x-api-key": str(ctx.settings.exa_api_key)})
    return [
        {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("text"),
         "published": r.get("publishedDate")}
        for r in _json(resp).get("results") or []
        if isinstance(r, dict)
    ]


_PROVIDERS = {"searxng": _searxng, "brave": _brave, "tavily": _tavily, "exa": _exa}


# --- search-route sources ------------------------------------------------------------------


class _SearchRoute(Source):
    """A site reached only through web search results. Never requests the site itself."""

    via = "search"
    ttl = 3600
    setup_hint = SETUP_HINT
    domains: ClassVar[tuple[str, ...]]  # "host" or "host/path-prefix"; first one is primary
    title_suffix: ClassVar[re.Pattern[str] | None] = None

    def configured(self) -> bool:
        return provider(self.settings) is not None

    def _matches(self, url: str) -> bool:
        parts = urlsplit(url)
        host = (parts.hostname or "").lower()
        for domain in self.domains:
            d_host, _, d_path = domain.partition("/")
            if (host == d_host or host.endswith("." + d_host)) and parts.path.startswith(
                f"/{d_path}" if d_path else "/"
            ):
                return True
        return False

    def _shape(self, item: Item) -> Item:
        if self.title_suffix is not None:
            title = self.title_suffix.sub("", item.title).strip()
            if title:
                item.title = title
        return item

    async def _route(self, query: str, limit: int) -> list[Item]:
        # ask for a few extra: results outside the target site are dropped below
        found = await web_search(
            self.ctx, query, min(limit * 2, 50), list(self.domains), source=self.name
        )
        shaped = [self._shape(i) for i in found if self._matches(i.url)]
        seen: set[str] = set()
        return [i for i in shaped if not (i.url in seen or seen.add(i.url))][:limit]

    async def search(self, query: str, limit: int) -> list[Item]:
        return await self._route(query, limit)

    async def pain(self, topic: str, limit: int) -> list[Item]:
        # One plain query: engines throttle bursts and handle OR badly. The phrase
        # classifier in pain_points picks out the asks and complaints.
        return await self._route(topic, limit)

    async def health(self) -> int:
        return len(await self.search("side project", 3))


class IndieHackers(_SearchRoute):
    name = "indiehackers"
    title = "Indie Hackers (via web search)"
    homepage = "https://www.indiehackers.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN})
    domains = ("indiehackers.com",)
    title_suffix = re.compile(r"\s*[-–—|]\s*Indie Hackers\s*$", re.I)


class XWeb(_SearchRoute):
    name = "x_web"
    title = "X / Twitter (via web search)"
    homepage = "https://x.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN})
    domains = ("x.com", "twitter.com")
    hosts = frozenset({"x.com", "twitter.com", "www.x.com", "www.twitter.com",
                       "mobile.x.com", "mobile.twitter.com"})

    def _matches(self, url: str) -> bool:
        # Only posts and profiles: not developer.x.com, transparency.twitter.com and the like.
        parts = urlsplit(url)
        return (parts.hostname or "").lower() in self.hosts and parts.path.strip("/") != ""

    async def pain(self, topic: str, limit: int) -> list[Item]:
        return [i for i in await super().pain(topic, limit * 2) if "/status/" in i.url][:limit]


_SUBREDDIT = re.compile(r"^/r/([A-Za-z0-9_]{2,21})(?:/|$)")


class RedditWeb(_SearchRoute):
    name = "reddit_web"
    title = "Reddit (via web search)"
    homepage = "https://www.reddit.com"
    capabilities = frozenset({Capability.SEARCH, Capability.PAIN, Capability.COMMUNITY})
    domains = ("reddit.com",)
    title_suffix = re.compile(r"\s*[-–—|]\s*Reddit\s*$", re.I)

    async def pain(self, topic: str, limit: int) -> list[Item]:
        # A plain search finds discussions; adding "recommendations" finds people asking
        # for options. Two searches (one more than other routes): Reddit is where asks are.
        # The second is optional: it gets half the source's time and may fail on its own.
        asks_time = self.settings.source_timeout / 2
        plain, asks = await asyncio.gather(
            self._route(topic, limit),
            asyncio.wait_for(self._route(f"{topic} recommendations", limit), asks_time),
            return_exceptions=True,
        )
        if isinstance(plain, BaseException):
            if isinstance(asks, BaseException) or not asks:
                raise plain
            plain = []
        extra = [] if isinstance(asks, BaseException) else asks
        # Alternate the two lists so the asks aren't cut off when the plain search fills limit.
        mixed = [i for pair in zip_longest(plain, extra) for i in pair if i is not None]
        seen: set[str] = set()
        return [i for i in mixed if not (i.url in seen or seen.add(i.url))][:limit]

    async def communities(self, idea: str, limit: int) -> list[Item]:
        found = await web_search(self.ctx, idea, 20, list(self.domains), source=self.name)
        counts: dict[str, int] = {}
        names: dict[str, str] = {}
        examples: dict[str, str] = {}
        for item in found:
            if not self._matches(item.url):
                continue
            m = _SUBREDDIT.match(urlsplit(item.url).path)
            if not m:
                continue
            key = m.group(1).lower()
            names.setdefault(key, m.group(1))
            examples.setdefault(key, item.title)
            counts[key] = counts.get(key, 0) + 1
        ranked = sorted(counts, key=lambda k: -counts[k])  # stable: ties keep first-seen order
        return [
            self.item(
                title=f"r/{names[k]}",
                url=f"https://www.reddit.com/r/{names[k]}/",
                snippet=f"{counts[k]} matching post(s) in web results, e.g. “{examples[k]}”",
                engagement={"votes": counts[k]},
            )
            for k in ranked[:limit]
        ]


class _StoreRoute(_SearchRoute):
    capabilities = frozenset({Capability.SEARCH, Capability.COMPETITORS})
    id_param: ClassVar[str | None] = None

    def _shape(self, item: Item) -> Item:
        item = super()._shape(item)
        parts = urlsplit(item.url)
        app_id = None
        if self.id_param:
            app_id = (parse_qs(parts.query).get(self.id_param) or [None])[0]
        elif parts.path.startswith("/detail/"):
            app_id = parts.path.rstrip("/").rsplit("/", 1)[-1]
        if app_id:
            item.extra["app_id"] = app_id
            if self.id_param:  # one URL per app, whatever locale the engine linked
                item = item.model_copy(update={
                    "url": f"{parts.scheme}://{parts.netloc}{parts.path}?{self.id_param}={app_id}"
                })
        return item


class GooglePlay(_StoreRoute):
    name = "googleplay"
    title = "Google Play (via web search)"
    homepage = "https://play.google.com/store/apps"
    domains = ("play.google.com/store/apps",)
    id_param = "id"
    title_suffix = re.compile(r"\s*[-–—|]\s*Apps? (on|bei|en|sur|su|no|op) Google Play\s*$", re.I)


class ChromeStore(_StoreRoute):
    name = "chromestore"
    title = "Chrome Web Store (via web search)"
    homepage = "https://chromewebstore.google.com"
    domains = ("chromewebstore.google.com",)
    title_suffix = re.compile(r"\s*[-–—|]\s*Chrome Web Store\s*$", re.I)
