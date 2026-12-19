import json
from pathlib import Path
from urllib.parse import urlsplit

import httpx
import pytest
import respx

from demandscout.models import Capability
from demandscout.registry import NeedsSetup, run
from demandscout.sources.websearch import (
    ChromeStore,
    GooglePlay,
    IndieHackers,
    RedditWeb,
    XWeb,
    web_search,
)
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "websearch"
SEARX = "http://searx.test"
BRAVE = "https://api.search.brave.com/res/v1/web/search"
TAVILY = "https://api.tavily.com/search"
EXA = "https://api.exa.ai/search"
ROUTE_CLASSES = [IndieHackers, XWeb, RedditWeb, GooglePlay, ChromeStore]


def load(name):
    return json.loads((FIX / name).read_text())


def searx(ctx):
    return with_settings(ctx, searxng_url=SEARX)


# --- providers -----------------------------------------------------------------------


async def test_websearch_needs_setup_without_provider(ctx):
    with pytest.raises(NeedsSetup, match="SEARXNG_URL"):
        await web_search(ctx, "habit tracker", 5)
    assert all(not cls(ctx).configured() for cls in ROUTE_CLASSES)


async def test_websearch_provider_without_key_needs_setup(ctx):
    c = with_settings(ctx, search_provider="brave")
    with pytest.raises(NeedsSetup):
        await web_search(c, "habit tracker", 5)


@respx.mock
async def test_websearch_searxng_request_and_parse(ctx):
    route = respx.get(f"{SEARX}/search").respond(json=load("searxng_indiehackers.json"))
    items = await web_search(searx(ctx), "habit tracker", 3, "indiehackers.com", source="t")
    params = route.calls[0].request.url.params
    assert params["format"] == "json"
    assert params["q"] == "habit tracker site:indiehackers.com"
    assert len(items) == 3
    assert all(i.title and i.url and i.via == "search" and i.source == "t" for i in items)
    assert items[0].snippet


@respx.mock
async def test_websearch_searxng_json_disabled_needs_setup(ctx):
    respx.get(f"{SEARX}/search").respond(403, text="Forbidden")
    with pytest.raises(NeedsSetup, match="json"):
        await web_search(searx(ctx), "habit tracker", 3)


@respx.mock
async def test_websearch_searxng_engines_down_is_rate_limited(ctx):
    from demandscout.http import RateLimited

    respx.get(f"{SEARX}/search").respond(json={"results": [], "unresponsive_engines": [
        ["google cse", "Suspended: too many requests"], ["duckduckgo", "CAPTCHA"]]})
    with pytest.raises(RateLimited, match="google cse"):
        await web_search(searx(ctx), "habit tracker", 3)
    result = await run(searx(ctx), [IndieHackers(searx(ctx))], "search", limit=3, query="h")
    assert result.statuses[0].status == "rate_limited"


@respx.mock
async def test_websearch_brave_request_and_parse(ctx):
    route = respx.get(BRAVE).respond(json=load("brave.json"))
    c = with_settings(ctx, brave_api_key="bk-test")
    items = await web_search(c, "habit tracker", 5, "indiehackers.com")
    req = route.calls[0].request
    assert req.headers["X-Subscription-Token"] == "bk-test"
    assert req.url.params["q"] == "habit tracker site:indiehackers.com"
    assert len(items) == 2  # the untitled result is dropped
    assert "<strong>" not in items[0].title and "<strong>" not in (items[0].snippet or "")
    assert items[0].published is not None and items[0].published.year == 2026


@respx.mock
async def test_websearch_tavily_request_and_parse(ctx):
    route = respx.post(TAVILY).respond(json=load("tavily.json"))
    c = with_settings(ctx, tavily_api_key="tv-test")
    items = await web_search(c, "habit tracker", 5, ["reddit.com", "old.reddit.com"])
    req = route.calls[0].request
    body = json.loads(req.content)
    assert req.headers["Authorization"] == "Bearer tv-test"
    assert body["query"] == "habit tracker"  # domain filter, not site:
    assert body["include_domains"] == ["reddit.com", "old.reddit.com"]
    assert len(items) == 2 and items[0].published is not None


