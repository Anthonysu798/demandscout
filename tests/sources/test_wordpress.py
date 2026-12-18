import json
from pathlib import Path

import respx

from demandscout.sources.wordpress import WordPress

FIX = Path(__file__).parent.parent / "fixtures" / "wordpress"
API = "https://api.wordpress.org/plugins/info/1.2/"


@respx.mock
async def test_wordpress_trending(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "popular.json").read_text()))
    items = await WordPress(ctx).trending(None, "week", 3)
    assert route.calls[0].request.url.params["request[browse]"] == "popular"
    assert items and all(i.title and i.url.startswith("https://wordpress.org/plugins/") for i in items)
    it = items[0]
    assert it.source == "wordpress"
    assert it.engagement["installs"] > 0
    assert 0 <= it.engagement["rating"] <= 5
    assert it.extra["price"] == "Free"
    assert "&" not in it.title or "&amp;" not in it.title


@respx.mock
async def test_wordpress_search(ctx):
    route = respx.get(API).respond(json=json.loads((FIX / "popular.json").read_text()))
    assert await WordPress(ctx).competitors("invoice plugin", 3)
    assert route.calls[0].request.url.params["request[search]"] == "invoice plugin"


@respx.mock
async def test_wordpress_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await WordPress(ctx).search("x", 3) == []
