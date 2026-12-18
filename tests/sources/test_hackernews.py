import json
from pathlib import Path

import respx

from demandscout.sources.hackernews import HackerNews

FIX = Path(__file__).parent.parent / "fixtures" / "hackernews"
FB = "https://hacker-news.firebaseio.com/v0"
ALGOLIA = "https://hn.algolia.com/api/v1/search"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_hackernews_trending(ctx):
    ids = load("topstories.json")
    respx.get(f"{FB}/topstories.json").respond(json=ids)
    for i in ids:
        respx.get(f"{FB}/item/{i}.json").respond(json=load(f"item_{i}.json"))
    items = await HackerNews(ctx).trending(None, "day", 3)
    assert len(items) == 3
    assert all(i.title and i.url and i.source == "hackernews" for i in items)
    assert "points" in items[0].engagement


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