@respx.mock
async def test_websearch_exa_request_and_parse(ctx):
    route = respx.post(EXA).respond(json=load("exa.json"))
    c = with_settings(ctx, exa_api_key="exa-test")
    items = await web_search(c, "habit tracker", 5, "chromewebstore.google.com")
    req = route.calls[0].request
    body = json.loads(req.content)
    assert req.headers["x-api-key"] == "exa-test"
    assert body["includeDomains"] == ["chromewebstore.google.com"]
    assert body["query"] == "habit tracker"
    assert len(items) == 2 and items[0].snippet


@respx.mock
async def test_websearch_explicit_provider_wins(ctx):
    route = respx.post(EXA).respond(json=load("exa.json"))
    c = with_settings(ctx, search_provider="exa", exa_api_key="k", searxng_url=SEARX)
    await web_search(c, "x", 2)
    assert route.called


@respx.mock
async def test_websearch_clips_query(ctx):
    route = respx.get(f"{SEARX}/search").respond(json={"results": []})
    await web_search(searx(ctx), "a" * 500, 3, "x.com")
    assert route.calls[0].request.url.params["q"] == "a" * 200 + " site:x.com"


@respx.mock
async def test_websearch_bad_payload(ctx):
    respx.get(f"{SEARX}/search").respond(json={})
    assert await web_search(searx(ctx), "x", 3) == []
    respx.get(f"{SEARX}/search").respond(text="<html>nope</html>")
    with pytest.raises(ValueError):
        await web_search(searx(ctx), "x", 3)


# --- search-route sources ------------------------------------------------------------


@respx.mock
async def test_indiehackers_search(ctx):
    respx.get(f"{SEARX}/search").respond(json=load("searxng_indiehackers.json"))
    src = IndieHackers(searx(ctx))
    assert src.configured() and src.via == "search"
    items = await src.search("habit tracker", 5)
    assert len(items) >= 1
    assert all(i.source == "indiehackers" and i.via == "search" for i in items)
    assert all(urlsplit(i.url).hostname.endswith("indiehackers.com") for i in items)
    assert not any(i.title.endswith("Indie Hackers") for i in items)


@respx.mock
async def test_reddit_web_extracts_subreddits(ctx):
    route = respx.get(f"{SEARX}/search").respond(json=load("searxng_reddit.json"))
    items = await RedditWeb(searx(ctx)).communities("habit tracker", 10)
    assert "site:reddit.com" in route.calls[0].request.url.params["q"]
    by_url = {i.url: i for i in items}
    assert "https://www.reddit.com/r/ProductivityApps/" in by_url
    assert by_url["https://www.reddit.com/r/ProductivityApps/"].engagement["votes"] == 3
    assert by_url["https://www.reddit.com/r/productivity/"].engagement["votes"] == 2
    assert items[0].title == "r/ProductivityApps"  # most mentioned first
    assert len(by_url) == len(items)  # unique
    assert all(i.source == "reddit_web" for i in items)


@respx.mock
async def test_x_web_keeps_twitter_results(ctx):
    respx.get(f"{SEARX}/search").respond(json={"results": [
        {"title": "a on X", "url": "https://x.com/a/status/1", "content": "hi"},
        {"title": "b on Twitter", "url": "https://twitter.com/b/status/2", "content": "yo"},
        {"title": "elsewhere", "url": "https://example.com/x.com", "content": "no"},
    ]})
    items = await XWeb(searx(ctx)).search("habit tracker", 5)
    assert [i.url for i in items] == ["https://x.com/a/status/1", "https://twitter.com/b/status/2"]


@respx.mock
async def test_googleplay_competitors_clean_titles(ctx):
    respx.get(f"{SEARX}/search").respond(json=load("searxng_googleplay.json"))
    items = await GooglePlay(searx(ctx)).competitors("habit tracker", 5)
    assert items and all("Google Play" not in i.title for i in items)
    assert all(i.url.startswith("https://play.google.com/store/apps") for i in items)
    assert items[0].extra.get("app_id")


@respx.mock
async def test_chromestore_competitors(ctx):
    respx.post(EXA).respond(json=load("exa.json"))
    items = await ChromeStore(with_settings(ctx, exa_api_key="k")).competitors("habit", 5)
    assert [i.title for i in items] == ["Habit Tracker", "Habit Squares: Bullet Journal Habit Tracker"]
    assert all(i.source == "chromestore" for i in items)


