import json
from pathlib import Path

import respx

from demandscout.sources.npm import Npm

FIX = Path(__file__).parent.parent / "fixtures" / "npm"
API = "https://registry.npmjs.org/-/v1/search"


@respx.mock
async def test_npm_trending_defaults_to_mcp(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "search.json").read_text()))
    items = await Npm(ctx).trending(None, "week", 3)
    assert route.calls[0].request.url.params["text"] == "mcp"
    assert items and all(i.title and i.url.startswith("https://www.npmjs.com/") for i in items)
    assert items[0].source == "npm"
    assert items[0].engagement["downloads"] > 0
    assert "score" in items[0].extra


@respx.mock
async def test_npm_search_and_competitors(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "search.json").read_text()))
    assert await Npm(ctx).competitors("x" * 500, 3)
    assert len(route.calls[0].request.url.params["text"]) == 64


@respx.mock
async def test_npm_long_idea_sends_keywords_within_64_chars(ctx):
    # The registry answers 400 Bad Request to search text over 64 characters.
    route = respx.get(API).respond(json=json.loads((FIX / "search.json").read_text()))
    await Npm(ctx).competitors(
        "a tool that turns flaky CI test failures into GitHub issues automatically", 3)
    assert route.calls[0].request.url.params["text"] == "flaky ci test failures"


@respx.mock
async def test_npm_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await Npm(ctx).search("x", 3) == []
