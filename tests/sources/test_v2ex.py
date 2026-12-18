import json
from pathlib import Path

import respx

from demandscout.sources.v2ex import V2EX

FIX = Path(__file__).parent.parent / "fixtures" / "v2ex"
API = "https://www.v2ex.com/api/topics/hot.json"


@respx.mock
async def test_v2ex_trending(ctx):
    respx.get(API).respond(json=json.loads((FIX / "hot.json").read_text()))
    items = await V2EX(ctx).trending(None, "day", 3)
    assert len(items) == 3
    assert all(i.title and i.url.startswith("https://www.v2ex.com/t/") for i in items)
    assert items[0].source == "v2ex" and "comments" in items[0].engagement
    assert items[0].author and items[0].tags


@respx.mock
async def test_v2ex_bad_payload(ctx):
    respx.get(API).respond(json={})
    assert await V2EX(ctx).trending(None, "day", 3) == []
