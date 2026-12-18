import json
from pathlib import Path

import respx

from demandscout.sources.echojs import EchoJS

FIX = Path(__file__).parent.parent / "fixtures" / "echojs"


@respx.mock
async def test_echojs_trending(ctx):
    respx.get("https://www.echojs.com/api/getnews/top/0/3").respond(
        json=json.loads((FIX / "top.json").read_text())
    )
    items = await EchoJS(ctx).trending(None, "week", 3)
    assert len(items) == 3
    assert all(i.title and i.url.startswith("http") and i.source == "echojs" for i in items)
    assert "points" in items[0].engagement and "comments" in items[0].engagement
    assert items[0].extra["discussion"].startswith("https://www.echojs.com/news/")


@respx.mock
async def test_echojs_day_uses_latest(ctx):
    route = respx.get("https://www.echojs.com/api/getnews/latest/0/3").respond(
        json=json.loads((FIX / "top.json").read_text())
    )
    assert await EchoJS(ctx).trending(None, "day", 3)
    assert route.called


@respx.mock
async def test_echojs_bad_payload(ctx):
    respx.get("https://www.echojs.com/api/getnews/top/0/3").respond(json={})
    assert await EchoJS(ctx).trending(None, "week", 3) == []


@respx.mock
async def test_echojs_topic_filters_within_api_cap(ctx):
    route = respx.get("https://www.echojs.com/api/getnews/top/0/30").respond(
        json=json.loads((FIX / "top.json").read_text())
    )
    items = await EchoJS(ctx).trending("typescript", "week", 5)
    assert route.called
    assert all("typescript" in i.title.lower() for i in items)