@pytest.mark.parametrize("cls", ROUTE_CLASSES)
@respx.mock
async def test_search_route_never_fetches_target(ctx, cls):
    respx.get(f"{SEARX}/search").respond(json=load("searxng_reddit.json"))
    src = cls(searx(ctx))
    ops = {
        Capability.SEARCH: lambda: src.search("habit tracker", 5),
        Capability.PAIN: lambda: src.pain("habit tracker", 5),
        Capability.COMPETITORS: lambda: src.competitors("habit tracker", 5),
        Capability.COMMUNITY: lambda: src.communities("habit tracker", 5),
    }
    for cap, call in ops.items():
        if cap in src.capabilities:
            await call()
    hosts = {c.request.url.host for c in respx.calls}
    assert hosts == {"searx.test"}
    assert src.setup_hint and "docker compose -f docker-compose.searxng.yml up -d" in src.setup_hint


async def test_search_route_needs_setup_through_runner(ctx):
    result = await run(ctx, [IndieHackers(ctx)], "search", limit=3, query="habit")
    assert result.statuses[0].status == "needs_setup"


@respx.mock
async def test_search_route_upstream_error_is_not_crash(ctx):
    respx.get(f"{SEARX}/search").mock(side_effect=httpx.ConnectError("down"))
    with pytest.raises(httpx.HTTPError):
        await IndieHackers(searx(ctx)).search("habit", 3)


@respx.mock
async def test_googleplay_canonical_url_dedupes_locales(ctx):
    respx.get(f"{SEARX}/search").respond(json={"results": [
        {"title": "Rent Ledger - Apps on Google Play", "content": "a",
         "url": "https://play.google.com/store/apps/details?id=com.x.rent&hl=en"},
        {"title": "Rent Ledger - Apps on Google Play", "content": "b",
         "url": "https://play.google.com/store/apps/details?id=com.x.rent&hl=en_CA&gl=CA"},
    ]})
    items = await GooglePlay(searx(ctx)).competitors("rent ledger", 5)
    assert [i.url for i in items] == ["https://play.google.com/store/apps/details?id=com.x.rent"]


@respx.mock
async def test_xweb_skips_other_twitter_sites_and_pain_needs_posts(ctx):
    respx.get(f"{SEARX}/search").respond(json={"results": [
        {"title": "post", "url": "https://x.com/a/status/1", "content": "is there an app"},
        {"title": "profile", "url": "https://x.com/someone", "content": "bio"},
        {"title": "NetzDG", "url": "https://transparency.twitter.com/de/reports", "content": "x"},
        {"title": "dev", "url": "https://developer.x.com/en/docs", "content": "x"},
    ]})
    src = XWeb(searx(ctx))
    assert [i.url for i in await src.search("rent", 10)] == [
        "https://x.com/a/status/1", "https://x.com/someone"]
    assert [i.url for i in await src.pain("rent", 10)] == ["https://x.com/a/status/1"]


@respx.mock
async def test_search_route_pain_is_one_plain_query(ctx):
    # Engines behind SearXNG handle OR badly; the phrase classifier picks the asks out.
    route = respx.get(f"{SEARX}/search").respond(json={"results": []})
    await IndieHackers(searx(ctx)).pain("rent ledger", 5)
    assert route.call_count == 1
    q = route.calls[0].request.url.params["q"]
    assert "rent ledger" in q and " OR " not in q


@respx.mock
async def test_reddit_web_pain_is_two_plain_queries(ctx):
    route = respx.get(f"{SEARX}/search").respond(json={"results": []})
    await RedditWeb(searx(ctx)).pain("rent ledger", 5)
    assert route.call_count == 2
    assert all(" OR " not in c.request.url.params["q"] for c in route.calls)


