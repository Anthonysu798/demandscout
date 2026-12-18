import json
from pathlib import Path

import respx

from demandscout.sources.appstore import AppStore
from tests.conftest import with_settings

FIX = Path(__file__).parent.parent / "fixtures" / "appstore"
SEARCH = "https://itunes.apple.com/search"
TOP = "https://rss.marketingtools.apple.com/api/v2/us/apps/top-free/{n}/apps.json"


def load(name):
    return json.loads((FIX / name).read_text())


@respx.mock
async def test_appstore_search(ctx):
    route = respx.get(SEARCH).respond(json=load("search.json"))
    items = await AppStore(ctx).search("habit tracker", 3)
    params = route.calls[0].request.url.params
    assert params["entity"] == "software" and params["country"] == "us"
    assert params["term"] == "habit tracker"
    assert len(items) == 3
    first = items[0]
    assert first.source == "appstore" and first.via == "api"
    assert first.title and first.url.startswith("https://apps.apple.com/")
    assert first.engagement["rating"] > 0 and first.engagement["reviews"] > 0
    assert first.extra["price"] == "Free" and first.extra["app_id"]
    assert first.extra["genre"]
    assert first.snippet and len(first.snippet) <= 300
    assert first.published is not None


@respx.mock
async def test_appstore_region_from_settings(ctx):
    route = respx.get(SEARCH).respond(json=load("search.json"))
    await AppStore(with_settings(ctx, region="gb")).competitors("habit tracker", 3)
    assert route.calls[0].request.url.params["country"] == "gb"


@respx.mock
async def test_appstore_trending(ctx):
    respx.get(TOP.format(n=5)).respond(json=load("top.json"))
    items = await AppStore(ctx).trending(None, "week", 5)
    assert len(items) == 5
    assert all(i.title and i.url.startswith("https://apps.apple.com/") for i in items)
    assert items[0].author and items[0].extra["app_id"]


@respx.mock
async def test_appstore_trending_topic_filters(ctx):
    data = load("top.json")
    name = data["feed"]["results"][1]["name"]
    route = respx.get(TOP.format(n=100)).respond(json=data)
    word = max(name.split(), key=len)
    items = await AppStore(ctx).trending(word, "week", 3)
    assert route.called
    assert items and all(word.lower() in i.title.lower() for i in items)
    assert await AppStore(ctx).trending("zzzqqq-no-match", "week", 3) == []


@respx.mock
async def test_appstore_reviews(ctx):
    respx.get(
        "https://itunes.apple.com/us/rss/customerreviews/id=389801252/sortby=mostrecent/json"
    ).respond(json=load("reviews.json"))
    items = await AppStore(ctx).reviews(389801252, 3)
    assert len(items) == 3
    r = items[0]
    assert r.title and r.snippet and r.author
    assert 1 <= r.engagement["rating"] <= 5
    assert r.url == "https://apps.apple.com/us/app/id389801252"
    assert r.extra["app_id"] == "389801252"


@respx.mock
async def test_appstore_bad_payload(ctx):
    respx.get(SEARCH).respond(json={})
    assert await AppStore(ctx).search("x", 3) == []
    respx.get(TOP.format(n=3)).respond(json={})
    assert await AppStore(ctx).trending(None, "week", 3) == []
    respx.get(
        "https://itunes.apple.com/us/rss/customerreviews/id=1/sortby=mostrecent/json"
    ).respond(json={"feed": {}})
    assert await AppStore(ctx).reviews(1, 3) == []
