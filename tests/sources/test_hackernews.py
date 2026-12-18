import json
from pathlib import Path

import respx

from demandscout.sources.hackernews import HackerNews

FIX = Path(__file__).parent.parent / "fixtures" / "hackernews"
ALGOLIA = "https://hn.algolia.com/api/v1/search"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_hackernews_trending_day_is_one_request(ctx):
    route = respx.get(ALGOLIA).respond(json=load("algolia_stories.json"))
    items = await HackerNews(ctx).trending(None, "day", 3)
    assert route.call_count == 1
    assert route.calls[0].request.url.params["tags"] == "front_page"
    assert len(items) == 3 and "points" in items[0].engagement


@respx.mock
async def test_hackernews_trending_week_ranked_window(ctx):
    route = respx.get(ALGOLIA).respond(json=load("algolia_stories.json"))
    await HackerNews(ctx).trending(None, "week", 80)
    params = route.calls[0].request.url.params
    assert route.call_count == 1
    assert params["tags"] == "story" and "created_at_i>" in params["numericFilters"]
    assert int(params["hitsPerPage"]) == 80


@respx.mock
async def test_hackernews_search_stories(ctx):
    respx.get(ALGOLIA).respond(json=load("algolia_stories.json"))
    items = await HackerNews(ctx).search("habit tracker", 3)
    assert len(items) >= 1
    assert items[0].url.startswith("http")


@respx.mock
async def test_hackernews_pain_uses_comments(ctx):
    route = respx.get(ALGOLIA).respond(json=load("algolia_comments.json"))
    items = await HackerNews(ctx).pain("invoicing", 3)
    assert route.calls[0].request.url.params["tags"] == "comment"
    assert items and items[0].snippet and "<" not in items[0].snippet
    assert items[0].url.startswith("https://news.ycombinator.com/item?id=")


@respx.mock
async def test_hackernews_bad_payload(ctx):
    respx.get(ALGOLIA).respond(json={})
    assert await HackerNews(ctx).search("x", 3) == []


@respx.mock
async def test_hackernews_pain_recent_comments_only(ctx):
    route = respx.get(ALGOLIA).respond(json=load("algolia_comments.json"))
    await HackerNews(ctx).pain("habit tracker", 5)
    assert "created_at_i>" in route.calls[0].request.url.params["numericFilters"]