@respx.mock
async def test_identical_searches_share_one_request(ctx):
    import asyncio

    from demandscout.sources.websearch import web_search

    async def slow(request):
        await asyncio.sleep(0.05)
        return httpx.Response(200, json={"results": [
            {"title": "t", "url": "https://www.reddit.com/r/a/comments/1/x", "content": "c"}]})

    route = respx.get(f"{SEARX}/search").mock(side_effect=slow)
    c = searx(ctx)
    a, b = await asyncio.gather(web_search(c, "rent ledger", 5, "reddit.com"),
                                web_search(c, "rent ledger", 8, "reddit.com"))
    again = await web_search(c, "rent ledger", 5, "reddit.com")
    assert route.call_count == 1
    assert [i.url for i in a] == [i.url for i in b] == [i.url for i in again]


@respx.mock
async def test_provider_concurrency_capped(ctx):
    import asyncio

    from demandscout.sources.websearch import MAX_CONCURRENT, web_search

    live = peak = 0

    async def slow(request):
        nonlocal live, peak
        live += 1
        peak = max(peak, live)
        await asyncio.sleep(0.05)
        live -= 1
        return httpx.Response(200, json={"results": []})

    respx.get(f"{SEARX}/search").mock(side_effect=slow)
    c = searx(ctx)
    await asyncio.gather(*(web_search(c, f"q{i}", 5) for i in range(8)))
    assert peak == MAX_CONCURRENT == 3


def _row(n):
    return {"title": f"Post {n} : r/x", "url": f"https://www.reddit.com/r/x/comments/{n}/p/",
            "content": f"text {n}"}


@respx.mock
async def test_reddit_web_pain_adds_a_recommendations_search(ctx):
    # A plain search finds discussions; "recommendations" finds people asking for options.
    def answer(request):
        q = request.url.params["q"]
        rows = [_row(1), _row(2)] if "recommendations" not in q else [_row(2), _row(3)]
        return httpx.Response(200, json={"results": rows})

    route = respx.get(f"{SEARX}/search").mock(side_effect=answer)
    items = await RedditWeb(searx(ctx)).pain("habit tracker", 10)
    assert sorted(c.request.url.params["q"] for c in route.calls) == [
        "habit tracker recommendations site:reddit.com", "habit tracker site:reddit.com"]
    assert [i.url.split("/")[-3] for i in items] == ["1", "2", "3"]


@respx.mock
async def test_reddit_web_pain_keeps_plain_results_if_second_search_fails(ctx):
    def answer(request):
        if "recommendations" in request.url.params["q"]:
            return httpx.Response(503)
        return httpx.Response(200, json={"results": [_row(1)]})

    respx.get(f"{SEARX}/search").mock(side_effect=answer)
    items = await RedditWeb(searx(ctx)).pain("habit tracker", 10)
    assert [i.url.split("/")[-3] for i in items] == ["1"]


@respx.mock
async def test_reddit_web_pain_keeps_asks_if_plain_search_fails(ctx):
    def answer(request):
        if "recommendations" in request.url.params["q"]:
            return httpx.Response(200, json={"results": [_row(3)]})
        return httpx.Response(503)

    respx.get(f"{SEARX}/search").mock(side_effect=answer)
    items = await RedditWeb(searx(ctx)).pain("habit tracker", 10)
    assert [i.url.split("/")[-3] for i in items] == ["3"]


@respx.mock
async def test_reddit_web_pain_interleaves_so_asks_survive_the_limit(ctx):
    def answer(request):
        asks = "recommendations" in request.url.params["q"]
        return httpx.Response(200, json={"results": [_row(n + (100 if asks else 0))
                                                     for n in range(1, 21)]})

    respx.get(f"{SEARX}/search").mock(side_effect=answer)
    items = await RedditWeb(searx(ctx)).pain("habit tracker", 4)
    assert [i.url.split("/")[-3] for i in items] == ["1", "101", "2", "102"]


async def test_reddit_web_pain_slow_asks_search_does_not_lose_plain_results(ctx, monkeypatch):
    import asyncio

    from demandscout.models import Item

    src = RedditWeb(with_settings(searx(ctx), source_timeout=1.0))

    async def route(query, limit):
        if "recommendations" in query:
            await asyncio.sleep(5)
        return [Item(title="Plain", url="https://www.reddit.com/r/x/comments/1/p/",
                     source="reddit_web", via="search")]

    monkeypatch.setattr(src, "_route", route)
    items = await asyncio.wait_for(src.pain("habit tracker", 5), 1.0)
    assert [i.title for i in items] == ["Plain"]
