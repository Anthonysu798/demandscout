import json
from pathlib import Path

import respx

from demandscout.sources.devto import DevTo

FIX = Path(__file__).parent.parent / "fixtures" / "devto"
API = "https://dev.to/api/articles"


@respx.mock
async def test_devto_trending(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "top.json").read_text()))
    items = await DevTo(ctx).trending("SaaS", "week", 3)
    params = route.calls[0].request.url.params
    assert params["top"] == "7" and params["tag"] == "saas"
    assert items and all(i.title and i.url.startswith("https://dev.to/") for i in items)
    assert all(i.source == "devto" for i in items)
    assert "likes" in items[0].engagement and "comments" in items[0].engagement


@respx.mock
async def test_devto_search_uses_first_word_as_tag(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "top.json").read_text()))
    items = await DevTo(ctx).search("Habit tracker app", 3)
    assert route.calls[0].request.url.params["tag"] == "habit"
    assert items


@respx.mock
async def test_devto_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await DevTo(ctx).search("x", 3) == []
